"""Verify local PS3 disc metadata and optional disc keys."""
import gzip
import hmac
import re
import zlib

from Crypto.Cipher import AES


# On-disc Data1 transformation used by PS3 Disc Dumper (Ps3DiscDumper/Decrypter.cs).
_DATA1_KEY = bytes.fromhex("380bcf0b53455b3c7817ab4fa3ba90ed")
_DATA1_IV = bytes.fromhex("69474772af6fdab342743aefaa186287")
_MAX_IRD = 128 << 20
_INVALID_IRD = "IRD danneggiato o non valido."


def _read_ird(path):
    with path.open("rb") as source:
        magic = source.read(2)
        source.seek(0)
        if magic == b"\x1f\x8b":
            try:
                with gzip.GzipFile(fileobj=source) as expanded:
                    data = expanded.read(_MAX_IRD + 1)
            except (gzip.BadGzipFile, EOFError, zlib.error) as error:
                raise ValueError(_INVALID_IRD) from error
        else:
            data = source.read(_MAX_IRD + 1)
    if len(data) > _MAX_IRD or len(data) < 33 or not data.startswith(b"3IRD"):
        raise ValueError(_INVALID_IRD)
    body = memoryview(data)[:-4]
    if zlib.crc32(body) != int.from_bytes(data[-4:], "little"):
        raise ValueError(_INVALID_IRD)
    version = data[4]
    if version not in (6, 7, 8, 9) or not re.fullmatch(rb"[A-Z]{4}[0-9]{5}", data[5:14]):
        raise ValueError("Intestazione IRD non valida o non supportata.")
    cursor = 14

    def take(count):
        nonlocal cursor
        end = cursor + count
        if end > len(body):
            raise ValueError(_INVALID_IRD)
        result = body[cursor:end]
        cursor = end
        return result

    def integer(size):
        return int.from_bytes(take(size), "little")

    # LibIRD stores the UTF-8 byte count as a .NET 7-bit encoded integer.
    length = 0
    for shift in range(0, 35, 7):
        part = integer(1)
        if shift == 28 and part > 7:
            raise ValueError(_INVALID_IRD)
        length |= (part & 127) << shift
        if part < 128:
            break
    try:
        title = bytes(take(length)).decode("utf-8")
    except UnicodeDecodeError as error:
        raise ValueError(_INVALID_IRD) from error
    take(14)  # firmware, game and app versions
    if version == 7:
        take(4)  # UID moved to the footer in v8
    take(integer(4))  # compressed ISO header
    take(integer(4))  # compressed ISO footer
    take(integer(1) * 16)  # region checksums
    take(integer(4) * 24)  # sector and checksum per indexed file
    take(4)  # extra configuration and attachment count
    if version == 9:
        take(115)  # v9 moved PIC before Data1
    data1 = bytes(take(16))
    take(16)  # Data2
    if version < 9:
        take(115)
    if version >= 8:
        take(4)
    if cursor != len(body):
        raise ValueError(_INVALID_IRD)
    return data[5:14].decode("ascii"), title, version, data1


def _read_key(path):
    with path.open("rb") as source:
        data = source.read(129)
    if len(data) == 16:
        return data
    text = data.removeprefix(b"\xef\xbb\xbf").strip()
    if len(data) <= 128 and re.fullmatch(rb"[0-9a-fA-F]{32}", text):
        return bytes.fromhex(text.decode("ascii"))
    raise ValueError("Chiave disco con formato non riconosciuto.")


def verify_disc_files(title_id, ird, key):
    result = {}
    if ird:
        serial, title, version, data1 = _read_ird(ird)
        if title_id and title_id != serial:
            raise ValueError(f"IRD per {serial}, dump per {title_id}.")
        result.update(ird_id=serial, ird_title=title, ird_version=version)
    if key:
        supplied = _read_key(key)
        result["key_format_valid"] = True
        if ird:
            expected = AES.new(_DATA1_KEY, AES.MODE_CBC, _DATA1_IV).encrypt(data1)
            if not hmac.compare_digest(supplied, expected):
                raise ValueError("La chiave non corrisponde all’IRD.")
            result["key_matches_ird"] = True
    return result
