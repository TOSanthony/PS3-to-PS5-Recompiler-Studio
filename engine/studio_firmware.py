"""Install PS3 dev_flash from a retail firmware PUP using the RPCS3 container format."""
import hashlib
import hmac
from http.client import HTTPException
import io
import json
import mmap
import ntpath
import os
from pathlib import Path
import re
import shutil
import struct
import tarfile
from tempfile import TemporaryDirectory
from urllib.request import HTTPRedirectHandler, Request, build_opener
import zlib

from Crypto.Cipher import AES

from studio_core import atomic_write


DATA_DIR = Path(os.environ.get("RECOMPILER_DATA") or (Path.home() / ".local/share/recompiler-studio"))
OFFICIAL_PUP = ("http://dus01.ps3.update.playstation.net/update/ps3/image/us/"
                "2026_0318_a2b60b6ac1d2e49e230144345616927c/PS3UPDAT.PUP")
# PlayStation publishes this exact revision on an HTTP endpoint. Verify the pinned
# SHA-256 before interpreting any byte, independently of the connection transport.
OFFICIAL_SHA256 = "158471fd834f8ea8036136b6aab43cd86c7ba73d79ca30e0af3c0fe0001cf365"
OFFICIAL_SIZE = 206_197_916
PUP_HMAC = bytes.fromhex("f491ad94c6811096915fd5d24481aedcededbe6be513724dd8f7b691e88a38f4"
                         "b5162bfbecbe3a62185dd7c94da2225ada3fbfce555b9ea9649829eb30ce8366")
PKG_KEY = bytes.fromhex("a97818bd193a67a16fe83a855e1be9fb5640938d4dbcb2cb52c5a2f8b02b1031")
PKG_IV = bytes.fromhex("4acef01224fbeedf8245f8ff10211e6e")
PUP_HEADER = struct.Struct(">8s5Q")
SCE_HEADER = struct.Struct(">4sIHHIQQ")
SECTION = struct.Struct(">QQ8I")
CHUNK = 1024**2
DOWNLOAD_SLICE = 16 * CHUNK
MAX_PUP = 512 * CHUNK
MAX_PACKAGE = 128 * CHUNK
MAX_OUTPUT = 1024 * CHUNK
DIGEST = re.compile(r"[0-9a-f]{64}")
VERSION = re.compile(r"[0-9]\.[0-9]{2}")


def firmware_ready(folder):
    return (not folder.is_symlink() and not folder.is_junction()
            and (folder / "sys/external/libsysmodule.sprx").is_file())


def pup_entries(source):
    if len(source) < PUP_HEADER.size:
        raise ValueError("Il firmware PS3 PUP è incompleto o non valido.")
    magic, revision, _, count, header, size = PUP_HEADER.unpack_from(source)
    if (magic != b"SCEUF\0\0\0" or revision != 1 or not 1 <= count <= 128
            or not PUP_HEADER.size + count * 64 <= header <= len(source)
            or size != len(source) - header):
        raise ValueError("Il firmware PS3 PUP è incompleto o non valido.")
    entries = {}
    spans = []
    for i in range(count):
        entry, offset, length = struct.unpack_from(">3Q", source, PUP_HEADER.size + i * 32)
        if entry in entries or not header <= offset <= len(source) or length > len(source) - offset:
            raise ValueError("Il firmware PS3 PUP è incompleto o non valido.")
        expected = PUP_HEADER.size + (count + i) * 32 + 8
        calculated = hmac.digest(PUP_HMAC, source[offset:offset + length], "sha1")
        if not hmac.compare_digest(source[expected:expected + 20], calculated):
            raise ValueError("Il controllo d’integrità del firmware PS3 è fallito.")
        entries[entry] = (offset, length)
        if length:
            spans.append((offset, offset + length))
    spans.sort()
    if any(left[1] > right[0] for left, right in zip(spans, spans[1:])) or not {0x100, 0x300} <= entries.keys():
        raise ValueError("Il firmware PS3 PUP è incompleto o non valido.")
    return entries


def ctr(data, key, counter):
    return AES.new(key, AES.MODE_CTR, nonce=b"", initial_value=int.from_bytes(counter, "big")).decrypt(data)


def flash_tar(package):
    invalid = "Un archivio dev_flash del firmware PS3 non è valido."
    if len(package) < SCE_HEADER.size:
        raise ValueError(invalid)
    magic, version, flags, kind, meta, header, _ = SCE_HEADER.unpack_from(package)
    start = SCE_HEADER.size + meta
    if (magic != b"SCE\0" or version != 2 or flags & 0x8000 or kind != 3
            or not start + 96 <= header <= min(len(package), CHUNK)):
        raise ValueError(invalid)
    info = AES.new(PKG_KEY, AES.MODE_CBC, PKG_IV).decrypt(package[start:start + 64])
    if any(info[16:32]) or any(info[48:64]):
        raise ValueError(invalid)
    metadata = ctr(package[start + 64:header], info[:16], info[32:48])
    _, _, sections, keys, *_ = struct.unpack_from(">Q6I", metadata)
    table_end = 32 + sections * SECTION.size
    if not 3 <= sections <= 64 or table_end + keys * 16 > len(metadata):
        raise ValueError(invalid)
    offset, length, _, _, _, _, encrypted, key, iv, compressed = SECTION.unpack_from(
        metadata, 32 + 2 * SECTION.size)
    if not header <= offset <= len(package) or length > len(package) - offset:
        raise ValueError(invalid)
    data = package[offset:offset + length]
    if encrypted == 3:
        if not (key < keys and iv < keys):
            raise ValueError(invalid)
        table = metadata[table_end:]
        data = ctr(data, table[key * 16:(key + 1) * 16], table[iv * 16:(iv + 1) * 16])
    elif encrypted not in (0, 1, 2):
        raise ValueError(invalid)
    if compressed == 2:
        unpacker = zlib.decompressobj()
        data = unpacker.decompress(data, MAX_PACKAGE + 1)
        if not unpacker.eof or len(data) > MAX_PACKAGE or unpacker.unused_data:
            raise ValueError(invalid)
    elif compressed not in (0, 1):
        raise ValueError(invalid)
    return data


def extract_flash(source, output):
    entries = pup_entries(source)
    offset, length = entries[0x100]
    version = bytes(source[offset:offset + min(length, 32)]).decode("ascii").strip()
    if length > 32 or not VERSION.fullmatch(version):
        raise ValueError("La versione del firmware PS3 non è riconosciuta.")
    offset, length = entries[0x300]
    seen = set()
    extracted = 0
    with tarfile.open(fileobj=io.BytesIO(source[offset:offset + length]), mode="r:") as outer:
        packages = [item for item in outer if item.name.removeprefix("./").startswith("dev_flash_")]
        if not 1 <= len(packages) <= 256:
            raise ValueError("Il firmware PS3 non contiene gli archivi dev_flash attesi.")
        for item in sorted(packages, key=lambda member: member.name):
            name = item.name.removeprefix("./")
            if "/" in name or "\\" in name or item.type != tarfile.REGTYPE or not 0 < item.size <= MAX_PACKAGE:
                raise ValueError("Un archivio dev_flash del firmware PS3 non è valido.")
            with outer.extractfile(item) as payload:
                raw = flash_tar(payload.read())
            with tarfile.open(fileobj=io.BytesIO(raw), mode="r:") as inner:
                for member in inner:
                    parts = member.name.removeprefix("./").split("/")
                    if (parts[0] != "dev_flash" or len(parts) > 40 or
                            any(part in ("", ".", "..") or "\\" in part or ntpath.isreserved(part) for part in parts)):
                        raise ValueError("Il firmware PS3 contiene un percorso non valido per Windows.")
                    target = output.joinpath(*parts[1:])
                    if member.isdir():
                        target.mkdir(parents=True, exist_ok=True)
                        continue
                    folded = tuple(part.casefold() for part in parts[1:])
                    if (len(parts) < 2 or member.type not in (tarfile.REGTYPE, tarfile.AREGTYPE)
                            or member.sparse or folded in seen or len(seen) >= 100_000
                            or not 0 <= member.size <= MAX_OUTPUT - extracted):
                        raise ValueError("Un archivio dev_flash del firmware PS3 non è valido.")
                    seen.add(folded)
                    extracted += member.size
                    target.parent.mkdir(parents=True, exist_ok=True)
                    with inner.extractfile(member) as contents, target.open("xb") as file:
                        shutil.copyfileobj(contents, file, CHUNK)
    if not firmware_ready(output):
        raise ValueError("Il dev_flash estratto è incompleto.")
    return version


def cached(digest):
    parent = DATA_DIR / "firmware" / digest
    if parent.is_symlink() or parent.is_junction() or not firmware_ready(parent / "dev_flash"):
        return None
    with (parent / "version.txt").open("rb") as stream:
        version = stream.read(8).decode("ascii").strip()
    if not VERSION.fullmatch(version):
        raise ValueError("La cache firmware di Studio è incompleta.")
    return parent / "dev_flash", version


def last_firmware():
    choice = DATA_DIR / "firmware" / "selected.txt"
    if choice.is_file():
        with choice.open("rb") as stream:
            digest = stream.read(70).decode("ascii").strip()
        if DIGEST.fullmatch(digest):
            return cached(digest)
    return None


def install_pup(path, log, *, expected=None):
    root = DATA_DIR / "firmware"
    root.mkdir(parents=True, exist_ok=True)
    with path.open("rb") as stream:
        if not PUP_HEADER.size <= os.fstat(stream.fileno()).st_size <= MAX_PUP:
            raise ValueError("Il firmware PS3 PUP è incompleto o non valido.")
        with mmap.mmap(stream.fileno(), 0, access=mmap.ACCESS_READ) as binary:
            digest = hashlib.sha256(binary).hexdigest()
            if expected and digest != expected:
                raise ValueError("L’impronta del firmware scaricato non corrisponde.")
            result = cached(digest)
            if result is None:
                with TemporaryDirectory(prefix=".install-", dir=root) as work:
                    pending = Path(work) / "firmware"
                    pending.mkdir()
                    log("Estraggo dev_flash dal firmware PS3…")
                    try:
                        with memoryview(binary) as source:
                            version = extract_flash(source, pending / "dev_flash")
                    except (tarfile.TarError, zlib.error, UnicodeError) as error:
                        raise ValueError("Il firmware PS3 PUP è incompleto o non valido.") from error
                    (pending / "version.txt").write_text(version + "\n", encoding="ascii")
                    try:
                        pending.rename(root / digest)
                    except OSError:
                        if not cached(digest):
                            raise
                    result = cached(digest)
    atomic_write(root / "selected.txt", (digest + "\n").encode("ascii"))
    return result


class DirectFirmware(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ValueError("Il download firmware ha restituito un reindirizzamento inatteso.")


def download_part(opener, first, last):
    request = Request(OFFICIAL_PUP, headers={
        "Range": f"bytes={first}-{last}",
        "Accept-Encoding": "identity",
        "User-Agent": "Recompiler Studio/1.0",
    })
    for attempt in range(3):
        try:
            with opener.open(request, timeout=30) as source:
                if (source.status != 206 or source.headers.get("Content-Range") !=
                        f"bytes {first}-{last}/{OFFICIAL_SIZE}"):
                    raise ValueError("La dimensione del firmware scaricato non corrisponde.")
                data = source.read(last - first + 2)
                if len(data) == last - first + 1:
                    return data
                raise OSError("incomplete firmware response")
        except (OSError, HTTPException) as error:
            if attempt == 2:
                raise ValueError("Impossibile scaricare il firmware PS3. Seleziona un file PUP locale.") from error


def download_official(log):
    root = DATA_DIR / "firmware"
    root.mkdir(parents=True, exist_ok=True)
    if result := cached(OFFICIAL_SHA256):
        atomic_write(root / "selected.txt", (OFFICIAL_SHA256 + "\n").encode("ascii"))
        return result
    log("Scarico il firmware PS3 4.93…")
    with TemporaryDirectory(prefix=".download-", dir=root) as work:
        path = Path(work) / "PS3UPDAT.PUP"
        opener = build_opener(DirectFirmware)
        with path.open("xb") as output:
            for first in range(0, OFFICIAL_SIZE, DOWNLOAD_SLICE):
                last = min(first + DOWNLOAD_SLICE, OFFICIAL_SIZE) - 1
                output.write(download_part(opener, first, last))
        return install_pup(path, log, expected=OFFICIAL_SHA256)


def for_title(disc, folder, pup, log):
    present = disc / "dev_flash"
    if (present / "sys/external").is_dir():
        return present
    if pup:
        return install_pup(pup, log)[0]
    if folder:
        if not (folder / "sys/external").is_dir():
            raise ValueError("Seleziona una cartella dev_flash con sys/external.")
        return folder
    return (last_firmware() or download_official(log))[0]
