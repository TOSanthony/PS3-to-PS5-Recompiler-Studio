#!/bin/sh
# Installe / met à jour les composants binaires à côté du PHP.
# Usage : install_components.sh JOBDIR ROOT ASSET_URL SHA256 TAG
#   1) télécharge le binaire autonome depuis la release GitHub du dépôt, vérifie son SHA-256,
#   2) l'installe dans ROOT/engine-dist (remplacement atomique, runtime PS5 conservé),
#   3) si le runtime PS5 manque, le restaure depuis la release officielle de Michele Media (empreintes vérifiées).
# Si JOBDIR/token existe (dépôt privé), il est lu puis supprimé.
set -u
JOB=$1; ROOT=$2; URL=$3; SHA=$4; TAG=$5
LOG="$JOB/log.txt"
EXE_URL="https://github.com/Michele-M-Media/PS3-TO-PS5-RECOMPILER-STUDIO/releases/download/v1.0/Recompiler-Studio.exe"
log() { echo "$(date +%H:%M:%S) $*" >> "$LOG"; }
st()  { printf '{"state":"%s","message":"%s"}' "$1" "$2" > "$JOB/status.json.tmp" && mv "$JOB/status.json.tmp" "$JOB/status.json"; }
fail() { log "ERREUR : $*"; st error "$*"; rm -rf "${W:-/nonexistent-dir}"; exit 1; }

TOKEN=""
if [ -f "$JOB/token" ]; then TOKEN=$(cat "$JOB/token"); rm -f "$JOB/token"; fi
case "$URL" in http://*|https://*) ;; *) fail "URL invalide" ;; esac
echo "$SHA" | grep -Eq '^[0-9a-f]{64}$' || fail "Empreinte SHA-256 absente ou invalide : release non vérifiable"
command -v curl >/dev/null || fail "curl est requis"
command -v sha256sum >/dev/null || fail "sha256sum est requis"
[ -w "$ROOT" ] || fail "Dossier non inscriptible par l'utilisateur PHP : $ROOT"

W="$ROOT/data/cache/install.$$"
mkdir -p "$W/new" || fail "Impossible de créer $W"
st running "Téléchargement du binaire ($TAG)"
log "Téléchargement : $URL"
if [ -n "$TOKEN" ]; then
  curl -L --fail --proto '=https,http' -sS -H "Authorization: Bearer $TOKEN" -H "Accept: application/octet-stream" -o "$W/engine.tar.gz" "$URL" 2>>"$LOG" || fail "Téléchargement impossible"
else
  curl -L --fail --proto '=https,http' -sS -o "$W/engine.tar.gz" "$URL" 2>>"$LOG" || fail "Téléchargement impossible"
fi
st running "Vérification de l'empreinte SHA-256"
GOT=$(sha256sum "$W/engine.tar.gz" | cut -d' ' -f1)
[ "$GOT" = "$SHA" ] || fail "Empreinte SHA-256 différente (attendu $SHA, obtenu $GOT) : fichier rejeté"
log "SHA-256 OK"

tar -tzf "$W/engine.tar.gz" > "$W/list.txt" 2>>"$LOG" || fail "Archive illisible"
if grep -Eq '(^/|(^|/)\.\.(/|$))' "$W/list.txt"; then fail "Archive refusée : chemins dangereux"; fi
grep -q '^engine-dist/ps3web-engine/ps3web-engine$' "$W/list.txt" || fail "Archive inattendue : binaire absent"
st running "Extraction"
tar -xzf "$W/engine.tar.gz" -C "$W/new" 2>>"$LOG" || fail "Extraction impossible"
NEW="$W/new/engine-dist"
chmod +x "$NEW/ps3web-engine/ps3web-engine" "$NEW"/ps3web-engine/_internal/bin/* 2>/dev/null
VER=$("$NEW/ps3web-engine/ps3web-engine" version 2>&1) || fail "Le binaire ne démarre pas sur ce système : $(echo "$VER" | tail -c 200 | tr '"\n\\' '   ')"
log "Binaire OK : $VER"

NATIVE=ps3web-engine/_internal/assets/native
if [ -d "$ROOT/engine-dist/$NATIVE" ]; then
  for f in runtime.elf libc.prx spu-llvm-emitter.elf; do
    [ -f "$ROOT/engine-dist/$NATIVE/$f" ] && cp -p "$ROOT/engine-dist/$NATIVE/$f" "$NEW/$NATIVE/$f" && log "Runtime conservé : $f"
  done
fi

st running "Installation"
rm -rf "$ROOT/engine-dist.old"
[ -d "$ROOT/engine-dist" ] && { mv "$ROOT/engine-dist" "$ROOT/engine-dist.old" || fail "Impossible de remplacer engine-dist"; }
mv "$NEW" "$ROOT/engine-dist" || { [ -d "$ROOT/engine-dist.old" ] && mv "$ROOT/engine-dist.old" "$ROOT/engine-dist"; fail "Installation impossible"; }
rm -rf "$ROOT/engine-dist.old"
BIN="$ROOT/engine-dist/ps3web-engine/ps3web-engine"

if [ ! -f "$ROOT/engine-dist/$NATIVE/runtime.elf" ] || [ ! -f "$ROOT/engine-dist/$NATIVE/libc.prx" ] || [ ! -f "$ROOT/engine-dist/$NATIVE/spu-llvm-emitter.elf" ]; then
  st running "Téléchargement du runtime PS5 (release officielle, 125 Mo)"
  log "Runtime : $EXE_URL"
  curl -L --fail -sS -o "$W/Recompiler-Studio.exe" "$EXE_URL" 2>>"$LOG" || fail "Téléchargement du runtime impossible"
  st running "Extraction du runtime (empreintes vérifiées)"
  RECOMPILER_DATA="$ROOT/data/state" "$BIN" restore "$W/Recompiler-Studio.exe" >> "$LOG" 2>&1 || fail "Extraction du runtime impossible (voir le journal)"
fi

printf '{"tag":"%s","time":"%s"}' "$TAG" "$(date -u +%Y-%m-%dT%H:%M:%SZ)" > "$ROOT/data/installed.json"
rm -rf "$W"
log "Installation terminée"
st done "Composants installés ($TAG)"
