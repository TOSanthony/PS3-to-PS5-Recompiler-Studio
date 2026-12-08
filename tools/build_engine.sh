#!/bin/sh
# (Mainteneur uniquement) Construit le binaire unique bin-release/ps3web-engine-linux-x86_64 avec PyInstaller --onefile.
# Prérequis : uv. Python « standalone » (glibc 2.17) + wheels manylinux_2_28 => glibc >= 2.28 requise sur la cible.
set -eu
cd "$(dirname "$0")/.."
ROOT=$(pwd)
export UV_PYTHON_INSTALL_DIR="$ROOT/.build/py" UV_CACHE_DIR="$ROOT/.build/cache" PYINSTALLER_CONFIG_DIR="$ROOT/.build/pyi"
UV=${UV:-uv}
$UV venv --clear --python 3.13 --managed-python .build/venv
$UV pip install --python .build/venv/bin/python -q pyyaml pillow pycryptodome av etcpak pyinstaller==6.22.2
rm -rf .build/work bin-release
.build/venv/bin/pyi-makespec --onefile --name ps3web-engine-linux-x86_64 --specpath .build/work \
  --paths engine \
  --hidden-import studio_core --hidden-import studio_media --hidden-import studio_pkg --hidden-import studio_firmware \
  --hidden-import studio_native --hidden-import studio_rpcs3 --hidden-import studio_disc --hidden-import studio_ids \
  --hidden-import studio_locale --hidden-import studio_audio_decode \
  --hidden-import backend.prepare_dump --hidden-import backend.pack_update \
  --collect-data archspec --collect-all etcpak \
  --add-data "$ROOT/engine/assets/compatibility.json:assets" --add-data "$ROOT/engine/assets/translations.json:assets" \
  --add-data "$ROOT/engine/assets/icon0.png:assets" --add-data "$ROOT/engine/assets/native/runtime.json:assets/native" \
  --add-data "$ROOT/engine/assets/archspec-keep.txt:archspec/cpu" \
  --add-binary "$ROOT/engine/bin/studio-eboot:bin" --add-binary "$ROOT/engine/bin/studio-atrac9:bin" \
  --exclude-module tkinter --exclude-module unittest --exclude-module pydoc --exclude-module test \
  engine/web_api.py
# N'embarque pas la libstdc++/libgcc/libmvec de la machine de build (glibc récente) : on utilise celles du NAS,
# sinon numpy/etcpak plantent avec « GLIBC_2.38 not found ».
SPEC=.build/work/ps3web-engine-linux-x86_64.spec
.build/venv/bin/python - "$SPEC" <<'PY'
import sys, pathlib
p = pathlib.Path(sys.argv[1]); t = p.read_text()
t = t.replace("pyz = PYZ(", "a.binaries = [b for b in a.binaries if not b[0].startswith(('libstdc++', 'libgcc_s', 'libmvec'))]\npyz = PYZ(", 1)
p.write_text(t)
PY
.build/venv/bin/pyinstaller --noconfirm --distpath bin-release --workpath .build/work "$SPEC"
echo "OK : bin-release/ps3web-engine-linux-x86_64"
