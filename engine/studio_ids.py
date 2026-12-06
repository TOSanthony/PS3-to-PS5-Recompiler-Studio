"""Stable, local PS5 homebrew title IDs for PS3 disc serials."""
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import re
from tempfile import NamedTemporaryFile


DATA_DIR = Path(os.environ.get("RECOMPILER_DATA") or (Path.home() / ".local/share/recompiler-studio"))
PS3_ID = re.compile(r"[A-Z]{4}[0-9]{5}")
PS5_ID = re.compile(r"PPSA[0-9]{5}")
# Keep the 99xxx range available for the project's previously assigned IDs.
FIRST, COUNT = 90000, 9000


@contextmanager
def locked_registry():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with (DATA_DIR / "title-ids.lock").open("a+b") as lock:
        lock.seek(0)
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(lock.fileno(), msvcrt.LK_LOCK, 1)
        else:
            import fcntl
            fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
        try:
            yield DATA_DIR / "title-ids.json"
        finally:
            if os.name == "nt":
                lock.seek(0)
                msvcrt.locking(lock.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(lock.fileno(), fcntl.LOCK_UN)


def allocate(serial, owners):
    start = int.from_bytes(hashlib.sha256(serial.encode("ascii")).digest()[:8], "big") % COUNT
    for step in range(COUNT):
        candidate = f"PPSA{FIRST + (start + step) % COUNT:05d}"
        if candidate not in owners:
            return candidate
    raise ValueError("Gli ID PS5 automatici disponibili sono esauriti.")


def assign(serial, preferred=""):
    if not PS3_ID.fullmatch(serial):
        raise ValueError("L’assegnazione PPSA richiede un ID gioco PS3 valido.")
    preferred = preferred.strip().upper()
    if preferred and (not PS5_ID.fullmatch(preferred) or preferred == "PPSA00000"):
        raise ValueError("Inserisci un PPSA valido o lascia il campo vuoto.")
    with locked_registry() as registry:
        if registry.is_file():
            with registry.open("rb") as stream:
                raw = stream.read(4 * 1024**2 + 1)
            try:
                owners = json.loads(raw) if len(raw) <= 4 * 1024**2 else None
            except (UnicodeDecodeError, json.JSONDecodeError):
                owners = None
            if not isinstance(owners, dict) or any(
                not PS5_ID.fullmatch(key) or not isinstance(value, str) or not PS3_ID.fullmatch(value)
                for key, value in owners.items()
            ):
                raise ValueError("Il registro degli ID PS5 di Studio è illeggibile.")
        else:
            owners = {}
        previous = next((key for key in reversed(owners) if owners[key] == serial), None)
        result = preferred or previous or allocate(serial, owners)
        if result in owners and owners[result] != serial:
            raise ValueError("Questo PPSA appartiene già a un altro gioco PS3 nel registro di Studio.")
        if result != previous:
            owners.pop(result, None)
            owners[result] = serial
            with NamedTemporaryFile(dir=DATA_DIR, delete=False) as stream:
                pending = Path(stream.name)
            try:
                pending.write_text(json.dumps(owners, indent=2) + "\n", encoding="ascii")
                pending.replace(registry)
            finally:
                pending.unlink(missing_ok=True)
        return result
