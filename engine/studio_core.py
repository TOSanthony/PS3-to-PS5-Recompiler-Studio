"""Local title preparation for the PS3 to PS5 recompiler."""
from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import sys
from tempfile import NamedTemporaryFile, TemporaryDirectory

vendor = Path(__file__).with_name("vendor")
if vendor.is_dir():
    sys.path.insert(0, str(vendor))
import yaml

from backend.prepare_dump import TITLE as TEMPLATE_TITLE, dds_background, inspect, sfo
from backend.pack_update import pack
from studio_disc import verify_disc_files
from studio_ids import assign as assign_title_id


ASSETS = Path(__file__).with_name("assets")
BASE_PROFILE = "rpcs3-recompiler.yml"
PRO_PROFILE = "rpcs3-recompiler-pro.yml"


@dataclass(frozen=True)
class Setting:
    key: str
    title: str
    default: str | int | bool
    options: tuple[str, ...] = ()
    limits: tuple[int, int] = (0, 0)
    hint: str = ""

    def convert(self, value):
        if type(self.default) is bool:
            if value not in (True, False, "true", "false"):
                raise ValueError(f"{self.title}: usa true o false.")
            return value in (True, "true")
        if type(self.default) is int:
            if not re.fullmatch(r"-?\d+", str(value)):
                raise ValueError(f"{self.title}: inserisci un numero intero.")
            value = int(value)
            if not self.limits[0] <= value <= self.limits[1]:
                raise ValueError(f"{self.title}: valore da {self.limits[0]} a {self.limits[1]}.")
            return value
        value = str(value)
        if self.options and value not in self.options:
            raise ValueError(f"{self.title}: valore non riconosciuto ({value}).")
        return value


PPU = ("Recompiler (LLVM)", "Interpreter (static)")
SPU = ("Recompiler (LLVM)", "Recompiler (ASMJIT)", "Interpreter (static)", "Interpreter (dynamic)")
LANGUAGES = (
    "English (US)", "Italian", "French", "German", "Spanish", "Dutch", "Japanese", "English (UK)",
    "Portuguese (Portugal)", "Portuguese (Brazil)", "Russian", "Korean", "Chinese (Traditional)",
    "Chinese (Simplified)", "Finnish", "Swedish", "Danish", "Norwegian", "Polish", "Turkish",
)
PS5_LOCALES = ("ar-AE cs-CZ da-DK de-DE el-GR en-GB en-US es-419 es-ES fi-FI fr-CA fr-FR hu-HU id-ID "
               "it-IT ja-JP ko-KR nl-NL no-NO pl-PL pt-BR pt-PT ro-RO ru-RU sv-SE th-TH tr-TR uk-UA "
               "vi-VN zh-CN zh-TW").split()

SETTINGS = {
    "Grafica": (
        Setting("Video/Resolution", "Risoluzione base PS3", "1280x720",
                ("1280x720", "1920x1080", "1920x1080i", "720x480", "720x480i", "720x576", "720x576i",
                 "1600x1080", "1440x1080", "1280x1080", "960x1080")),
        Setting("Video/Resolution Scale", "Scala di rendering (%)", 100, limits=(25, 800),
                hint="Da 1280×720, 200% = 1440p e 300% = 4K. L’uscita HDMI è separata."),
        Setting("Video/Minimum Scalable Dimension", "Soglia di scaling", 16, limits=(1, 1024),
                hint="512 mantiene alla scala originale più buffer piccoli."),
        Setting("Video/Aspect ratio", "Rapporto d’aspetto", "16:9", ("16:9", "4:3")),
        Setting("Video/Frame limit", "Limite fotogrammi", "Auto",
                ("Auto", "PS3 Native", "30", "50", "60", "120", "Display", "Off", "Infinite")),
        Setting("Video/Vblank Rate", "VBlank guest (Hz)", 60, limits=(1, 6000),
                hint="Può cambiare la velocità del gioco. Non imposta la frequenza della TV."),
        Setting("Video/VSync Mode", "VSync", "Disabled", ("Disabled", "Adaptive", "Full")),
        Setting("Video/MSAA", "Anti-aliasing (MSAA)", "Auto", ("Auto", "Disabled")),
        Setting("Video/Anisotropic Filter Override", "Filtro anisotropico (0 = Auto)", 0, limits=(0, 16)),
        Setting("Video/Shader Mode", "Compilazione shader", "Async Recompiler with Shader Interpreter",
                ("Async Recompiler with Shader Interpreter", "Async Recompiler (multi-threaded)",
                 "Legacy Recompiler (single-threaded)", "Shader Interpreter only")),
        Setting("Video/Shader Precision", "Qualità shader", "High", ("Auto", "Ultra", "High", "Low")),
        Setting("Video/Output Scaling Mode", "Filtro di uscita", "Bilinear",
                ("Bilinear", "Nearest", "FidelityFX Super Resolution")),
        Setting("Video/Accurate ZCULL stats", "ZCULL precisa", True),
        Setting("Video/Relaxed ZCULL Sync", "Sincronizzazione ZCULL rilassata", False),
        Setting("Video/Strict Rendering Mode", "Rendering rigoroso", False),
        Setting("Video/Write Color Buffers", "Scrivi buffer colore", False),
        Setting("Video/Read Color Buffers", "Leggi buffer colore", False),
        Setting("Video/Write Depth Buffer", "Scrivi buffer profondità", False),
        Setting("Video/Read Depth Buffer", "Leggi buffer profondità", False),
        Setting("Video/Multithreaded RSX", "RSX multithread", False),
        Setting("Video/Vulkan/Asynchronous Texture Streaming", "Streaming asincrono texture", False),
        Setting("Video/Vulkan/VRAM allocation limit (MB)", "Limite allocazioni VRAM (MB)", 65536, limits=(256, 65536)),
    ),
    "CPU e SPU": (
        Setting("Core/PPU Decoder", "Decoder PPU", PPU[0], PPU),
        Setting("Core/SPU Decoder", "Decoder SPU", SPU[0], SPU),
        Setting("Core/SPU XFloat Accuracy", "Precisione XFloat", "Approximate",
                ("Approximate", "Accurate", "Relaxed", "Inaccurate")),
        Setting("Core/SPU Block Size", "Dimensione blocchi SPU", "Safe", ("Safe", "Mega", "Giga")),
        Setting("Core/Preferred SPU Threads", "Thread SPU preferiti (0 = Auto)", 0, limits=(0, 6)),
        Setting("Core/Max LLVM Compile Threads", "Thread compilazione LLVM (0 = Auto)", 0, limits=(0, 1024)),
        Setting("Core/Max CPU Preempt Count", "Preemption CPU per fotogramma", 0, limits=(0, 400)),
        Setting("Core/LLVM Precompilation", "Precompilazione LLVM", True),
        Setting("Core/SPU Cache", "Cache SPU", True),
        Setting("Core/Accurate SPU Reservations", "Reservation SPU precise", True),
        Setting("Core/Accurate SPU DMA", "DMA SPU preciso", False),
        Setting("Core/PPU Accurate Vector Estimates", "Stime vettoriali PPU precise", False),
        Setting("Core/Accurate RSX reservation access", "Reservation RSX precise", False),
        Setting("Core/RSX FIFO Fetch Accuracy", "Precisione FIFO RSX", "Atomic", ("Atomic", "Ordered & Atomic", "PS3", "Fast")),
    ),
    "Audio": (
        Setting("Audio/Audio Format", "Layout audio", "Stereo", ("Stereo", "Surround 5.1", "Surround 7.1", "Automatic")),
        Setting("Audio/RSXAudio Avport", "Porta audio guest", "HDMI 0", ("HDMI 0", "HDMI 1", "AV multiout", "SPDIF 0", "SPDIF 1")),
        Setting("Audio/Master Volume", "Volume (%)", 100, limits=(0, 200)),
        Setting("Audio/Enable Buffering", "Buffer audio", True),
        Setting("Audio/Desired Audio Buffer Duration", "Durata buffer (ms)", 34, limits=(4, 250)),
        Setting("Audio/Enable Time Stretching", "Time stretching", False),
        Setting("Audio/Time Stretching Threshold", "Soglia time stretching (%)", 75, limits=(0, 100)),
        Setting("Audio/Convert to 16 bit", "Converti in PCM a 16 bit", False),
    ),
    "Sistema e input": (
        Setting("System/Language", "Lingua guest di riserva", "English (US)", LANGUAGES,
                hint="Il core usa la lingua della PS5 quando disponibile."),
        Setting("System/Enter button assignment", "Conferma guest", "Enter with cross", ("Enter with cross", "Enter with circle")),
        Setting("System/Date Format", "Formato data", "ddmmyyyy", ("ddmmyyyy", "yyyymmdd", "mmddyyyy")),
        Setting("System/Time Format", "Formato orario", "clock24", ("clock24", "clock12")),
        Setting("Input/Output/Pad handler mode", "Gestione controller", "Single-threaded", ("Single-threaded", "Multi-threaded")),
        Setting("Input/Output/Keep pads connected", "Mantieni controller connessi", False),
        Setting("Input/Output/Lock overlay input to player one", "Overlay riservato al giocatore 1", False),
        Setting("VFS/Limit disk cache size", "Limita la cache su disco", False),
        Setting("VFS/Disk cache maximum size (MB)", "Limite cache (MB)", 5120, limits=(0, 10240)),
    ),
    "Avanzate": (
        Setting("Video/Handle RSX Memory Tiling", "Supporto tiling RSX", False),
        Setting("Video/Disable Vertex Cache", "Disattiva cache vertici", False),
        Setting("Video/Emulate Special Depth Comparison", "Confronto profondità speciale", False),
        Setting("Video/Force Hardware MSAA Resolve", "Resolve MSAA hardware", False),
        Setting("Video/Disable Blit Engine Upscaling", "Disattiva scaling blit", False),
        Setting("Video/Performance Overlay/Enabled", "Overlay prestazioni", False),
        Setting("Video/Performance Overlay/Enable Framerate Graph", "Grafico FPS", False),
        Setting("Video/Performance Overlay/Enable Frametime Graph", "Grafico frametime", False),
        Setting("Video/Shader Loading Dialog/Allow custom background", "Usa artwork nella schermata shader", True),
        Setting("Video/Shader Loading Dialog/Darkening effect strength", "Oscuramento artwork (%)", 30, limits=(0, 100)),
        Setting("Video/Shader Loading Dialog/Blur effect strength", "Sfocatura artwork (%)", 0, limits=(0, 100)),
    ),
}


def key_parts(key):
    if key.startswith("Input/Output/"):
        return ("Input/Output", key.removeprefix("Input/Output/"))
    return tuple(key.split("/"))


def lookup(config, key, default=None):
    for part in key_parts(key):
        if not isinstance(config, dict) or part not in config:
            return default
        config = config[part]
    return config


def assign(config, key, value):
    *parents, field = key_parts(key)
    for part in parents:
        config = config.setdefault(part, {})
        if not isinstance(config, dict):
            raise ValueError(f"{part}: il profilo deve contenere una sezione YAML.")
    config[field] = value


class ProfileLoader(yaml.BaseLoader):
    def construct_mapping(self, node, deep=False):
        mapping = {}
        for key_node, value_node in node.value:
            key = self.construct_object(key_node, deep=deep)
            if not isinstance(key, str) or key in mapping:
                raise ValueError("Il YAML contiene una chiave duplicata o non valida.")
            mapping[key] = self.construct_object(value_node, deep=deep)
        return mapping


def load_profile(path):
    with path.open("rb") as source:
        content = source.read(1024 * 1024 + 1)
    if len(content) > 1024 * 1024:
        raise ValueError("Profilo YAML superiore a 1 MB.")
    level = 0
    for event in yaml.parse(content, Loader=ProfileLoader):
        if getattr(event, "anchor", None) or getattr(event, "tag", None):
            raise ValueError("Il profilo contiene ancore o tag YAML personalizzati.")
        if isinstance(event, yaml.events.CollectionStartEvent):
            level += 1
            if level > 16:
                raise ValueError("Il profilo contiene troppe sezioni annidate.")
        elif isinstance(event, yaml.events.CollectionEndEvent):
            level -= 1
    doc = yaml.load(content, Loader=ProfileLoader)
    if not isinstance(doc, dict):
        raise ValueError("Il profilo deve essere un documento YAML con sezioni.")
    return validate_profile(doc)


def validate_profile(profile):
    profile = deepcopy(profile)
    for settings in SETTINGS.values():
        for setting in settings:
            value = lookup(profile, setting.key)
            if value is not None:
                assign(profile, setting.key, setting.convert(value))
    for key, value in {
        "Video/Renderer": "Vulkan", "Video/Vulkan/Adapter": "",
        "Audio/Renderer": "SceAudioOut", "Audio/Audio Device": "@@@default@@@",
        "Miscellaneous/Silence All Logs": False,
    }.items():
        assign(profile, key, value)
    # These are host or account settings, not part of a portable title profile.
    profile.pop("Net", None)
    for name in ("Console PSID", "System Name", "HDD Serial Number"):
        if isinstance(profile.get("System"), dict):
            profile["System"].pop(name, None)
    if isinstance(profile.get("VFS"), dict):
        profile["VFS"].pop("Enable /host_root/", None)
    return profile


def export_profile(path, profile):
    profile = validate_profile(profile)
    atomic_write(path, yaml.safe_dump(profile, sort_keys=False, allow_unicode=True).encode("utf-8"))


def atomic_write(path, contents):
    if path.is_symlink() or path.is_junction():
        raise ValueError("Scegli un file locale, senza collegamenti.")
    with NamedTemporaryFile(dir=path.parent, delete=False) as pending:
        temp = Path(pending.name)
        pending.write(contents)
    try:
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)


def disc_details(folder, ird=None, key=None, iso=None):
    report = inspect(folder) if folder else {}
    if iso:
        if not iso.is_file() or iso.suffix.lower() != ".iso" or not iso.stat().st_size:
            raise ValueError("Seleziona un file ISO locale valido.")
        report["iso_bytes"] = iso.stat().st_size
    report.update(verify_disc_files(report.get("title_id"), ird, key))
    return report


def copy_tree(source, target):
    def reject_links(folder, names):
        for name in names:
            child = Path(folder) / name
            if child.is_symlink() or child.is_junction():
                raise ValueError(f"Collegamento non supportato: {child.name}.")
        return ()

    if not source.is_dir() or source.is_symlink() or source.is_junction():
        raise ValueError(f"Cartella non valida: {source}.")
    shutil.copytree(source, target, ignore=reject_links)


def copy_file(source, target):
    if not source.is_file() or source.is_symlink() or source.is_junction():
        raise ValueError(f"File non valido: {source}.")
    shutil.copyfile(source, target)


def require_new(destination, sources):
    if destination.exists() or destination.is_symlink() or not destination.parent.is_dir():
        raise ValueError("Scegli una nuova cartella con una cartella superiore esistente.")
    if any(destination.is_relative_to(path) for path in sources):
        raise ValueError("La destinazione deve essere esterna alle cartelle di origine.")


def read_metadata(path):
    with path.open("rb") as source:
        raw = source.read(256 * 1024 + 1)
    if len(raw) > 256 * 1024:
        raise ValueError("param.json troppo grande.")
    return json.loads(raw.decode("utf-8-sig"))


def saved_menu_title(path, original):
    try:
        metadata = read_metadata(path)
    except (OSError, ValueError):
        # The editable field can still use the disc name while the user selects replacement metadata.
        return original
    localized = metadata.get("localizedParameters") if isinstance(metadata, dict) else None
    if isinstance(localized, dict):
        names = {entry["titleName"].strip() for entry in localized.values()
                 if isinstance(entry, dict) and isinstance(entry.get("titleName"), str) and entry["titleName"].strip()}
        if len(names) == 1:
            name = names.pop()
            if name not in ("PS3 Recompiler", TEMPLATE_TITLE):
                return name
    return original


def checked_metadata(path, title, display, titles=None, *, ppsa="", guest_id=""):
    if path:
        metadata = read_metadata(path)
    else:
        ppsa = assign_title_id(guest_id, ppsa) if guest_id else ppsa.strip().upper()
        if not re.fullmatch(r"PPSA\d{5}", ppsa) or ppsa == "PPSA00000":
            raise ValueError("Inserisci il PPSA assegnato al titolo o scegli un param.json.")
        metadata = {
            "ageLevel": {"default": 0},
            "applicationCategoryType": 0,
            "applicationDrmType": "free",
            "attribute": 0, "attribute2": 0, "attribute3": 0,
            "conceptId": ppsa[4:],
            "contentBadgeType": 1,
            "contentId": f"UP0000-{ppsa}_00-RPCS3RECOMPILER0",
            "contentVersion": "00.001.000",
            "downloadDataSize": 256,
            "gameIntent": {"permittedIntents": [{"intentType": "launchActivity"}]},
            "masterVersion": "00.01",
            "requiredSystemSoftwareVersion": "0x0000000000000000",
            "sdkVersion": "0x0000000000000000",
            "titleId": ppsa,
            "versionFileUri": "",
        }
    serial = metadata.get("titleId") if isinstance(metadata, dict) else None
    if not isinstance(serial, str) or not re.fullmatch(r"PPSA[0-9]{5}", serial) or serial == "PPSA00000":
        raise ValueError("Seleziona un param.json PS5 con PPSA valido assegnato al titolo.")
    content = metadata.get("contentId", "")
    if not isinstance(content, str) or f"-{serial}_" not in content:
        raise ValueError("contentId e titleId nel param.json devono corrispondere.")
    localized = metadata.setdefault("localizedParameters", {})
    if not isinstance(localized, dict):
        raise ValueError("localizedParameters non valido.")
    default = localized.setdefault("defaultLanguage", "en-US")
    if not isinstance(default, str) or not re.fullmatch(r"[a-z]{2,3}(-([A-Z]{2}|\d{3}))?", default):
        raise ValueError("Lingua predefinita del param.json non valida.")
    localized.setdefault(default, {})
    if not isinstance(localized[default], dict):
        raise ValueError("Titolo localizzato non valido.")
    for locale in PS5_LOCALES:
        localized.setdefault(locale, {})
    for locale, settings in localized.items():
        if isinstance(settings, dict):
            settings["titleName"] = (titles or {}).get(locale) or title or settings.get("titleName") or "PS3 Recompiler"
    attributes = metadata.get("attribute3", 0)
    if type(attributes) is not int or not 0 <= attributes <= 0xffffffff:
        raise ValueError("attribute3 non valido nel param.json.")
    if display != "Dal param.json":
        flags = {"Standard": 0, "120 Hz": 0x40, "120 Hz + VRR": 0x40040}
        metadata["attribute3"] = (attributes & ~0x40040) | flags[display]
    if path and guest_id:
        assign_title_id(guest_id, serial)
    return metadata


def disc_titles(disc, locales):
    fields = sfo(disc / "PS3_GAME/PARAM.SFO")
    titles = {locale: fields.get(f"TITLE_{index:02}", "").strip() for index, locale in enumerate(locales)}
    for locale, base in (("fr-CA", "fr-FR"), ("es-419", "es-ES")):
        titles[locale] = titles.get(base, "")
    return titles


def game_metadata(disc, metadata, details, options, ppsa):
    from studio_media import PS3_LOCALES

    original = details["title"]
    chosen = options["title"].strip() or original
    titles = disc_titles(disc, PS3_LOCALES) if chosen == original else None
    return checked_metadata(metadata, chosen, options["display"], titles, ppsa=ppsa, guest_id=details["title_id"])


def check_at9(path):
    with path.open("rb") as source:
        header = source.read(12)
        if header[:4] != b"RIFF" or header[8:12] != b"WAVE":
            raise ValueError("SND0 deve essere un file ATRAC9 (RIFF/WAVE) già convertito.")
        offset = 12
        for _ in range(32):
            source.seek(offset)
            chunk = source.read(8)
            if len(chunk) != 8:
                break
            size = int.from_bytes(chunk[4:], "little")
            if chunk[:4] == b"fmt ":
                fmt = source.read(min(size, 40))
                if len(fmt) >= 40 and fmt[24:40].hex() == "d242e147ba368d4d88fc61654f8c836c":
                    return
                break
            offset += 8 + size + size % 2
    raise ValueError("Il codec di SND0.at9 non risulta ATRAC9.")


NEW_DUMP_SPU_MODE = "Background"

RUNTIME_FLAGS = {
    "spu_isolate": "spu-llvm-isolate.enable",
    "ppu_guard": "ppu-llvm-guard.enable",
    "ppu_coherent": "ppu-coherent.enable",
    "rsx_profile": "rsx-profile.enable",
    "framegen": "framegen.enable",
    "activate_pro": "ps5-pro.enable",
}


def profile_options(profiles, options):
    profiles = [validate_profile(profile) for profile in profiles]
    if options.get("ppu_coherent") and (options["ppu_guard"] or any(
        lookup(p, "Core/PPU Decoder") != "Interpreter (static)" for p in profiles
    )):
        raise ValueError("Interprete PPU coerente: seleziona Interpreter (static) su entrambi i profili e disattiva la rigenerazione LLVM.")
    if options["ppu_guard"] and any(lookup(p, "Core/PPU Decoder", PPU[0]) != PPU[0] for p in profiles):
        raise ValueError("La rigenerazione PPU richiede il decoder LLVM in entrambi i profili.")
    if (options["spu_mode"] != "Standard" or options["spu_isolate"]) and any(
        lookup(p, "Core/SPU Decoder", SPU[0]) != SPU[0] for p in profiles
    ):
        raise ValueError("I profili SPU ibrido, background e isolato richiedono il decoder LLVM.")
    markers = {
        "spu-hybrid.enable": options["spu_mode"] == "Ibrido",
        "spu-async.enable": options["spu_mode"] == "Background",
        **{marker: bool(options.get(key)) for key, marker in RUNTIME_FLAGS.items()},
    }
    return profiles, markers


STREAM_INDEX = "recompiler-stream.idx"
STREAM_BLOCK = 512 * 1024


def index_streams(disc, stage, log):
    """Bind cache blocks to the exact contents of immutable disc files."""
    root = disc / "PS3_GAME/USRDIR"
    previous = 0
    processed = 0
    with (stage / STREAM_INDEX).open("xb") as index:
        index.write(b"RSTREAM1")
        for directory, folders, files in os.walk(root):
            folder = Path(directory)
            folders[:] = sorted(name for name in folders
                                if not (folder / name).is_symlink() and not (folder / name).is_junction())
            for name in sorted(files):
                source = folder / name
                if source.is_symlink() or not source.is_file() or name.upper() == "EBOOT.BIN":
                    continue
                size = source.stat().st_size
                if size < STREAM_BLOCK:
                    continue
                records = (size + STREAM_BLOCK - 1) // STREAM_BLOCK
                if index.tell() + 40 + records * 32 > 32 * 1024 * 1024:
                    return
                relative = source.relative_to(disc).as_posix().encode("utf-8")
                index.write(hashlib.sha256(relative).digest())
                index.write(size.to_bytes(8, "little"))
                with source.open("rb") as stream:
                    before = os.fstat(stream.fileno())
                    remaining = size
                    while remaining:
                        chunk = stream.read(min(remaining, STREAM_BLOCK))
                        if len(chunk) != min(remaining, STREAM_BLOCK):
                            raise OSError(f"{STREAM_INDEX}: {source}")
                        index.write(hashlib.sha256(chunk).digest())
                        remaining -= len(chunk)
                        processed += len(chunk)
                        if processed - previous >= 512 * 1024 * 1024:
                            log(f"{STREAM_INDEX} · {processed // (1024 * 1024)} MiB")
                            previous = processed
                    after = source.stat()
                    if before.st_size != size or after.st_size != size or before.st_mtime_ns != after.st_mtime_ns or not os.path.samestat(before, after):
                        raise OSError(f"{STREAM_INDEX}: {source}")


def install_edition(disc, runtime, firmware, metadata, destination, inplace, profiles,
                    options, art, log, patches=(None, None)):
    from studio_media import build_artwork, place_update, publish_files, stage_native
    from studio_native import require_launcher_file, stage_libc

    details = inspect(disc)
    if runtime:
        if runtime.name.lower() != "eboot.bin" or not runtime.is_file() or runtime.stat().st_size == 0:
            raise ValueError("Seleziona l’eboot.bin di un runtime PS5 già preparato.")
        require_launcher_file(runtime)
    if not (firmware / "sys/external").is_dir():
        raise ValueError("Seleziona una cartella dev_flash con sys/external.")
    profiles, markers = profile_options(profiles, options)
    firmware_in_place = inplace and firmware == disc / "dev_flash"
    local_modules = disc / "sce_module"
    modules = runtime.parent / "sce_module" if runtime else local_modules
    if inplace:
        destination = disc
    else:
        require_new(destination, (disc, firmware, *([runtime.parent] if runtime else [])))
    if destination.is_relative_to(firmware) or (runtime and runtime.parent.is_relative_to(disc) and inplace):
        raise ValueError("Usa sorgenti di runtime e firmware esterne al dump da preparare.")
    ps5 = game_metadata(disc, metadata, details, options, options.get("ppsa", ""))
    markers["framegen-120.enable"] = markers["framegen.enable"] and bool(ps5.get("attribute3", 0) & 0x40)
    known = [STREAM_INDEX, "eboot.bin", "sce_sys", "UPDATE.BIN", "recompiler-title.id", BASE_PROFILE, PRO_PROFILE, *markers]
    if not firmware_in_place:
        known.append("dev_flash")
    if modules != local_modules:
        known.append("sce_module")
    if inplace:
        collisions = [name for name in known if (disc / name).exists() or (disc / name).is_symlink()]
        if collisions:
            raise ValueError("Il dump contiene già file PS5: " + ", ".join(collisions) +
                             ". Esporta il profilo separatamente o scegli una nuova destinazione.")
    with TemporaryDirectory(prefix=".recompiler-", dir=disc if inplace else destination.parent) as temp:
        pending = Path(temp) / "title"
        pending.mkdir()
        overlay = Path(temp) / "overlay" if inplace else pending
        write_patch_files(overlay / "recompiler-data", *patches)
        if options["spu_isolate"]:
            from studio_native import stage_spu_emitter
            stage_spu_emitter(pending, runtime)
        sce = pending / "sce_sys"
        sce.mkdir()
        if not art.get("icon0"):
            copy_file(ASSETS / "icon0.png", sce / "icon0.png")
        build_artwork(sce, art)
        if runtime:
            place_update(pending, details["title_id"], runtime, art.get("update_bundle"))
            copy_file(runtime, pending / "eboot.bin")
        else:
            log("Genero EBOOT dal core incluso…")
            stage_native(pending, details["title_id"], art.get("update_bundle"))
        if modules.is_dir() and (not inplace or modules != local_modules):
            copy_tree(modules, pending / "sce_module")
        if runtime is None or not (pending / "sce_module/libc.prx").is_file():
            stage_libc(overlay if inplace and modules == local_modules else pending)
        (sce / "param.json").write_text(json.dumps(ps5, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        (pending / "recompiler-title.id").write_text(ps5["titleId"] + "\n", encoding="ascii")
        if not firmware_in_place:
            log("Copio il firmware locale…")
            copy_tree(firmware, pending / "dev_flash")
        export_profile(pending / BASE_PROFILE, profiles[0])
        export_profile(pending / PRO_PROFILE, profiles[1])
        for marker, enabled in markers.items():
            if enabled:
                (pending / marker).touch(exist_ok=False)
        if inplace:
            index_streams(disc, pending, log)
            moved = []
            try:
                for entry in pending.iterdir():
                    target = disc / entry.name
                    if target.exists() or target.is_symlink():
                        raise FileExistsError(target)
                    entry.rename(target)
                    moved.append((target, entry))
                if overlay.is_dir():
                    publish_files(overlay, disc)
            except BaseException:
                for target, entry in reversed(moved):
                    target.rename(entry)
                raise
        else:
            log("Copia del dump nella nuova cartella…")
            private = disc / "recompiler-data"
            if private.is_symlink() or private.is_junction():
                raise ValueError(f"Collegamento non supportato: {private.name}.")
            if (private / "dev_hdd0").is_dir():
                exported = pending / "recompiler-data"
                exported.mkdir(exist_ok=True)
                copy_tree(private / "dev_hdd0", exported / "dev_hdd0")
                from studio_pkg import UPDATE_INDEX, DLC_INDEX
                for index in (UPDATE_INDEX, DLC_INDEX):
                    if (private / index).is_file():
                        copy_file(private / index, exported / index)
            copy_tree(disc / "PS3_GAME", pending / "PS3_GAME")
            index_streams(pending, pending, log)
            copy_file(disc / "PS3_DISC.SFB", pending / "PS3_DISC.SFB")
            if destination.exists() or destination.is_symlink():
                raise FileExistsError(destination)
            pending.rename(destination)
    return f"{details['title_id']} → {ps5['titleId']} • {destination}"


def add_licenses(pending, user, licenses):
    if not re.fullmatch(r"\d{8}", user):
        raise ValueError("L’utente locale deve avere otto cifre.")
    if not licenses:
        return
    target = pending / "dev_hdd0/home" / user / "exdata"
    target.mkdir(parents=True)
    for path in licenses:
        extension = path.suffix.lower()
        if extension not in (".rap", ".edat") or (extension == ".rap" and path.stat().st_size != 16):
            raise ValueError("Formato licenza locale non valido.")
        name = path.stem + extension
        if (target / name).exists():
            raise ValueError("Due licenze hanno lo stesso nome.")
        copy_file(path, target / name)


def write_patch_files(folder, patch, enablement):
    if patch:
        (folder / "patches").mkdir(parents=True, exist_ok=True)
        copy_file(patch, folder / "patches/patch.yml")
    if enablement:
        folder.mkdir(parents=True, exist_ok=True)
        copy_file(enablement, folder / "patch_config.yml")


def stage_private(disc, installed, destination, user, licenses, patch, enablement):
    title = inspect(disc)["title_id"]
    sources = [] if destination == disc / "recompiler-data" else [disc]
    if installed:
        sources.append(installed)
        meta = sfo(installed / "PARAM.SFO")
        if meta.get("TITLE_ID") != title:
            raise ValueError("La cartella installata non corrisponde al TITLE_ID del dump.")
    if not any((installed, licenses, patch, enablement)):
        raise ValueError("Scegli i dati privati da preparare.")
    merge = destination == disc / "recompiler-data" and destination.is_dir()
    if not merge:
        require_new(destination, sources)
    with TemporaryDirectory(prefix=".recompiler-data-", dir=destination.parent) as temp:
        pending = Path(temp) / "data"
        pending.mkdir()
        if installed:
            target = pending / "dev_hdd0/game" / title
            target.parent.mkdir(parents=True)
            copy_tree(installed, target)
        add_licenses(pending, user, licenses)
        write_patch_files(pending, patch, enablement)
        if merge:
            from studio_media import publish_files
            publish_files(pending, destination)
        else:
            if destination.exists() or destination.is_symlink():
                raise FileExistsError(destination)
            pending.rename(destination)
    return f"Dati privati per {title} • {destination}"


def summarize_log(path):
    tokens = ("RECOMPILER_VIDEOOUT", "RECOMPILER_SIXAXIS", "RECOMPILER_TITLE_UPDATE",
              "RECOMPILER_CACHE_CLEANUP", "RECOMPILER_CADENCE", "RECOMPILER_SPU_PROFILE",
              "RECOMPILER_PPU_PROFILE", "RECOMPILER_GRAPHICS_PROFILE", "RECOMPILER_CORE_BLOCKED")
    with path.open("rb") as source:
        source.seek(max(0, path.stat().st_size - 16 * 1024 * 1024))
        lines = source.read().decode("utf-8", "replace").splitlines()
    latest = {}
    for line in lines:
        for token in tokens:
            if token in line:
                latest[token] = line[line.index(token):][:300]
                break
    return "\n".join(latest.values()) or "Nessun evento del core trovato nella parte finale del log."


def cache_marker(folder, enabled):
    inspect(folder)
    if not (folder / "eboot.bin").is_file() or not (folder / BASE_PROFILE).is_file():
        raise ValueError("Seleziona un titolo PS5 preparato con il recompiler.")
    marker = folder / "clear-cache.enable"
    if marker.is_junction() or marker.is_symlink():
        raise ValueError("Il marker della cache punta a un collegamento.")
    if enabled and not marker.exists():
        marker.touch(exist_ok=False)
    if not enabled and marker.exists():
        if not marker.is_file() or marker.stat().st_size:
            raise ValueError("Il percorso del marker non è un file vuoto.")
        marker.unlink()
