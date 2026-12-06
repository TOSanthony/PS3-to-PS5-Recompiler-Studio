"""Extrait de la release Windows officielle (v1.0) les 3 fichiers PS5 dont le moteur a besoin.

Usage : python restore_linux.py Recompiler-Studio.exe
Les empreintes SHA-256 sont vérifiées (build-inputs.json). Seuls runtime.elf, libc.prx et
spu-llvm-emitter.elf sont extraits : les .exe Windows ne servent pas ici (remplacés par bin/).
"""
from hashlib import file_digest, sha256
import json
from pathlib import Path
import sys

from PyInstaller.archive.readers import CArchiveReader

WANTED = ("assets/native/libc.prx", "assets/native/runtime.elf", "assets/native/spu-llvm-emitter.elf")


def restore(executable):
    root = Path(__file__).resolve().parent
    manifest = json.loads((root / "build-inputs.json").read_bytes())
    with executable.open("rb") as stream:
        if file_digest(stream, "sha256").hexdigest() != manifest["exe_sha256"]:
            raise SystemExit("L'EXE ne correspond pas à la release v1.0 attendue (SHA-256 différent).")
    archive = CArchiveReader(str(executable))
    names = {key.replace("\\", "/"): key for key in archive.toc}
    for name in WANTED:
        digest = manifest["files"][name]
        target = (root / name).resolve()
        if not target.is_relative_to(root / "assets"):
            raise ValueError(name)
        if target.exists() and file_digest(target.open("rb"), "sha256").hexdigest() == digest:
            print("déjà présent :", name)
            continue
        data = archive.extract(names[name])
        if sha256(data).hexdigest() != digest:
            raise SystemExit(f"Empreinte incorrecte pour {name}")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        print("extrait :", name)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    restore(Path(sys.argv[1]))
