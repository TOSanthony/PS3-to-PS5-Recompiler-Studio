"""Artwork, audio and add-on operations shared by the Studio workflow."""
from __future__ import annotations

from datetime import datetime
import hashlib
import json
import mmap
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory

from PIL import Image, ImageOps

import studio_core as core
import studio_native as native


GENJI = "BCES00002"
PS3_LOCALES = ("ja-JP", "en-US", "fr-FR", "es-ES", "de-DE", "it-IT", "nl-NL", "pt-PT",
               "ru-RU", "ko-KR", "zh-TW", "zh-CN", "fi-FI", "sv-SE", "da-DK", "no-NO",
               "pl-PL", "en-GB", "pt-BR", "tr-TR")
IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".dds", ".webp"}


def original_art(folder, kind, locale="en-US"):
    if not folder:
        return None
    game = folder / "PS3_GAME"
    stem = kind.upper()
    if stem == "SND0":
        paths = (game / "SND0.AT3", game / "SND0.AT9", game / "SND0.WAV")
    else:
        # Match the runtime's locale suffix first, followed by the default image.
        index = PS3_LOCALES.index(locale) if locale in PS3_LOCALES else None
        paths = ((game / f"{stem}_{index:02}.PNG",) if index is not None and stem == "PIC0" else ())
        paths += (game / f"{stem}.PNG",)
    return next((path for path in paths if path.is_file()), None)


def open_art(path):
    if path.suffix.lower() not in IMAGE_EXTENSIONS or not path.is_file():
        raise ValueError("Seleziona un’immagine PNG, JPEG, WebP o DDS.")
    with Image.open(path) as source:
        if source.width * source.height > 40_000_000:
            raise ValueError("Immagine superiore a 40 megapixel.")
        return ImageOps.exif_transpose(source).convert("RGBA")


def render_art(path, role, size=None):
    source = open_art(path)
    size = size or ((512, 512) if role == "icon0" else (3840, 2160))
    if role == "icon0" and source.size == size:
        return source  # déjà au bon format (ex. icône centrée sur fond transparent) : conservée telle quelle
    if role != "icon0":
        return ImageOps.fit(source.convert("RGB"), size, method=Image.Resampling.LANCZOS)
    # PS3 logos often run edge to edge. Keep the full title in the square tile.
    bounds = source.getchannel("A").getbbox()
    if bounds and bounds != (0, 0, source.width, source.height):
        source = source.crop(bounds)
    tile = source.resize(size, Image.Resampling.LANCZOS)
    if tile.getextrema()[3] == (255, 255):
        return tile.convert("RGB")
    background = Image.new("RGB", size, "#101827")
    background.paste(tile, mask=tile.getchannel("A"))
    return background


def run_tool(program, command, timeout):
    try:
        result = subprocess.run([str(program), *map(str, command)], capture_output=True,
                                timeout=timeout, env=os.environ.copy())
    except subprocess.TimeoutExpired as error:
        raise ValueError(f"{Path(program).name}: tempo di elaborazione scaduto.") from error
    if result.returncode:
        output = (result.stderr or result.stdout).decode("utf-8", "replace").strip()
        raise ValueError(f"{Path(program).name}: {output[-480:] or 'elaborazione fallita'}")
    return result.stdout


def bundled_tool(relative_path):
    executable = core.ASSETS / relative_path
    if not executable.is_file():
        raise ValueError(f"Componente mancante nell’EXE di Studio: {executable.name}.")
    return executable


def write_art(source, target, role):
    if role == "icon0":
        render_art(source, role).save(target, "PNG")
        return
    if source.suffix.lower() == ".dds":
        core.dds_background(source)
        core.copy_file(source, target)
        return
    with TemporaryDirectory(prefix="studio-bc7-") as work:
        root = Path(work)
        pixels = root / "art.png"
        render_art(source, role).save(pixels, "PNG")
        result = root / "art.dds"
        write_bc7_dds(render_art(source, role), result)
        core.dds_background(result)
        core.copy_file(result, target)


_WEIGHTS = (0, 4, 9, 13, 17, 21, 26, 30, 34, 38, 43, 47, 51, 55, 60, 64)


def bc7_mode6(image):
    """Encodeur BC7 mode 6 (un sous-ensemble, RGBA 7 bits + bit P, indices 4 bits) en numpy pur."""
    import numpy as np
    pixels = np.asarray(image.convert("RGBA"), dtype=np.uint8)
    height, width = pixels.shape[:2]
    weights = np.array(_WEIGHTS, dtype=np.float32)
    out = bytearray()
    step = 16  # lignes de blocs par passe, pour limiter la mémoire
    for y0 in range(0, height // 4, step):
        y1 = min(height // 4, y0 + step)
        strip = pixels[y0 * 4:y1 * 4].astype(np.float32)
        rows = y1 - y0
        blocks = strip.reshape(rows, 4, width // 4, 4, 4).transpose(0, 2, 1, 3, 4).reshape(-1, 16, 4)
        lo = blocks.min(axis=1)
        hi = blocks.max(axis=1)
        e0 = np.floor(lo).astype(np.int32) >> 1
        e1 = np.floor(hi).astype(np.int32) >> 1
        r0 = ((e0 << 1) | 1).astype(np.float32)
        r1 = ((e1 << 1) | 1).astype(np.float32)
        direction = r1 - r0
        denom = (direction * direction).sum(axis=1)
        denom[denom == 0] = 1
        t = ((blocks - r0[:, None, :]) * direction[:, None, :]).sum(axis=2) / denom[:, None] * 64
        index = np.abs(t[:, :, None] - weights[None, None, :]).argmin(axis=2).astype(np.uint64)
        swap = index[:, 0] >= 8                       # le pixel d'ancrage doit avoir un indice < 8
        index = np.where(swap[:, None], np.uint64(15) - index, index)
        e0, e1 = np.where(swap[:, None], e1, e0), np.where(swap[:, None], e0, e1)
        e0 = e0.astype(np.uint64)
        e1 = e1.astype(np.uint64)
        low = np.full(len(e0), 64, dtype=np.uint64)   # mode 6
        shift = 7
        for channel in range(4):
            low |= e0[:, channel] << np.uint64(shift)
            low |= e1[:, channel] << np.uint64(shift + 7)
            shift += 14
        low |= np.uint64(1) << np.uint64(63)          # P0
        high = np.uint64(1) | (index[:, 0] << np.uint64(1))  # P1 + indice 0 (3 bits)
        for i in range(1, 16):
            high |= index[:, i] << np.uint64(4 * i)
        out += np.stack([low, high], axis=1).astype("<u8").tobytes()
    return bytes(out)


def write_bc7_dds(image, target):
    """Single-level 3840x2160 BC7_UNORM DX10 DDS (replaces texconv.exe)."""
    import struct
    image = image.convert("RGBA")
    if image.size != (3840, 2160):
        raise ValueError("L'immagine deve essere 3840x2160.")
    try:
        if os.environ.get("RECOMPILER_NO_ETCPAK"):
            raise ImportError
        import etcpak
        data = etcpak.compress_bc7(image.tobytes(), 3840, 2160)
    except (ImportError, OSError):
        # etcpak a besoin d'une libstdc++/glibc récente (absente de certains NAS) : encodeur BC7 mode 6 en numpy.
        data = bc7_mode6(image)
    if len(data) != 3840 * 2160:
        raise ValueError("Compressione BC7 non valida.")
    header = bytearray(148)
    header[0:4] = b"DDS "
    struct.pack_into("<7I", header, 4, 124, 0x1 | 0x2 | 0x4 | 0x1000 | 0x80000, 2160, 3840, 3840 * 2160, 0, 1)
    struct.pack_into("<2I4s", header, 76, 32, 4, b"DX10")
    struct.pack_into("<I", header, 108, 0x1000)
    struct.pack_into("<5I", header, 128, 98, 3, 0, 1, 0)
    Path(target).write_bytes(bytes(header) + data)


def decode_pcm(source, target):
    if getattr(sys, "frozen", False):
        run_tool(sys.executable, ("audio-decode", source, target), 90)
    else:
        run_tool(sys.executable, ("-I", Path(__file__).with_name("studio_audio_decode.py"), source, target), 90)
    if target.stat().st_size <= 44:
        raise ValueError("Il decoder non ha prodotto campioni audio.")


def convert_audio(source, target):
    if source.suffix.casefold() == ".at9":
        core.check_at9(source)
        core.copy_file(source, target)
        return
    with TemporaryDirectory(prefix="studio-at9-") as work:
        root = Path(work)
        pcm, at9 = root / "preview.wav", root / "snd0.at9"
        decode_pcm(source, pcm)
        run_tool(Path(__file__).with_name("bin") / "studio-atrac9", (pcm, at9), 180)
        core.check_at9(at9)
        decode_pcm(at9, root / "verified.wav")
        core.copy_file(at9, target)


def sha256(path):
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def embedded(runtime, values):
    with runtime.open("rb") as source:
        with mmap.mmap(source.fileno(), 0, access=mmap.ACCESS_READ) as data:
            return all(data.find(value) >= 0 for value in values)


def check_update(bundle, title, runtime):
    if native.has_manifest_slot(runtime):
        return native.verify(bundle, title, runtime)
    archive = bundle / "UPDATE.BIN"
    manifest = bundle / "recompiler_title_update_manifest.h"
    with manifest.open("rb") as source:
        raw = source.read(4 * 1024 * 1024 + 1)
    if len(raw) > 4 * 1024 * 1024:
        raise ValueError("Manifest dell’update troppo grande.")
    text = raw.decode("utf-8-sig")
    serial = re.search(r'title_id\[\]\s*=\s*"([A-Z0-9]+)"', text)
    version = re.search(r'update_version\[\]\s*=\s*"(\d\d\.\d\d)"', text)
    entry = re.search(r'asset archive\{"UPDATE\.BIN",\s*0,\s*(\d+),\s*\{([^}]+)\}\}', text)
    if not serial or not version or not entry:
        raise ValueError("Manifest UPDATE.BIN non valido.")
    if serial[1] != title:
        raise ValueError(f"L’update è per {serial[1]}, il dump è {title}.")
    parts = [piece.strip() for piece in entry[2].split(",")]
    if len(parts) != 32 or any(not re.fullmatch(r"0x[0-9a-fA-F]{2}", piece) for piece in parts):
        raise ValueError("Hash dell’archivio non valido nel manifest.")
    digest = bytes(int(piece, 16) for piece in parts)
    if archive.stat().st_size != int(entry[1]) or sha256(archive) != digest.hex():
        raise ValueError("UPDATE.BIN non corrisponde al manifest.")
    if not embedded(runtime, (title.encode("ascii") + b"\0", digest)):
        raise ValueError("L’EBOOT selezionato non contiene il manifest di questo update.")
    return archive, version[1]


def existing_dashboard(sce):
    if sce:
        return next((sce / name for name in ("pic0.dds", "pic0.png") if (sce / name).is_file()), None)
    return None


def build_artwork(target, art, existing_sce=None):
    if icon := art.get("icon0"):
        write_art(icon, target / "icon0.png", "icon0")
    splash = art.get("pic1")
    if splash:
        write_art(splash, target / "pic1.dds", "pic1")
    dashboard = art.get("pic0")
    if not dashboard and not existing_dashboard(existing_sce):
        dashboard = splash
    if dashboard:
        if dashboard == splash:
            core.copy_file(target / "pic1.dds", target / "pic0.dds")
        else:
            write_art(dashboard, target / "pic0.dds", "pic0")
    if sound := art.get("snd0"):
        convert_audio(sound, target / "snd0.at9")


def place_update(stage, title, runtime, bundle):
    if bundle:
        update, _ = check_update(bundle, title, runtime)
        core.copy_file(update, stage / "UPDATE.BIN")


def stage_native(stage, title, bundle):
    archive = None
    if bundle:
        archive = stage / "UPDATE.BIN"
        core.copy_file(bundle / "UPDATE.BIN", archive)
    native.generate(stage / native.NATIVE_NAME, title, bundle, archive)


def publish_files(stage, destination, remove_markers=()):
    writes = {path.relative_to(stage): path for path in stage.rglob("*") if path.is_file()}
    for marker in remove_markers:
        if (destination / marker).is_file():
            writes[Path(marker)] = None
    root = destination.resolve(strict=True)
    if root != destination:
        raise ValueError("La cartella del gioco punta a un collegamento.")
    planned = []
    for name, source in writes.items():
        if name.parts[0].casefold() == "ps3_game":
            raise ValueError("I file PS3 originali restano nella cartella del dump.")
        target = root / name
        if any(path.is_symlink() or path.is_junction() for path in (target, *target.parents) if path.is_relative_to(root)):
            raise ValueError(f"Il percorso {name} contiene un collegamento.")
        if target.exists() and not target.is_file():
            raise ValueError(f"Esiste una cartella al posto di {name}.")
        if source is not None and target.is_file() and sha256(source) == sha256(target):
            continue
        planned.append((name, source, target))
    if not planned:
        return 0
    backup = root / ".recompiler-backups" / datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    if backup.parent.is_symlink() or backup.parent.is_junction():
        raise ValueError("La cartella dei ripristini punta a un collegamento.")
    moved = []
    try:
        for name, source, target in planned:
            saved = None
            if target.is_file():
                saved = backup / name
                saved.parent.mkdir(parents=True, exist_ok=True)
                target.rename(saved)
            moved.append((source, target, saved))
            if source:
                target.parent.mkdir(parents=True, exist_ok=True)
                os.replace(source, target)
    except OSError:
        for source, target, saved in reversed(moved):
            if source and target.is_file():
                os.replace(target, source)
            if saved:
                os.replace(saved, target)
        raise
    return len(planned)


def update_existing(disc, runtime, param, profiles, options, art, log, firmware=None, patches=(None, None)):
    title = core.inspect(disc)
    current = disc / "eboot.bin"
    if not current.is_file() or (runtime and runtime.resolve() != current.resolve()):
        raise ValueError("Per modificare un dump già pronto seleziona il suo eboot.bin.")
    marker = disc / "recompiler-title.id"
    ppsa = options.get("ppsa", "")
    if marker.is_file():
        with marker.open("rb") as stream:
            previous = stream.read(16).decode("ascii").strip()
        if param and previous != core.checked_metadata(param, "", "Dal param.json")["titleId"]:
            raise ValueError("Il PPSA del param.json deve corrispondere a quello del dump preparato.")
        ppsa = previous
    metadata = core.game_metadata(disc, param, title, options, ppsa)
    profiles, markers = core.profile_options(profiles, options)
    markers["framegen-120.enable"] = markers["framegen.enable"] and bool(metadata.get("attribute3", 0) & 0x40)
    with TemporaryDirectory(prefix=".recompiler-edition-", dir=disc) as temp:
        stage = Path(temp)
        sce = stage / "sce_sys"
        sce.mkdir()
        log("Aggiorno profili, risorse e contenuti selezionati…")
        core.write_patch_files(stage / "recompiler-data", *patches)
        build_artwork(sce, art, existing_sce=disc / "sce_sys")
        if firmware and not (disc / "dev_flash").exists():
            log("Copio il firmware locale…")
            core.copy_tree(firmware, stage / "dev_flash")
        bundle = art.get("update_bundle")
        # A known older Studio runtime can carry its paired manifest into the new core.
        if runtime is None and (bundle or not (disc / "UPDATE.BIN").exists()):
            log("Genero EBOOT dal core incluso…")
            stage_native(stage, title["title_id"], bundle)
        elif runtime is None and native.upgrade_paired(current, stage / native.NATIVE_NAME, title["title_id"], disc / "UPDATE.BIN"):
            log("Genero EBOOT dal core incluso…")
        else:
            native.require_launcher_file(runtime or current)
            place_update(stage, title["title_id"], runtime or current, bundle)
        if (stage / native.NATIVE_NAME).is_file() or not (disc / "sce_module/libc.prx").is_file():
            native.stage_libc(stage)
        if options["spu_isolate"]:
            native.stage_spu_emitter(stage, None if (stage / native.NATIVE_NAME).is_file() else runtime or current)
        (sce / "param.json").write_text(json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        if not marker.is_file():
            (stage / marker.name).write_text(metadata["titleId"] + "\n", encoding="ascii")
        core.export_profile(stage / core.BASE_PROFILE, profiles[0])
        core.export_profile(stage / core.PRO_PROFILE, profiles[1])
        for marker, enabled in markers.items():
            if enabled:
                (stage / marker).touch(exist_ok=False)
            elif (disc / marker).is_file() and (disc / marker).stat().st_size:
                raise ValueError(f"Il marker {marker} deve essere vuoto.")
        core.index_streams(disc, stage, log)
        count = publish_files(stage, disc, (marker for marker, enabled in markers.items() if not enabled))
    return f"{title['title_id']} · {count} file aggiornati nella cartella del dump."
