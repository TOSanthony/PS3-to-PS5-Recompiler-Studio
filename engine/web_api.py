#!/usr/bin/env python3
"""Backend en ligne de commande pour l'interface web (PHP) de PS3 to PS5 Recompiler Studio.

Commandes (sortie JSON sur stdout) :
  settings                      schéma des réglages (traduit)
  scan ROOT [PROFONDEUR]        liste les dumps PS3 trouvés sous ROOT
  fw-status                     état du firmware PS3 4.93 en cache
  fw-download JOBDIR            télécharge et extrait le firmware (écrit status.json)
  run JOBDIR                    exécute JOBDIR/job.json, écrit status.json et log.txt
  restore EXE                   extrait le runtime PS5 de la release officielle Recompiler-Studio.exe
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
        with self.logfile.open("a", encoding="utf-8") as out:
            out.write(f"{time.strftime('%H:%M:%S')} {message}\n")
        self.write("running", str(message))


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
            if existing:
                result = media.update_existing(disc, None, param, profiles, options, art, progress, firmware, (None, None))
            else:
                result = core.install_edition(disc, None, firmware, param, destination, inplace,
                                              profiles, options, art, progress, (None, None))
        job.write("done", "Terminé.", result=result if isinstance(result, (str, int, float, bool, type(None))) else str(result))
    except BaseException as error:  # noqa: BLE001 - toute erreur doit finir dans status.json
        detail = traceback.format_exc()
        with job.logfile.open("a", encoding="utf-8") as out:
            out.write(detail)
        job.write("error", str(error) or error.__class__.__name__)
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
        elif command == "restore":
            import restore_linux
            restore_linux.restore(Path(args[0]))
        elif command == "audio-decode":
            import studio_audio_decode
            studio_audio_decode.decode(*args)
        elif command == "version":
            emit({"engine": "ps3web-engine 1.0", "frozen": bool(getattr(sys, "frozen", False)), "python": sys.version.split()[0]})
        else:
            print(__doc__)
            return 2
    except (OSError, ValueError, SystemExit) as error:
        if isinstance(error, SystemExit) and not error.code:
            return 0
        emit({"error": str(error)})
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
