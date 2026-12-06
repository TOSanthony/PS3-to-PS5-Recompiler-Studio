#!/bin/sh
# Construit le binaire autonome engine-dist/ps3web-engine/ (Linux x86_64, glibc >= 2.28) avec PyInstaller.
# Prérequis : uv (https://github.com/astral-sh/uv). Un Python « standalone » (glibc 2.17) est téléchargé par uv.
set -eu
cd "$(dirname "$0")"
ROOT=$(pwd)
export UV_PYTHON_INSTALL_DIR="$ROOT/.build/py" UV_CACHE_DIR="$ROOT/.build/cache" PYINSTALLER_CONFIG_DIR="$ROOT/.build/pyi"
UV=${UV:-uv}
$UV venv --clear --python 3.13 --managed-python .build/venv
$UV pip install --python .build/venv/bin/python -q pyyaml pillow pycryptodome av etcpak pyinstaller==6.22.2
rm -rf .build/work engine-dist
.build/venv/bin/pyinstaller --noconfirm --onedir --name ps3web-engine --distpath engine-dist --workpath .build/work --specpath .build/work \
  --paths engine \
  --hidden-import studio_core --hidden-import studio_media --hidden-import studio_pkg --hidden-import studio_firmware \
  --hidden-import studio_native --hidden-import studio_rpcs3 --hidden-import studio_disc --hidden-import studio_ids \
  --hidden-import studio_locale --hidden-import studio_audio_decode --hidden-import restore_linux \
  --hidden-import backend.prepare_dump --hidden-import backend.pack_update --hidden-import PyInstaller.archive.readers \
  --collect-data archspec --collect-all etcpak \
  --add-data "$ROOT/engine/assets:assets" --add-data "$ROOT/engine/bin:bin" --add-data "$ROOT/engine/build-inputs.json:." \
  --exclude-module tkinter --exclude-module unittest --exclude-module pydoc --exclude-module test \
  engine/web_api.py
# Bibliothèques C++/gcc copiées depuis la machine de build : on utilise celles du système cible (glibc requise ≈ 2.28).
rm -f engine-dist/ps3web-engine/_internal/libstdc++.so.6 engine-dist/ps3web-engine/_internal/libgcc_s.so.1 engine-dist/ps3web-engine/_internal/libmvec.so.1
mkdir -p engine-dist/ps3web-engine/_internal/archspec/cpu   # archspec résout ../json depuis ce dossier
chmod +x engine-dist/ps3web-engine/_internal/bin/*
echo "OK : engine-dist/ps3web-engine/ps3web-engine"
