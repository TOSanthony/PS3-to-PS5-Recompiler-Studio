#!/bin/sh
# Recompile bin/studio-eboot et bin/studio-atrac9 depuis les sources C++ (nécessite g++ >= 11 et le runtime restauré).
set -eu
cd "$(dirname "$0")/../engine"
PY=${PYTHON:-python3}
mkdir -p build bin
RECOMPILER_NATIVE=${RECOMPILER_NATIVE:-../bin} RECOMPILER_DATA=/tmp/recompiler-build "$PY" -B -I - <<'PYEOF'
import hashlib, sys
sys.path.insert(0, ".")
from studio_native import template
p, off, _ = template()
d = hashlib.sha256(p.read_bytes()).digest()
open("build/studio_template.hpp", "w").write(
    "#include <array>\n#include <cstdint>\nconstexpr std::size_t core_size = %d, slot_offset = %d;\n"
    "constexpr std::array<std::uint8_t, 32> core_sha = { %s };\n" % (p.stat().st_size, off, ",".join("0x%02x" % b for b in d)))
PYEOF
Z=toolchains/launcher/zlib
cd build
for f in adler32 crc32 zutil inflate inffast inftrees; do gcc -O2 -c ../$Z/$f.c -I../$Z; done
g++ -std=c++20 -O2 -static -I. -I../$Z ../toolchains/launcher/studio_eboot.cpp ../toolchains/launcher/self_container.cpp \
    adler32.o crc32.o zutil.o inflate.o inffast.o inftrees.o -o ../bin/studio-eboot
g++ -std=c++17 -O2 -static ../toolchains/atrac9/studio_encoder.cpp ../toolchains/atrac9/at9_encoder.cpp \
    ../toolchains/atrac9/at9_snd0.cpp ../toolchains/atrac9/at9_tables.cpp -o ../bin/studio-atrac9
cd .. && rm -rf build
echo "Outils recompilés dans engine/bin/"
