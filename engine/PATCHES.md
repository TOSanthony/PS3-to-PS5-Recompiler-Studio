# Modifications apportées au code d'origine (GPL-2.0, exigence de signalement)
Base : PS3-TO-PS5-RECOMPILER-STUDIO v1.0, Michele Media. Modifié le 2026-12-06 pour tourner sous Linux.

- `studio_ids.py`, `studio_firmware.py`, `studio_rpcs3.py`, `studio_locale.py` : dossier de données = `$RECOMPILER_DATA` (au lieu de `%LOCALAPPDATA%`).
- `studio_native.py` : appelle `bin/studio-eboot` (build Linux) au lieu de `studio-eboot.exe` ; plus de `CREATE_NO_WINDOW`.
- `studio_media.py` : textures BC7 écrites en Python (`etcpak`) au lieu de `texconv.exe` ; décodage audio via `toolchains/studio_audio_decode.py` (PyAV) ; encodeur ATRAC9 = `bin/studio-atrac9`.
- `toolchains/launcher/studio_eboot.cpp`, `toolchains/atrac9/studio_encoder.cpp` : `wmain` → `main`, suppression de `<io.h>`/`_setmode`. Reconstruction : `engine/build_tools.sh`.
- `studio_native.py` : `runtime.elf`, `libc.prx`, `spu-llvm-emitter.elf` lus dans `$RECOMPILER_NATIVE` (dossier `bin/` externe).
- Ajouts : `web_api.py` (CLI JSON), `*.php` à la racine (dont `carchive.php`, lecteur PyInstaller en PHP, et `components.php`, téléchargeur par tranches).
- Non inclus : `studio.py` (interface Tk Windows), scripts PowerShell, `.exe` Windows.
Licences : voir `LICENSE`, `CREDITS.md`, `assets/licenses/`. Les sources C++ de `bin/` sont dans `toolchains/`.
- `web_api.py` 1.1 : commandes `pkg-list`, `pkg-import`, `verify`, `compat`, `compat-refresh`, `recommend`, `patch-catalog`, `patch-list`, `patch-save`, `audio-preview`, `audio-export` (mêmes fonctions du moteur que l'interface Windows).
