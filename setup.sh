#!/bin/sh
# Installation de PS3 -> PS5 Recompiler (version web) sur un Synology / Linux x86_64, sans Docker.
# À lancer en SSH, dans ce dossier :  sh setup.sh
set -eu
cd "$(dirname "$0")"
ROOT=$(pwd)
EXE_URL="https://github.com/Michele-M-Media/PS3-TO-PS5-RECOMPILER-STUDIO/releases/download/v1.0/Recompiler-Studio.exe"

echo "== 1/5 Vérifications"
[ "$(uname -m)" = "x86_64" ] || echo "!! Architecture $(uname -m) : les binaires fournis sont x86_64, lance engine/build_tools.sh (g++ requis)."
command -v curl >/dev/null || { echo "curl est requis."; exit 1; }
mkdir -p data/jobs data/state data/cache
# Code de première configuration : à saisir sur la page « Première configuration » pour créer le mot de passe.
if [ ! -f data/auth.json ] && [ ! -f data/setup-code.txt ]; then
  (od -An -N5 -tx1 /dev/urandom | tr -d ' \n'; echo) > data/setup-code.txt 2>/dev/null || true
  chmod 600 data/setup-code.txt 2>/dev/null || true
fi
[ -f data/setup-code.txt ] && echo ">>> Code de première configuration : $(cat data/setup-code.txt)   (aussi dans data/setup-code.txt)"

BIN=engine-dist/ps3web-engine/ps3web-engine
TARBALL=$(ls ps3web-engine-linux-x86_64*.tar.gz 2>/dev/null | head -n1 || true)
if [ ! -x "$BIN" ] && [ -n "$TARBALL" ]; then
  echo "== Binaire autonome : extraction de $TARBALL"
  tar -xzf "$TARBALL"
fi
if [ -x "$BIN" ]; then
  echo "== Mode binaire autonome (aucun Python requis)"
  chmod +x "$BIN" engine-dist/ps3web-engine/_internal/bin/* 2>/dev/null || true
  "$BIN" version
  if [ ! -f engine-dist/ps3web-engine/_internal/assets/native/runtime.elf ]; then
    echo "== Téléchargement de la release officielle (125 Mo) pour en extraire le runtime PS5"
    curl -L --fail -o data/cache/Recompiler-Studio.exe "$EXE_URL"
    "$BIN" restore data/cache/Recompiler-Studio.exe
    rm -f data/cache/Recompiler-Studio.exe
  else
    echo "runtime déjà présent"
  fi
  RECOMPILER_DATA="$ROOT/data/state" "$BIN" fw-status
  echo "Droits : sudo chmod -R a+rX $ROOT ; sudo chown -R http:http $ROOT/data  (+ écriture sur tes dossiers de jeux)"
  echo "Puis édite public/config.php et pointe Web Station sur $ROOT/public. Terminé."
  exit 0
fi

echo "== 2/5 Python (>= 3.13 requis ; ton Python système est utilisé s'il convient, sinon uv)"
# PYTHON=/chemin/vers/python3.14 sh setup.sh   pour forcer un interpréteur
SYSPY=""
for c in "${PYTHON:-}" python3.14 python3.13 python3; do
  [ -n "$c" ] || continue
  if command -v "$c" >/dev/null 2>&1 && "$c" -c 'import sys,venv;sys.exit(0 if sys.version_info>=(3,13) else 1)' 2>/dev/null; then SYSPY=$(command -v "$c"); break; fi
done
mkvenv() {  # $1 = dossier du venv
  if [ -n "$SYSPY" ]; then "$SYSPY" -m venv "$1" && "$1/bin/python" -m pip install -q --upgrade pip >/dev/null 2>&1 || true
  else
    if [ ! -x .uv/uv ]; then
      mkdir -p .uv
      curl -L --fail -o .uv/uv.tar.gz "https://github.com/astral-sh/uv/releases/latest/download/uv-$(uname -m)-unknown-linux-musl.tar.gz"
      tar -xzf .uv/uv.tar.gz -C .uv --strip-components=1 && rm -f .uv/uv.tar.gz
    fi
    UV_PYTHON_INSTALL_DIR="$ROOT/.uv/python" UV_CACHE_DIR="$ROOT/.uv/cache" "$ROOT/.uv/uv" venv --python 3.13 "$1"
    "$ROOT/.uv/uv" pip install --python "$1/bin/python" -q pip
  fi
}
pipin() { "$1/bin/python" -m pip install -q --only-binary=:all: "$2" ; }
[ -n "$SYSPY" ] && echo "Python utilisé : $SYSPY ($("$SYSPY" -V))" || echo "Aucun Python >= 3.13 trouvé : installation via uv."
[ -x .venv/bin/python ] || mkvenv .venv
.venv/bin/python -m pip install -q --only-binary=:all: pyyaml pillow pycryptodome av etcpak || {
  echo "!! Une dépendance n'a pas de wheel pour ce Python/ce CPU. Réessaie avec Python 3.13 : rm -rf .venv && PYTHON=python3.13 sh setup.sh"; exit 1; }

echo "== 3/5 Téléchargement de la release officielle (125 Mo) pour en extraire le runtime PS5"
if [ ! -f engine/assets/native/runtime.elf ] || [ ! -f engine/assets/native/libc.prx ] || [ ! -f engine/assets/native/spu-llvm-emitter.elf ]; then
  [ -f data/cache/Recompiler-Studio.exe ] || curl -L --fail -o data/cache/Recompiler-Studio.exe "$EXE_URL"
  mkvenv .restore-venv
  pipin .restore-venv pyinstaller==6.22.2
  .restore-venv/bin/python -I engine/restore_linux.py data/cache/Recompiler-Studio.exe
  rm -rf .restore-venv data/cache/Recompiler-Studio.exe
else
  echo "runtime déjà présent"
fi

echo "== 4/5 Contrôle"
chmod +x engine/bin/* 2>/dev/null || true
RECOMPILER_DATA="$ROOT/data/state" .venv/bin/python -B engine/web_api.py fw-status

echo "== 5/5 Droits"
echo "L'utilisateur PHP de Web Station (souvent « http ») doit pouvoir :"
echo "  - lire/exécuter ce dossier :        sudo chmod -R a+rX $ROOT"
echo "  - écrire dans data/ :               sudo chown -R http:http $ROOT/data"
echo "  - écrire dans tes dossiers de jeux (permissions DSM du dossier partagé pour l'utilisateur « http »)."
echo "Puis édite public/config.php (dossiers autorisés) et pointe Web Station sur $ROOT/public"
echo "Terminé."
