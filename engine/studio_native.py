"""Specialize the bundled native ELF using the update data section reserved by the core."""
from functools import lru_cache
import hashlib
import json
import os
import mmap
from pathlib import Path
import re
import shutil
import struct
import subprocess
from tempfile import NamedTemporaryFile

from backend.pack_update import ARCHIVE, BINARY_MANIFEST, DATA_ONLY

ASSETS = Path(__file__).with_name("assets") / "native"          # runtime.json (embarqué)
# Fichiers lourds (runtime.elf, libc.prx, spu-llvm-emitter.elf) : dossier externe bin/ à côté du PHP
NATIVE = Path(os.environ["RECOMPILER_NATIVE"]) if os.environ.get("RECOMPILER_NATIVE") else ASSETS
NATIVE_NAME = "eboot.bin"
SELF_MAGIC = b"\x4f\x15\x3d\x1d"
LIBC_SHA256 = "e6ff45d16adf687855cc3b33b0c8a4132b6504360b221e0a34c7e99fb3ba0036"
SPU_EMITTER = "spu-llvm-emitter.elf"
TAG = b"RPCS3UPD_SLOT_V1"
CAPACITY = 2 * 1024 * 1024
SECTION = b".rps3upd\0"
HEADER = struct.Struct("<10s6sQ32sI")
RECORD = struct.Struct("<QQ32sH")
# Previously shipped Studio template. Its update slot can move on a native relink.
PRIOR_TEMPLATES = {
    "7842263d803e4ce7cecf44ac4266e291549054320c8774b18e1d00f9d8db91e2": 122806048,
    "2f953ab34d655d5096e5c30deea3ba5eece254ef3e5b41e805bfd77c889f4024": 122788128,
    "5a47fd30599bf07e6bf8bed464dcd59b6a569154bf15280a384040663f693594": 122787808,
    "ec4d6b133d30c21128621957ba21b844bf9303e35f53dfcff29ed90f19d21eca": 122769888,
    "22d22f74eb2314647abfea187eda49417d95aa3128dbf7926b90b87d3772bdb8": 122768144,
    "8ff734af85555b7c52cd7ad4ab6b9ed4f5347f75b9382d4d08d35e0ee7a42f3c": 122751440,
    "19aedf9c5ef80452f4ff90afc4a0520bc944708af4c87085f853b5217b10c9d6": 122751184,
    "e9f3e2075802e1f14ef4520e4f0de4ba23967124116364f38a96fbdd2687d619": 122733648,
    "e14900de3b0391021140423574289c8a8f31a60e08ba81378304e718a54ad32e": 122733648,
    # Launcher-expanded ELF of the same build, with a distinct non-loadable trailer.
    "035bd97526277200eb0dcf46b91c5df0398995c11a974e09b7a54235b269e18c": 122733648,
    "d79dc6fe028fa33a2f3ed9d33a8360dd09987364b474e8e31ad671f2fd7c3b6e": 122733456,
    "e9c9438e661e2224cfa36725542ead3ce191b7a22eba61ea7fcb48be514a4a99": 122545536,
    "a870b38b06f47c512b83410c608fe1ec543e4a0114a6d6ce5f3056727d8a2c49": 122507280,
    "8d900677e3017cf08a65f330615e0304ba0a30709c6895952fc9bf90f00956f9": 122504080,
    "6a25e75b4f75b74ce5cc3c60c7a18d9c2d2d657a92f9a3ba7412c5bfac7e7ca2": 122219632,
    "a6cac9a9940264c16a533e60ce4a238648f31f7579565606852355d349c8a355": 122219168,
    "602e18d44c01207cf95c5632f0cdbf4d8138b969598b17a589b93f6847790ce5": 122219040,
    "495a1fbbb7c40966601e863e33cc8ad2935c53f6e82e0cce1fac96e0f3ebdbcb": 122162400,
    "e68e9ce238c133b5e56d0dabd56c88de74317520582dc2e665e28b741e207c0b": 122161952,
    "6e3901f9c146b38bae937e88e50cc728d63eee1cdb3f9c83690203afcde34045": 122162528,
    "426b844844b6655e423e6e9e1eb1cb97b878e0160d9da284ba5125c94d12f1fc": 122162464,
}
# Fingerprints of all loadable segments, excluding only the per-title manifest.
PRIOR_PACKAGED_CORES = {
    "0ab6ba9fc557af04367022fa6dc7b5643a3a76bd3da51d71486f655f993029c8",
    "6ed67116bdd101a69f683e808c15b5ed04f848698afe557f85236ef86307892f",
    "c93fad02513446173bff78f0348113d9e79b312dff781d2caf139b8d6cef8150",
    "b3504ffa00828eba92fef6048e09419e129d093700b1dea384bb4918ba0ffeac",
    "e8258b9d9ffce128101062af141f24d375a5d594e53b134f0a5e93833a2947d4",
    "fc3ebaa980dd879d9f3c25fac7c3d305cdd44e0c9f09ee47b56f708e8a4471af",
    "2ae7711b597fdf4661ce06013e03d1863b3b12376c25ed945e2f363edffe6306",
    "570423300b88fe97d461e505ba68a5d2fff21107572b420f4658bd7fe4029007",
    "e1236ee6f84c7d05b82e9544447bdb991b990d1657f61d5067dbf00d345fc517",
    "faed73073d2fa482fc7162335038cac27aa5f6780f55fece7ebb97965b53486a",
    "797976252ed7e47019bd934103d95209ed0929c07a9b007f60b5234e786127a0",
    "6285d1861eadfff73a5e63c59f1a83f44de801c7c6cad9bb5a24429749ec08bd",
    "eebd2e976193444e677a1f328d9e295f60ff7b3902d1375ec57780a8e53d4bf6",
    "d1a61c42e917fc4770cf5de00cb14b8c1084548ec7aa05d64d7a10cb1a584582",
    "7fb26fda9e420f756ce36c53413ad8e465669de9ca44f13dbf339f12ca53faeb",
    "02468ffca49056cc78732ae7d31f01151d73a5e7030ca3616493ea6182835811",
    "f003e9a9f309a0f01ecb7676aecfb135d03f9b72a0571ad70e9b8eaa689cfe26",
}


def stage_libc(destination):
    module = destination / "sce_module/libc.prx"
    module.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(NATIVE / "libc.prx", module)
    with module.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != LIBC_SHA256:
            raise ValueError("SHA-256: sce_module/libc.prx")


def require_launcher_file(path):
    with path.open("rb") as stream:
        if stream.read(4) != SELF_MAGIC:
            raise ValueError("L’eboot.bin deve essere quello del runtime PS5 preparato per il launcher.")


def stage_spu_emitter(destination, runtime=None):
    helper = NATIVE / SPU_EMITTER
    companion = runtime.parent / SPU_EMITTER if runtime else None
    if companion is not None and companion.is_file():
        if companion.is_symlink() or companion.is_junction():
            raise ValueError(f"{SPU_EMITTER}: {companion}")
        helper = companion
    target = destination / SPU_EMITTER
    shutil.copyfile(helper, target)
    if helper == NATIVE / SPU_EMITTER:
        expected = json.loads((ASSETS / "runtime.json").read_bytes())["spu_emitter_sha256"]
        with target.open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() != expected:
                raise ValueError(f"SHA-256: {SPU_EMITTER}")


def slot(binary, mapped_address=None):
    ident = b"\x7fELF\x02\x01\x01\x09"
    if len(binary) < 64 or binary[:8] != ident or struct.unpack_from("<H", binary, 18)[0] != 62:
        raise ValueError("Il runtime incluso non è un ELF nativo PS5 valido.")
    phoff, shoff = struct.unpack_from("<QQ", binary, 32)
    phsize, phcount, shsize, shcount, strings = struct.unpack_from("<5H", binary, 54)
    if phsize != 56 or phoff + phcount * phsize > len(binary):
        raise ValueError("Tabelle ELF del runtime non valide.")
    if mapped_address is not None:
        if struct.unpack_from("<H", binary, 16)[0] != 0xfe10:
            raise ValueError("Il runtime incluso non è un’applicazione ELF PS5.")
        for i in range(phcount):
            kind, flags, start, vaddr, _, filesz, _, _ = struct.unpack_from("<IIQQQQQQ", binary, phoff + i * phsize)
            if kind == 1 and flags == 4 and vaddr <= mapped_address <= vaddr + filesz - CAPACITY:
                offset = start + mapped_address - vaddr
                if offset + CAPACITY <= len(binary) and binary[offset:offset + len(TAG)] == TAG:
                    return offset
        raise ValueError("Sezione manifest fuori dal segmento ELF di sola lettura.")
    if shsize != 64 or not 0 < strings < shcount or shoff + shcount * shsize > len(binary):
        raise ValueError("Tabelle ELF del runtime non valide.")
    section = struct.Struct("<IIQQQQIIQQ")
    _, kind, _, _, names, names_size, *_ = section.unpack_from(binary, shoff + strings * shsize)
    if kind != 3 or names + names_size > len(binary):
        raise ValueError("Tabella dei nomi ELF non valida.")
    matches = []
    for i in range(shcount):
        name, kind, flags, address, offset, size, *_ = section.unpack_from(binary, shoff + i * shsize)
        if name + len(SECTION) <= names_size and binary[names + name:names + name + len(SECTION)] == SECTION:
            matches.append((kind, flags, address, offset, size))
    if len(matches) != 1:
        raise ValueError("Sezione manifest assente o duplicata nel runtime.")
    kind, flags, address, offset, size = matches[0]
    if (kind != 1 or flags != 2 or size != CAPACITY or offset + size > len(binary)
            or binary[offset:offset + len(TAG)] != TAG):
        raise ValueError("Sezione manifest del runtime non valida.")
    for i in range(phcount):
        kind, flags, start, vaddr, _, filesz, _, _ = struct.unpack_from("<IIQQQQQQ", binary, phoff + i * phsize)
        if (kind == 1 and flags == 4 and start <= offset and offset + size <= start + filesz and
                vaddr + offset - start == address):
            return offset, address
    raise ValueError("Sezione manifest fuori dal segmento ELF di sola lettura.")


@lru_cache(maxsize=1)
def template():
    source = NATIVE / "runtime.elf"
    if not source.is_file():
        raise ValueError("Runtime PS5 mancante nell’EXE di Studio.")
    metadata = json.loads((ASSETS / "runtime.json").read_bytes())
    with source.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
        if digest != metadata["sha256"]:
            raise ValueError("L’impronta del runtime PS5 incluso non corrisponde.")
        with mmap.mmap(stream.fileno(), 0, access=mmap.ACCESS_READ) as binary:
            offset = slot(binary, metadata["manifest_address"])
            if any(binary[offset + len(TAG):offset + CAPACITY]):
                raise ValueError("Il template del runtime contiene già un manifest.")
    return source, offset, metadata["manifest_address"]


def header_version(header, title):
    if len(header) < HEADER.size:
        raise ValueError("Manifest binario dell’update assente o troppo grande.")
    serial, version, *_ = HEADER.unpack_from(header)
    if serial != title.encode("ascii") + b"\0" or not re.fullmatch(rb"[0-9]{2}\.[0-9]{2}\0", version):
        raise ValueError("Titolo o versione del manifest binario non corrispondente.")
    return version[:-1].decode("ascii")


def packaged_loads(binary):
    """Map each plaintext PT_LOAD in the launcher's container back to its ELF header."""
    if len(binary) < 32 or binary[:4] != SELF_MAGIC:
        raise ValueError("Formato EBOOT del launcher non valido.")
    header_size = struct.unpack_from("<H", binary, 12)[0]
    declared_size, count = struct.unpack_from("<QH", binary, 16)
    elf = 32 + 32 * count
    if not elf + 64 <= header_size <= declared_size <= len(binary):
        raise ValueError("Tabella dei segmenti EBOOT non valida.")
    if binary[elf:elf + 8] != b"\x7fELF\x02\x01\x01\x09" or binary[elf + 16:elf + 20] != b"\x10\xfe\x3e\x00":
        raise ValueError("EBOOT privo di applicazione PS5.")
    stride, nph = struct.unpack_from("<HH", binary, elf + 54)
    if stride != 56 or elf + 64 + nph * stride > header_size:
        raise ValueError("Program header EBOOT non validi.")
    loads = {}
    for i in range(count):
        flags, stored, length, _ = struct.unpack_from("<4Q", binary, 32 + i * 32)
        if not flags & 0x800:
            continue
        index = (flags >> 20) & 0xffff
        if flags & 0xa or index >= nph or stored < header_size or stored + length > declared_size:
            raise ValueError("Segmento EBOOT non valido.")
        kind, access, offset, address, _, size, _, _ = struct.unpack_from("<II6Q", binary, elf + 64 + stride * index)
        if kind == 1:
            if index in loads or size != length:
                raise ValueError("Segmento ELF duplicato o incompleto.")
            loads[index] = (access, offset, address, stored, size)
    expected = {i for i in range(nph) if struct.unpack_from("<I", binary, elf + 64 + stride * i)[0] == 1
                and struct.unpack_from("<Q", binary, elf + 64 + stride * i + 32)[0]}
    if not expected or loads.keys() != expected:
        raise ValueError("EBOOT privo dei segmenti di caricamento richiesti.")
    return loads.values()


def existing_slot(binary):
    addresses = dict.fromkeys((template()[2], *PRIOR_TEMPLATES.values()))
    if binary[:4] == SELF_MAGIC:
        loads = packaged_loads(binary)
        for address in addresses:
            for access, _, start, stored, length in loads:
                if access == 4 and start <= address <= start + length - CAPACITY:
                    pos = stored + address - start
                    if binary[pos:pos + len(TAG)] == TAG:
                        return pos
        raise ValueError("Sezione manifest assente nell’EBOOT.")
    for address in addresses:
        try:
            return slot(binary, address)
        except ValueError:
            continue
    raise ValueError("Sezione manifest fuori dal segmento ELF di sola lettura.")


def embedded_version(runtime, title):
    with runtime.open("rb") as stream, mmap.mmap(stream.fileno(), 0, access=mmap.ACCESS_READ) as binary:
        try:
            offset = existing_slot(binary) + len(TAG)
        except ValueError:
            return None
        length = struct.unpack_from("<I", binary, offset)[0]
        if not length:
            return None
        if not HEADER.size <= length <= CAPACITY - len(TAG) - 4:
            raise ValueError("Manifest binario dell’update assente o troppo grande.")
        return header_version(binary[offset + 4:offset + 4 + HEADER.size], title)


def read_manifest(bundle, title, archive=None):
    with (bundle / BINARY_MANIFEST).open("rb") as stream:
        payload = stream.read(CAPACITY)
    return validate_manifest(payload, title, archive or bundle / ARCHIVE)


def validate_manifest(payload, title, archive):
    if not HEADER.size <= len(payload) <= CAPACITY - len(TAG) - 4:
        raise ValueError("Manifest binario dell’update assente o troppo grande.")
    version = header_version(payload, title)
    _, _, archive_size, expected, count = HEADER.unpack_from(payload)
    data_only = bool(count & DATA_ONLY)
    count &= ~DATA_ONLY
    if not (1 if data_only else 2) <= count <= (len(payload) - HEADER.size) // (RECORD.size + 2):
        raise ValueError("Tabella dei file dell’update non valida.")
    names = set()
    cursor, next_offset = HEADER.size, 0
    recent = []
    with archive.open("rb") as source:
        archive_hash = hashlib.sha256()
        for _ in range(count):
            if cursor + RECORD.size > len(payload):
                raise ValueError("Tabella dei file dell’update troncata.")
            offset, size, digest, length = RECORD.unpack_from(payload, cursor)
            cursor += RECORD.size
            encoded = payload[cursor:cursor + length]
            cursor += length
            if (not 2 <= length <= 4096 or len(encoded) != length or encoded[-1] != 0
                    or offset != next_offset or size > archive_size - offset):
                raise ValueError("Record del manifest binario non valido.")
            path = encoded[:-1].decode("utf-8")
            folded = path.casefold()
            if (any(not part or part in (".", "..") or part[-1] in ". " for part in path.split("/"))
                    or re.search(r'[\x00-\x1f\x7f\\:<>"|?*]', path) or folded in names):
                raise ValueError("Percorso non valido o duplicato nel manifest binario.")
            names.add(folded)
            recent = (recent + [(path, size)])[-2:]
            next_offset += size
            remaining = size
            file_hash = hashlib.sha256()
            while remaining:
                data = source.read(min(remaining, 1024 * 1024))
                if not data:
                    raise ValueError("UPDATE.BIN troncato.")
                file_hash.update(data)
                archive_hash.update(data)
                remaining -= len(data)
            if file_hash.digest() != digest:
                raise ValueError("Un file di UPDATE.BIN non corrisponde al manifest.")
        tail = ["PARAM.SFO"] if data_only else ["USRDIR/EBOOT.BIN", "PARAM.SFO"]
        if (cursor != len(payload) or next_offset != archive_size or source.read(1)
                or archive_hash.digest() != expected or (data_only and "usrdir/eboot.bin" in names)
                or [name for name, size in recent[-len(tail):] if size] != tail):
            raise ValueError("UPDATE.BIN non corrisponde al manifest binario.")
    return payload, version


def generate(destination, title, bundle=None, archive=None):
    payload, version = read_manifest(bundle, title, archive) if bundle else (b"", None)
    write_runtime(destination, payload)
    return version


def write_runtime(destination, payload):
    source, _, _ = template()
    with NamedTemporaryFile(dir=destination.parent, delete=False) as pending:
        path = Path(pending.name)
    try:
        result = subprocess.run([Path(__file__).with_name("bin") / "studio-eboot", source, path], input=payload,
                                capture_output=True, timeout=180)
        if result.returncode:
            raise ValueError("EBOOT: " + result.stderr.decode("utf-8", "replace").strip())
        with path.open("rb") as f, mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as binary:
            if binary[:4] != SELF_MAGIC:
                raise ValueError("Formato EBOOT del launcher non valido.")
            start = existing_slot(binary) + len(TAG)
            if (struct.unpack_from("<I", binary, start)[0] != len(payload)
                    or binary[start + 4:start + 4 + len(payload)] != payload):
                raise ValueError("Manifest EBOOT non corrispondente.")
        path.replace(destination)
    finally:
        path.unlink(missing_ok=True)


def packaged_core_digest(binary, offset):
    digest = hashlib.sha256()
    with memoryview(binary) as view:
        for access, _, address, stored, length in sorted(packaged_loads(binary), key=lambda seg: seg[2]):
            digest.update(struct.pack("<IQQ", access, address, length))
            end = stored + length
            if stored <= offset and offset + CAPACITY <= end:
                digest.update(view[stored:offset + len(TAG)])
                digest.update(bytes(CAPACITY - len(TAG)))
                digest.update(view[offset + CAPACITY:end])
            else:
                digest.update(view[stored:end])
    return digest.hexdigest()


def upgrade_paired(current, destination, title, archive):
    with current.open("rb") as stream, mmap.mmap(stream.fileno(), 0, access=mmap.ACCESS_READ) as binary:
        try:
            offset = existing_slot(binary)
        except ValueError:
            return False
        start, end = offset + len(TAG), offset + CAPACITY
        packaged = binary[:4] == SELF_MAGIC
        previous_package = packaged and packaged_core_digest(binary, offset) in PRIOR_PACKAGED_CORES
        if not packaged:
            digest = hashlib.sha256()
            with memoryview(binary) as view:
                digest.update(view[:start])
                digest.update(bytes(end - start))
                digest.update(view[end:])
            if digest.hexdigest() not in {*PRIOR_TEMPLATES, json.loads((ASSETS / "runtime.json").read_bytes())["sha256"]}:
                return False
        size = struct.unpack_from("<I", binary, start)[0]
        if not HEADER.size <= size <= end - start - 4:
            raise ValueError("Manifest binario dell’update assente o troppo grande.")
        payload = binary[start + 4:start + 4 + size]
    validate_manifest(payload, title, archive)
    if packaged and not previous_package:
        return False  # Preserve current and custom runtimes paired with this archive.
    write_runtime(destination, payload)
    return True


def verify(bundle, title, runtime):
    payload, version = read_manifest(bundle, title)
    with runtime.open("rb") as stream, mmap.mmap(stream.fileno(), 0, access=mmap.ACCESS_READ) as binary:
        offset = existing_slot(binary) + len(TAG)
        length = struct.unpack_from("<I", binary, offset)[0]
        if length != len(payload) or binary[offset + 4:offset + 4 + length] != payload:
            raise ValueError("L’ELF selezionato non contiene il manifest di questo update.")
    return bundle / ARCHIVE, version


def has_manifest_slot(runtime):
    if not (ASSETS / "runtime.json").is_file():
        return False
    with runtime.open("rb") as stream, mmap.mmap(stream.fileno(), 0, access=mmap.ACCESS_READ) as binary:
        try:
            existing_slot(binary)
        except ValueError:
            return False
        return True
