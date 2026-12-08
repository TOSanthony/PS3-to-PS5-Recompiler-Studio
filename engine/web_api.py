#!/usr/bin/env python3
"""Backend en ligne de commande pour l'interface web (PHP) de PS3 to PS5 Recompiler Studio.

Commandes (sortie JSON sur stdout) :
  settings                      schéma des réglages (traduit)
  scan ROOT [PROFONDEUR]        liste les dumps PS3 trouvés sous ROOT
  fw-status                     état du firmware PS3 4.93 en cache
  fw-download JOBDIR            télécharge et extrait le firmware (écrit status.json)
  run JOBDIR                    exécute JOBDIR/job.json, écrit status.json et log.txt
  pkg-make JOBDIR               crée le .pkg PS5 d'un jeu préparé (JOBDIR/job.json : game, pkg_dir, kraken)
  pkg-list DISC DIR             PKG (updates/DLC) et licences trouvés dans DIR pour ce dump, + état déjà importé
  pkg-import JOBDIR             importe les PKG/licences de JOBDIR/job.json (écrit status.json et log.txt)
  verify DISC IRD KEY ISO       vérifie le dump (IRD, clé de disque, ISO) ; '-' = non fourni
  compat SERIAL                 note de compatibilité RPCS3 (index local)
  compat-refresh                met à jour l'index de compatibilité RPCS3
  recommend SERIAL              réglages graphiques recommandés par la base RPCS3
  patch-catalog                 télécharge/actualise le catalogue de patchs RPCS3
  patch-list DISC               patchs RPCS3 applicables à ce dump et leur état
  patch-save DISC JSON          enregistre la sélection de patchs (liste d'indices JSON)
  audio-preview IN OUT.wav      décode un audio (WAV 48 kHz) pour l'écoute
  audio-export IN OUT.at9       convertit un audio en SND0 ATRAC9
  audio-decode IN OUT.wav       (interne) convertit un audio en WAV 48 kHz stéréo
  version                       affiche la version du moteur
"""
from __future__ import annotations

import json
import os
import sys
import time
import traceback
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

LANG = os.environ.get("RECOMPILER_LANG", "fr-FR")
DISPLAY_MODES = ("Dal param.json", "Standard", "120 Hz", "120 Hz + VRR")
SPU_MODES = ("Standard", "Ibrido", "Background")
FLAGS = ("activate_pro", "ppu_guard", "ppu_coherent", "rsx_profile", "framegen", "spu_isolate")


def emit(value):
    sys.stdout.write(json.dumps(value, ensure_ascii=False))
    sys.stdout.write("\n")


def tr(text):
    from studio_locale import translated
    return translated(text, LANG)


def cmd_settings():
    import studio_core as core
    groups = []
    for name, settings in core.SETTINGS.items():
        items = []
        for s in settings:
            kind = "bool" if type(s.default) is bool else "int" if type(s.default) is int else "choice" if s.options else "text"
            items.append({"key": s.key, "title": tr(s.title), "default": s.default, "type": kind,
                          "options": list(s.options), "limits": list(s.limits), "hint": tr(s.hint) if s.hint else ""})
        groups.append({"name": tr(name), "settings": items})
    emit({"groups": groups, "display_modes": list(DISPLAY_MODES), "spu_modes": list(SPU_MODES),
          "default_spu_mode": core.NEW_DUMP_SPU_MODE,
          "flags": {
              "activate_pro": "Activer le mode PS5 Pro", "ppu_guard": "Régénération PPU (LLVM)",
              "ppu_coherent": "Interpréteur PPU cohérent", "rsx_profile": "Diagnostic RSX",
              "framegen": "Génération d'images (frame generation)", "spu_isolate": "Isolation SPU LLVM"}})


def cmd_scan(root, depth="3"):
    from backend.prepare_dump import inspect
    root = Path(root).resolve(strict=True)
    limit = int(depth)
    found = []

    def walk(folder, level):
        if (folder / "PS3_DISC.SFB").is_file() and (folder / "PS3_GAME").is_dir():
            entry = {"path": str(folder), "name": folder.name, "prepared": (folder / "eboot.bin").is_file(),
                     "icon": (folder / "PS3_GAME/ICON0.PNG").is_file()}
            try:
                entry.update(inspect(folder))
            except (OSError, ValueError) as error:
                entry["error"] = str(error)
            found.append(entry)
            return
        if level >= limit:
            return
        try:
            children = sorted(p for p in folder.iterdir() if p.is_dir() and not p.is_symlink() and not p.name.startswith((".", "@")))
        except OSError:
            return
        for child in children:
            walk(child, level + 1)

    walk(root, 0)
    emit({"root": str(root), "games": found})


def cmd_fw_status():
    import studio_firmware as fw
    cached = fw.last_firmware()
    emit({"ready": bool(cached), "path": str(cached[0]) if cached else None})


def cmd_fw_download(folder):
    """Télécharge le firmware ; écrit status.json/log.txt dans FOLDER (même protocole que « run »)."""
    job = Job(folder)
    try:
        import studio_firmware as fw
        job.write("running", "Téléchargement du firmware PS3 4.93…")
        result = fw.download_official(job.progress)
        job.write("done", "Firmware PS3 prêt.", path=str(result[0]))
    except BaseException as error:  # noqa: BLE001
        with job.logfile.open("a", encoding="utf-8") as out:
            out.write(traceback.format_exc())
        job.write("error", str(error) or error.__class__.__name__)
        return 1
    return 0


class Job:
    def __init__(self, folder):
        self.folder = Path(folder)
        self.status = self.folder / "status.json"
        self.logfile = self.folder / "log.txt"

    def write(self, state, message, **extra):
        data = {"state": state, "message": message, "time": time.time(), **extra}
        tmp = self.status.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        tmp.replace(self.status)

    def progress(self, message):
        message = tr(str(message))
        with self.logfile.open("a", encoding="utf-8") as out:
            out.write(f"{time.strftime('%H:%M:%S')} {message}\n")
        self.write("running", str(message))


# ---------- Contenu supplémentaire : PKG, vérification, compatibilité RPCS3, patchs, audio ----------

def walk_files(folder, wanted, depth=2, limit=2000):
    found = []

    def walk(path, level):
        try:
            children = sorted(path.iterdir())
        except OSError:
            return
        for child in children:
            if len(found) >= limit or child.is_symlink() or child.name.startswith((".", "@")):
                continue
            if child.is_dir():
                if level < depth:
                    walk(child, level + 1)
            elif child.suffix.lower() in wanted:
                found.append(child)

    walk(folder, 0)
    return found


def title_version(disc):
    """Version du jeu : celle de l'update importé s'il y en a un, sinon celle du dump."""
    import re
    import studio_core as core
    import studio_pkg as pkg
    from backend.prepare_dump import inspect
    info = inspect(disc)
    sfo = pkg.private_game(disc, info["title_id"]) / "PARAM.SFO"
    if sfo.is_file():
        fields = core.sfo(sfo)
        if fields.get("TITLE_ID") == info["title_id"] and re.fullmatch(r"\d{2}\.\d{2}", fields.get("APP_VER", "")):
            return info["title_id"], fields["APP_VER"]
    version = info.get("app_version") or ""
    return info["title_id"], version if re.fullmatch(r"\d{2}\.\d{2}", version) else ""


# ---------- Création du .pkg PS5 (ps5-dump-forge, installé dans bin/ depuis ⚙ Paramètres) ----------

KRAKEN = ("fast", "balanced", "smallest", "stored")


def forge_path():
    return Path(os.environ.get("RECOMPILER_NATIVE") or HERE / "bin") / "ps5-dump-forge"


def prepared_title(game):
    marker = game / "recompiler-title.id"
    if marker.is_file():
        text = marker.read_text(encoding="utf-8", errors="replace").strip()
        if text:
            return text
    try:
        return str(json.loads((game / "sce_sys/param.json").read_text(encoding="utf-8-sig")).get("titleId", "")).strip()
    except (OSError, ValueError):
        return ""


def build_pkg(game, outdir, kraken, log):
    """Appelle `ps5-dump-forge convert <jeu> --to pkg` ; retourne le chemin du .pkg créé."""
    import re
    import subprocess
    forge = forge_path()
    if not forge.is_file():
        raise ValueError("L'outil de création de PKG est absent : télécharge « ps5-dump-forge » dans ⚙ Paramètres.")
    game = Path(game).resolve(strict=True)
    if not (game / "eboot.bin").is_file() or not (game / "sce_sys/param.json").is_file():
        raise ValueError("Ce dossier n'est pas un jeu préparé (eboot.bin et sce_sys/param.json attendus).")
    outdir = Path(outdir).resolve(strict=True)
    kraken = kraken if kraken in KRAKEN else "fast"
    title = re.sub(r"[^A-Za-z0-9_-]", "", prepared_title(game)) or re.sub(r"[^A-Za-z0-9_-]", "", game.name) or "game"
    out = outdir / f"{title}.pkg"
    n = 2
    while out.exists():
        out = outdir / f"{title}-{n}.pkg"
        n += 1
    command = [str(forge), "convert", str(game), "--to", "pkg", "-o", str(out), "--kraken", kraken,
               "--threads", str(max(1, (os.cpu_count() or 2) - 1))]
    log(f"Création du PKG : {out.name} (compression {kraken})…")
    process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace", bufsize=1)
    started = last = time.time()
    tail = []
    for line in process.stdout:
        line = line.strip()
        if not line:
            continue
        if line.startswith("{"):
            if time.time() - last >= 15:
                last = time.time()
                log(f"Création du PKG en cours… {int(last - started)} s")
            continue
        tail = (tail + [line])[-6:]
        log(line)
    code = process.wait()
    if code != 0 or not out.is_file():
        out.unlink(missing_ok=True)
        raise ValueError("Création du PKG impossible : " + (tail[-1] if tail else f"code {code}"))
    log(f"PKG prêt : {out} ({out.stat().st_size // (1024 * 1024)} Mo)")
    return out


def find_ci(folder, name):
    try:
        return next((item for item in Path(folder).iterdir() if item.name.lower() == name.lower() and item.is_file()), None)
    except OSError:
        return None


def auto_art(disc, work, art, log):
    """Visuels par défaut pris dans PS3_GAME : ICON0.PNG centré (sans mise à l'échelle) sur 512x512
    transparent ; PIC1.PNG utilisé comme pic0 et pic1. Les visuels choisis à la main restent prioritaires."""
    from PIL import Image
    game = disc / "PS3_GAME"
    if not game.is_dir():
        return
    if not art.get("icon0") and (icon := find_ci(game, "ICON0.PNG")):
        with Image.open(icon) as source:
            source = source.convert("RGBA")
        if max(source.size) > 512:
            source.thumbnail((512, 512), Image.Resampling.LANCZOS)
        canvas = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
        canvas.paste(source, ((512 - source.width) // 2, (512 - source.height) // 2))
        target = work / "auto-icon0.png"
        canvas.save(target, "PNG")
        art["icon0"] = target
        log("icon0.png : ICON0.PNG de PS3_GAME centré sur 512×512 transparent.")
    if not art.get("pic1") and not art.get("pic0") and (pic := find_ci(game, "PIC1.PNG")):
        art["pic1"] = art["pic0"] = pic
        log("pic0 et pic1 : PIC1.PNG de PS3_GAME.")


def cmd_pkg_make(folder):
    job = Job(folder)
    try:
        spec = json.loads((job.folder / "job.json").read_text(encoding="utf-8"))
        job.write("running", "Création du PKG…")
        out = build_pkg(spec["game"], spec["pkg_dir"], str(spec.get("kraken", "fast")), job.progress)
        job.write("done", f"PKG créé : {out}", pkg=str(out))
    except BaseException as error:  # noqa: BLE001
        with job.logfile.open("a", encoding="utf-8") as log:
            log.write(traceback.format_exc())
        job.write("error", tr(str(error)) or error.__class__.__name__)
        return 1
    return 0


def cmd_pkg_list(disc, folder):
    import studio_pkg as pkg
    from backend.prepare_dump import inspect
    disc = Path(disc).resolve(strict=True)
    serial = inspect(disc)["title_id"]
    folder = Path(folder).resolve(strict=True)
    files = walk_files(folder, (".pkg", ".rap", ".edat"))
    pkgs, licenses = [], []
    for path in files:
        if path.suffix.lower() == ".pkg":
            if path.stem[-3:-2] == "_" and path.stem[-2:].isdigit() and path.stem[-2:] != "00" \
                    and path.with_name(path.stem[:-2] + "00.pkg").is_file():
                continue  # partie suivante d'un PKG multi-fichiers
            pkgs.append(path)
        else:
            licenses.append(path)
    infos, errors = pkg.describe_packages(pkgs, serial)
    other = [e for e in errors if " · Il PKG è per " in e]  # PKG d'un autre jeu : ignorés
    errors = [tr(e.split(" · ", 1)[0] + " · " + e.split(" · ", 1)[1]) for e in errors if e not in other]
    associated, separate, lerrors = pkg.package_licenses(infos, licenses, serial)
    own = {p for lst in associated.values() for p in lst} | set(separate)
    installed = {}
    private = pkg.private_game(disc, serial)
    if (private / "PARAM.SFO").is_file():
        import studio_core as core
        installed["update_version"] = core.sfo(private / "PARAM.SFO").get("APP_VER")
    try:
        installed["dlc_files"] = len(pkg.dlc_records(disc / "recompiler-data", serial))
    except (OSError, ValueError):
        installed["dlc_files"] = 0
    emit({"serial": serial, "folder": str(folder), "ignored": len(other),
          "packages": [{"path": str(i.path), "name": i.path.name, "content_id": i.content_id, "title": i.title, "update": i.update,
                        "version": i.version, "size": i.size + sum(seg[1] for seg in i.segments),
                        "licenses": [str(x) for x in associated.get(i.content_id.casefold(), [])]} for i in infos],
          "licenses": [str(x) for x in separate if x in own],
          "errors": errors + [tr(e) for e in lerrors], "installed": installed})


def cmd_pkg_import(folder):
    job = Job(folder)
    try:
        spec = json.loads((job.folder / "job.json").read_text(encoding="utf-8"))
        import studio_pkg as pkg
        from backend.prepare_dump import inspect
        job.write("running", "Analyse des PKG…")
        disc = Path(spec["disc"]).resolve(strict=True)
        serial = inspect(disc)["title_id"]
        paths = [Path(p).resolve(strict=True) for p in spec.get("pkgs", [])]
        extra = [Path(p).resolve(strict=True) for p in spec.get("licenses", [])]
        infos, errors = pkg.describe_packages(paths, serial)
        if errors:
            raise ValueError(tr(errors[0]))
        associated, separate, lerrors = pkg.package_licenses(infos, extra, serial)
        if lerrors:
            raise ValueError(tr(lerrors[0]))
        licenses = [p for lst in associated.values() for p in lst] + list(separate)
        updates, dlcs, version = pkg.import_packages(disc, [i.path for i in infos], job.progress, str(spec.get("user", "00000001")), licenses)
        job.write("done", f"Importé : {updates} update, {dlcs} DLC" + (f" · version {version}" if version else "") + ".")
    except BaseException as error:  # noqa: BLE001
        with job.logfile.open("a", encoding="utf-8") as out:
            out.write(traceback.format_exc())
        job.write("error", tr(str(error)) or error.__class__.__name__)
        return 1
    return 0


def cmd_verify(disc, ird="-", key="-", iso="-"):
    import studio_core as core
    opt = lambda value: None if value in ("", "-") else Path(value).resolve(strict=True)  # noqa: E731
    report = core.disc_details(Path(disc).resolve(strict=True), opt(ird), opt(key), opt(iso))
    notes = []
    if "ird_id" in report:
        notes.append(f"IRD valide : {report['ird_id']} · {report.get('ird_title', '')} (v{report.get('ird_version')})")
    if report.get("key_matches_ird"):
        notes.append("La clé de disque correspond à l'IRD.")
    elif report.get("key_format_valid"):
        notes.append("Clé de disque au bon format (sans IRD, elle ne peut pas être comparée).")
    if "iso_bytes" in report:
        notes.append(f"ISO : {report['iso_bytes']} octets.")
    emit({"report": report, "notes": notes, "ok": True})


def cmd_compat(serial):
    import studio_rpcs3 as rpcs3
    index = rpcs3.local_compatibility()
    emit({"serial": serial, "status": index.statuses.get(serial) if index else None,
          "checked": index.checked.isoformat() if index else None, "url": rpcs3.compatibility_url(serial)})


def cmd_compat_refresh():
    import studio_rpcs3 as rpcs3
    index = rpcs3.refresh_compatibility()
    emit({"games": len(index.statuses), "checked": index.checked.isoformat()})


def cmd_recommend(serial):
    import studio_rpcs3 as rpcs3
    results, skipped, cached = rpcs3.load_recommendations(serial)
    emit({"serial": serial, "cached": bool(cached), "skipped": skipped,
          "settings": [{"key": s.key, "title": tr(s.title), "value": v} for s, v in results]})


def patch_context(disc):
    import studio_rpcs3 as rpcs3
    serial, version = title_version(Path(disc).resolve(strict=True))
    catalog_file = rpcs3.DATA_DIR / "patch.yml"
    if not catalog_file.is_file():
        return serial, version, None, [], None
    document = rpcs3.parse_catalog(rpcs3.read_file(catalog_file))
    rows = rpcs3.matching_patches(document, serial, version)
    return serial, version, catalog_file, rows, document


def cmd_patch_catalog():
    import studio_rpcs3 as rpcs3
    emit({"updated": bool(rpcs3.download_catalog())})


def cmd_patch_list(disc):
    import studio_rpcs3 as rpcs3
    serial, version, catalog, rows, _ = patch_context(disc)
    if catalog is None:
        emit({"serial": serial, "version": version, "catalog": False, "patches": []})
        return
    paths = rpcs3.title_patch_paths(serial, version)
    prefs = rpcs3.patch_preferences(paths[1])
    emit({"serial": serial, "version": version, "catalog": True,
          "patches": [{"id": i, "name": r.name, "game": r.game, "version": r.version, "group": r.group, "notes": r.notes,
                       "enabled": rpcs3.preference(prefs, r)} for i, r in enumerate(rows)]})


def cmd_patch_save(disc, selection):
    import studio_rpcs3 as rpcs3
    serial, version, catalog, rows, _ = patch_context(disc)
    if catalog is None:
        raise ValueError("Scarica le patch RPCS3 oppure scegli un catalogo patch.yml locale.")
    chosen = set(json.loads(selection))
    paths = rpcs3.title_patch_paths(serial, version)
    rpcs3.save_title_patches(paths, rpcs3.read_file(catalog), rpcs3.patch_preferences(paths[1]),
                             [(r, i in chosen) for i, r in enumerate(rows)])
    emit({"saved": len(chosen)})


def cmd_audio_preview(source, target):
    import studio_media as media
    media.decode_pcm(Path(source), Path(target))
    emit({"ok": True})


def cmd_audio_export(source, target):
    import studio_media as media
    media.convert_audio(Path(source), Path(target))
    emit({"ok": True, "size": Path(target).stat().st_size})


def as_dict(value):
    """PHP encode un tableau vide en [] : on le traite comme un objet vide."""
    return value if isinstance(value, dict) else {}


def build_profiles(spec):
    import studio_core as core
    profiles = []
    for name in ("base", "pro"):
        values = {**as_dict(spec.get("settings")), **as_dict(spec.get(f"settings_{name}"))}
        config = {}
        for settings in core.SETTINGS.values():
            for setting in settings:
                value = values.get(setting.key, setting.default)
                core.assign(config, setting.key, setting.convert(value))
        profiles.append(core.validate_profile(config))
    return tuple(profiles)


def run_job(folder):
    job = Job(folder)
    try:
        job.write("running", "Démarrage…")
        spec = json.loads((job.folder / "job.json").read_text(encoding="utf-8"))
        import studio_core as core
        import studio_firmware as fw
        import studio_media as media
        import studio_pkg as pkg
        from backend.prepare_dump import inspect

        disc = Path(spec["disc"]).resolve(strict=True)
        inspect(disc)
        inplace = bool(spec.get("inplace", True))
        destination = disc if inplace else Path(spec["output"]).resolve()
        display = spec.get("display", DISPLAY_MODES[0])
        spu_mode = spec.get("spu_mode", core.NEW_DUMP_SPU_MODE)
        if display not in DISPLAY_MODES or spu_mode not in SPU_MODES:
            raise ValueError("Option invalide.")
        options = {"display": display, "spu_mode": spu_mode, "title": str(spec.get("title", "")),
                   "ppsa": str(spec.get("ppsa", "")), "inplace": inplace}
        options.update({key: bool(as_dict(spec.get("flags")).get(key)) for key in FLAGS})
        profiles = build_profiles(spec)
        param = disc / "sce_sys/param.json"
        param = param if param.is_file() else None
        art = {key: None for key in ("icon0", "pic0", "pic1", "snd0", "update_bundle")}
        for key in ("icon0", "pic0", "pic1", "snd0"):
            if as_dict(spec.get("art")).get(key):
                art[key] = Path(spec["art"][key]).resolve(strict=True)
        auto_art(disc, job.folder, art, job.progress)
        existing = inplace and (destination / "eboot.bin").is_file()
        progress = job.progress

        with TemporaryDirectory(prefix=".studio-update-", dir=disc.parent) as temp:
            firmware = fw.for_title(disc, None, None, progress)
            index = pkg.update_index(disc)
            if index:
                source = pkg.private_game(disc, inspect(disc)["title_id"])
                if (source / "PARAM.SFO").is_file():
                    progress("Création de l'archive de mise à jour…")
                    bundle = Path(temp) / "update"
                    core.pack(disc, source, bundle, include=index)
                    art["update_bundle"] = bundle
            import studio_rpcs3 as rpcs3
            serial, version = title_version(disc)
            catalog, enablement = rpcs3.title_patch_paths(serial, version)
            patches = (catalog if catalog.is_file() else None, enablement if enablement.is_file() else None)
            if any(patches):
                progress("Patchs RPCS3 sélectionnés : inclus dans la préparation.")
            if existing:
                result = media.update_existing(disc, None, param, profiles, options, art, progress, firmware, patches)
            else:
                result = core.install_edition(disc, None, firmware, param, destination, inplace,
                                              profiles, options, art, progress, patches)
        extra = {}
        if spec.get("make_pkg"):
            pkg_dir = spec.get("pkg_dir") or str(destination.parent)
            extra["pkg"] = str(build_pkg(destination, pkg_dir, str(spec.get("kraken", "fast")), progress))
        job.write("done", "Terminé." + (f" PKG : {extra['pkg']}" if extra else ""),
                  result=result if isinstance(result, (str, int, float, bool, type(None))) else str(result), **extra)
    except BaseException as error:  # noqa: BLE001 - toute erreur doit finir dans status.json
        detail = traceback.format_exc()
        with job.logfile.open("a", encoding="utf-8") as out:
            out.write(detail)
        job.write("error", tr(str(error)) or error.__class__.__name__)
        return 1
    return 0


def main(argv):
    if not argv:
        print(__doc__)
        return 2
    command, args = argv[0], argv[1:]
    try:
        if command == "settings":
            cmd_settings()
        elif command == "scan":
            cmd_scan(*args)
        elif command == "fw-status":
            cmd_fw_status()
        elif command == "fw-download":
            return cmd_fw_download(*args)
        elif command == "run":
            return run_job(*args)
        elif command == "pkg-make":
            return cmd_pkg_make(*args)
        elif command == "pkg-list":
            cmd_pkg_list(*args)
        elif command == "pkg-import":
            return cmd_pkg_import(*args)
        elif command == "verify":
            cmd_verify(*args)
        elif command == "compat":
            cmd_compat(*args)
        elif command == "compat-refresh":
            cmd_compat_refresh()
        elif command == "recommend":
            cmd_recommend(*args)
        elif command == "patch-catalog":
            cmd_patch_catalog()
        elif command == "patch-list":
            cmd_patch_list(*args)
        elif command == "patch-save":
            cmd_patch_save(*args)
        elif command == "audio-preview":
            cmd_audio_preview(*args)
        elif command == "audio-export":
            cmd_audio_export(*args)
        elif command == "audio-decode":
            import studio_audio_decode
            studio_audio_decode.decode(*args)
        elif command == "version":
            emit({"engine": "ps3web-engine 1.3", "frozen": bool(getattr(sys, "frozen", False)), "python": sys.version.split()[0]})
        else:
            print(__doc__)
            return 2
    except (OSError, ValueError, SystemExit, KeyError, TypeError) as error:
        if isinstance(error, SystemExit) and not error.code:
            return 0
        emit({"error": tr(str(error)) or error.__class__.__name__})
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
