"""Import PS3 update and add-on packages into a title's private game data."""

from contextlib import ExitStack
from bisect import bisect_right
from dataclasses import dataclass
import hashlib
from decimal import Decimal
import json
import ntpath
import os
from pathlib import Path
import re
import struct
from tempfile import TemporaryDirectory

from Crypto.Cipher import AES
from Crypto.Util.strxor import strxor

import studio_core as core
from backend.prepare_dump import sfo_data
from studio_media import publish_files


# PS3 package container parameters documented in RPCS3's Crypto/unpkg.
RETAIL_KEY = bytes.fromhex("2e7b71d7c9c9a14ea3221f188828b8f8")
HEADER = struct.Struct(">4sHHIIIIQQQ")
ENTRY = struct.Struct(">IIQQII")
DIRECTORIES = {4, 0x12}
FILES = {1, 2, 3, 5, 6, 9, 0xE, 0x10, 0x11, 0x13, 0x14, 0x15, 0x16, 0x18, 0x19}
OVERWRITE = 0x80000000
# Observed on type-1 entries in PS3 title updates. RPCS3 dispatches on the low byte.
TYPE1_ATTRIBUTE = 0x100
BLOCK_BYTES = 2 * 1024**2
APP_VERSION = re.compile(r"[0-9]{2}\.[0-9]{2}")
CONTENT_ID = re.compile(r"[A-Z]{2}[0-9]{4}-([A-Z]{4}[0-9]{5})_[0-9]{2}-[A-Z0-9_-]{1,16}", re.I)
VERSION_NUMBER = re.compile(r"[0-9]{1,2}\.[0-9]{1,2}")
UPDATE_INDEX = ".studio-update-files.json"
DLC_INDEX = "dlc-index.bin"
DLC_RECORD = struct.Struct("<Q32sH")


@dataclass(frozen=True)
class Entry:
    parts: tuple[str, ...]
    offset: int
    size: int
    flags: int

    @property
    def directory(self):
        return (self.flags & 0xFF) in DIRECTORIES


@dataclass(frozen=True)
class PackageInfo:
    path: Path
    content_id: str
    title: str
    update: bool
    version: str
    size: int
    modified_ns: int
    segments: tuple = ()


def open_package(stack, path, serial):
    source = stack.enter_context(path.open("rb"))
    return Package(source, serial, stack)


def describe_packages(paths, serial):
    paths = tuple(dict.fromkeys(paths))
    results, errors = [], []
    consumed = set()
    for path in sorted(paths, key=lambda p: not p.name.lower().endswith("_00.pkg")):
        if path in consumed:
            continue
        try:
            with ExitStack() as stack:
                package = open_package(stack, path, serial)
                results.append(package.info)
                consumed.update(part[0] for part in package.info.segments)
        except (OSError, ValueError) as error:
            errors.append(f"{path.name} · {error}")
    order = {path: i for i, path in enumerate(paths)}
    results.sort(key=lambda info: order[info.path])
    return results, errors


def package_licenses(packages, explicit, serial):
    associated = {info.content_id.casefold(): [] for info in packages}
    candidates = dict.fromkeys(explicit)
    for info in packages:
        if CONTENT_ID.fullmatch(info.content_id):
            neighbor = info.path.with_name(info.content_id + ".rap")
            if neighbor.is_file():
                candidates.setdefault(neighbor)
    separate, errors = [], []
    for path in candidates:
        match = CONTENT_ID.fullmatch(path.stem)
        if match and match[1].upper() != serial:
            errors.append(f"{path.name} · {match[1].upper()} ≠ {serial}")
            continue
        if not path.is_file() or path.is_symlink() or path.is_junction() or (
                path.suffix.lower() not in (".rap", ".edat") or
                path.suffix.lower() == ".rap" and path.stat().st_size != 16):
            errors.append(f"{path.name} · Formato licenza locale non valido.")
            continue
        associated.get(path.stem.casefold(), separate).append(path)
    return associated, separate, errors


def private_game(disc, serial):
    return disc / "recompiler-data/dev_hdd0/game" / serial


def update_index(disc):
    index = disc / "recompiler-data" / UPDATE_INDEX
    if index.is_symlink() or index.is_junction():
        raise ValueError("L’indice dei file dell’update punta a un collegamento.")
    if not index.is_file():
        return None
    with index.open("rb") as stream:
        raw = stream.read(8 * 1024**2 + 1)
    if len(raw) > 8 * 1024**2:
        raise ValueError("L’indice dei file dell’update è troppo grande.")
    names = json.loads(raw)
    if not isinstance(names, list) or not all(isinstance(name, str) for name in names):
        raise ValueError("L’indice dei file dell’update non è valido.")
    return ["/".join(safe_parts(name.encode("utf-8"))) for name in names]


def safe_parts(raw):
    parts = tuple(raw.rstrip(b"\0").decode("utf-8").split("/"))
    if not parts or any(part in ("", ".", "..") or "\\" in part or ntpath.isreserved(part) for part in parts):
        raise ValueError("Il PKG contiene un percorso non valido per Windows.")
    return parts


class Package:
    def __init__(self, source, serial, stack):
        self.streams = [source]
        self.starts = [0]
        self.total = os.fstat(source.fileno()).st_size
        header = self.read_at(0, 0xC0)
        magic, kind, platform, meta, count, meta_size, files, size, offset, length = HEADER.unpack_from(header)
        if magic != b"\x7fPKG" or kind not in (0x0000, 0x8000) or platform != 1:
            raise ValueError("Seleziona un pacchetto PS3 nel formato PKG.")
        name = Path(source.name)
        segments = []
        if size > self.total and name.name.lower().endswith("_00.pkg"):
            while self.total < size:
                part = name.with_name(f"{name.stem[:-2]}{len(self.streams):02d}.pkg")
                if not part.is_file() or part.is_symlink() or len(self.streams) >= 256:
                    raise ValueError(f"Parte PKG mancante o non valida: {part.name}")
                stream = stack.enter_context(part.open("rb"))
                stat = os.fstat(stream.fileno())
                if not stat.st_size:
                    raise ValueError(f"Parte PKG vuota: {part.name}")
                self.starts.append(self.total)
                self.streams.append(stream)
                self.total += stat.st_size
                segments.append((part, stat.st_size, stat.st_mtime_ns))
        if (size != self.total or not 0xC0 <= meta <= offset <= size or
                not length <= size - offset or not 0 < files <= 200_000 or files * ENTRY.size > length or
                count > 128 or meta_size > min(1024**2, offset - meta)):
            raise ValueError("Il PKG è incompleto oppure le dimensioni dichiarate sono errate.")
        pkg_serial = header[55:64].decode("ascii")
        if not re.fullmatch(r"[A-Z]{4}[0-9]{5}", pkg_serial):
            raise ValueError("Il PKG non contiene un ID PS3 valido.")
        if pkg_serial != serial:
            raise ValueError(f"Il PKG è per {pkg_serial}. Il dump selezionato è {serial}.")
        self.kind, self.offset, self.length = kind, offset, length
        self.counter = int.from_bytes(header[112:128], "big")
        self.debug_seed = header[96:104] * 2 + header[104:112] * 2 + bytes(24)
        metadata = self.metadata(meta, count, meta_size)
        self.install_dir = metadata.get(10, serial)
        if metadata.get(2) not in (4, 5):
            raise ValueError("Il PKG non è un pacchetto dati PS3 di gioco.")
        self.entries = self.read_entries(files)
        sfo_entry = self.entries.get(("param.sfo",))
        boot_entry = self.entries.get(("usrdir", "eboot.bin"))
        fields = {}
        if sfo_entry and not sfo_entry.directory and 0 < sfo_entry.size <= 128 * 1024:
            fields = sfo_data(self.read_data(sfo_entry.offset, sfo_entry.size))
            if fields.get("TITLE_ID") not in (None, serial, self.install_dir):
                raise ValueError("Il PARAM.SFO del PKG appartiene a un altro titolo.")
        self.update = bool(metadata.get(3, 0) & 0x10) or (boot_entry is not None and fields.get("CATEGORY") == "GD")
        self.version = fields.get("APP_VER", "")
        self.requires = fields.get("TARGET_APP_VER", "") if fields.get("CATEGORY") == "GD" else ""
        if self.update and (fields.get("TITLE_ID") != serial or fields.get("CATEGORY") != "GD" or
                            not APP_VERSION.fullmatch(self.version)):
            raise ValueError("L’update richiede il PARAM.SFO del titolo con una versione valida.")
        if not self.update and (boot_entry or fields.get("CATEGORY") in ("HG", "DG") or metadata.get(2) == 5):
            raise ValueError("Il PKG contiene un altro eseguibile di gioco. Seleziona un update o un DLC.")
        if self.update and self.install_dir != serial:
            raise ValueError("La destinazione dell’update non corrisponde al titolo.")
        content_id = header[48:96].split(b"\0", 1)[0].decode("ascii", errors="replace")
        self.info = PackageInfo(name, content_id, fields.get("TITLE") or content_id or name.name, self.update,
                                self.version or fields.get("VERSION", ""),
                                size, os.fstat(source.fileno()).st_mtime_ns, tuple(segments))

    def read_at(self, offset, length):
        if offset < 0 or length < 0 or offset + length > self.total:
            raise ValueError("Il PKG si interrompe prima della fine dei dati.")
        chunks = []
        while length:
            index = bisect_right(self.starts, offset) - 1
            end = self.starts[index + 1] if index + 1 < len(self.starts) else self.total
            stream = self.streams[index]
            stream.seek(offset - self.starts[index])
            amount = min(length, end - offset)
            chunk = stream.read(amount)
            if len(chunk) != amount:
                raise ValueError("Il PKG si interrompe prima della fine dei dati.")
            chunks.append(chunk)
            offset += amount
            length -= amount
        return b"".join(chunks)

    def metadata(self, offset, count, length):
        data = self.read_at(offset, length)
        position = 0
        fields = {}
        for _ in range(count):
            if position + 8 > length:
                raise ValueError("Metadati PKG incompleti.")
            tag, size = struct.unpack_from(">II", data, position)
            position += 8
            if size > length - position:
                raise ValueError("Record dei metadati PKG fuori dai limiti.")
            if tag in (2, 3):
                if size != 4 or tag in fields:
                    raise ValueError("Record del tipo di pacchetto PKG non valido.")
                fields[tag] = int.from_bytes(data[position:position + 4], "big")
            elif tag == 10 and size > 8:
                directory = data[position + 8:position + size].rstrip(b"\0").decode("ascii")
                if tag in fields or not re.fullmatch(r"[A-Z]{4}[0-9]{5}", directory):
                    raise ValueError("Cartella DLC non valida.")
                fields[tag] = directory
            position += size
        return fields

    def read_data(self, offset, length):
        if offset > self.length or length > self.length - offset:
            raise ValueError("Una voce PKG supera i limiti dell’archivio.")
        block, prefix = divmod(offset, 16)
        data = self.read_at(self.offset + offset - prefix, prefix + length)
        if self.kind == 0x8000:
            initial = (self.counter + block) % (1 << 128)
            clear = AES.new(RETAIL_KEY, AES.MODE_CTR, nonce=b"", initial_value=initial).decrypt(data)
        else:
            mask = b"".join(hashlib.sha1(self.debug_seed + index.to_bytes(8, "big")).digest()[:16]
                            for index in range(block, block + (len(data) + 15) // 16))
            clear = strxor(data, mask[:len(data)])
        return clear[prefix:]

    def read_entries(self, count):
        table_size = count * ENTRY.size
        entries, total = {}, 0
        spellings = {}
        for name, name_length, offset, size, flags, padding in ENTRY.iter_unpack(self.read_data(0, table_size)):
            kind = flags & 0xFF
            allowed = 0xFF | OVERWRITE | (TYPE1_ATTRIBUTE if kind == 1 else 0)
            if (not 0 < name_length <= 256 or name < table_size or padding or flags & ~allowed or
                    kind not in DIRECTORIES | FILES or (kind in DIRECTORIES and size) or
                    (size and (offset < table_size or offset + size > self.length))):
                raise ValueError("La tabella dei file PKG contiene una voce non valida.")
            parts = safe_parts(self.read_data(name, name_length))
            key = tuple(part.casefold() for part in parts)
            if key in entries:
                raise ValueError("Il PKG contiene due voci con lo stesso percorso.")
            for depth in range(1, len(parts) + 1):
                if spellings.setdefault(key[:depth], parts[:depth]) != parts[:depth]:
                    raise ValueError("Il PKG contiene un percorso ambiguo per Windows.")
            entries[key] = Entry(parts, offset, size, flags)
            total += size
            if total > self.length:
                raise ValueError("La dimensione estratta supera il contenuto del PKG.")
        return entries

    def extract(self, stage, installed):
        for key, entry in self.entries.items():
            path = stage.joinpath(*entry.parts)
            old = installed.joinpath(*entry.parts)
            if entry.directory:
                path.mkdir(parents=True, exist_ok=True)
                continue
            if key == ("param.sfo",) and not self.update and (path.is_file() or old.is_file()):
                continue
            if not entry.flags & OVERWRITE and (path.is_file() or old.is_file()):
                if self.update and key == ("param.sfo",):
                    raise ValueError("Il PKG non consente di aggiornare il PARAM.SFO installato.")
                continue
            path.parent.mkdir(parents=True, exist_ok=True)
            digest = hashlib.sha256()
            with path.open("wb") as file:
                for position in range(0, entry.size, BLOCK_BYTES):
                    chunk = self.read_data(entry.offset + position, min(BLOCK_BYTES, entry.size - position))
                    file.write(chunk)
                    digest.update(chunk)
            yield "/".join(entry.parts), entry.size, digest.digest()


def dlc_records(destination, serial):
    index = destination / DLC_INDEX
    if index.is_symlink() or index.is_junction():
        raise ValueError("Indice DLC non valido.")
    if not index.exists():
        return {}
    with index.open("rb") as stream:
        raw = stream.read(16 * 1024**2 + 1)
    if len(raw) > 16 * 1024**2 or not raw.startswith(b"DLC1" + serial.encode("ascii")):
        raise ValueError("Indice DLC non valido per questo titolo.")
    records = {}
    pos = 13
    while pos < len(raw):
        if len(raw) - pos < DLC_RECORD.size:
            raise ValueError("Indice DLC troncato.")
        size, digest, length = DLC_RECORD.unpack_from(raw, pos)
        pos += DLC_RECORD.size
        if not 2 <= length <= 4096 or pos + length > len(raw) or raw[pos + length - 1]:
            raise ValueError("Percorso DLC troncato.")
        parts = safe_parts(raw[pos:pos + length - 1])
        pos += length
        name = "/".join(parts)
        if len(parts) < 2 or not re.fullmatch(r"[A-Z]{4}[0-9]{5}", parts[0]) or name.casefold() in records:
            raise ValueError("Destinazione DLC non valida.")
        records[name.casefold()] = (name, size, digest)
    return records


def write_dlc_index(stage, serial, records):
    with (stage / DLC_INDEX).open("xb") as index:
        index.write(b"DLC1" + serial.encode("ascii"))
        for name, size, digest in sorted(records.values()):
            encoded = name.encode("utf-8") + b"\0"
            if len(encoded) > 4096 or index.tell() + DLC_RECORD.size + len(encoded) > 16 * 1024**2:
                raise ValueError("Indice DLC troppo grande.")
            index.write(DLC_RECORD.pack(size, digest, len(encoded)))
            index.write(encoded)


def import_packages(disc, packages, log, user="00000001", licenses=()):
    disc = disc.resolve(strict=True)
    title = core.inspect(disc)
    serial = title["title_id"]
    installed = private_game(disc, serial)
    destination = disc / "recompiler-data"
    if any(path.is_symlink() or path.is_junction()
           for path in (installed, *installed.parents) if path.is_relative_to(destination)):
        raise ValueError("La cartella dei dati privati punta a un collegamento.")
    if len(packages) > 64 or not packages and not licenses:
        raise ValueError("Seleziona da uno a 64 PKG.")
    with ExitStack() as opened:
        items = []
        consumed = set()
        reviewed = all(isinstance(source, PackageInfo) for source in packages)
        sources = packages
        if not reviewed:
            sources = sorted(packages, key=lambda p: not isinstance(p, PackageInfo) and not p.name.lower().endswith("_00.pkg"))
        for source in sources:
            try:
                path = source.path if isinstance(source, PackageInfo) else source
                if path in consumed:
                    continue
                package = open_package(opened, path, serial)
                consumed.update(part[0] for part in package.info.segments)
                if isinstance(source, PackageInfo) and source != package.info:
                    raise ValueError("Il PKG selezionato è cambiato. Selezionalo di nuovo.")
                items.append((path, package))
            except (OSError, ValueError) as error:
                raise ValueError(f"{path.name} · {error}") from error
        # Studio's reviewed list already has the order chosen by the user.
        if not reviewed:
            items.sort(key=lambda item: (not item[1].update, item[1].version if item[1].update else ""))
        updates = sum(package.update for _, package in items)
        current = installed / "PARAM.SFO"
        version = ""
        if current.is_file():
            fields = core.sfo(current)
            installed_version = fields.get("APP_VER", "")
            if fields.get("TITLE_ID") == serial and VERSION_NUMBER.fullmatch(installed_version):
                version = installed_version
        for path, package in items:
            if package.requires:
                if (not VERSION_NUMBER.fullmatch(package.requires) or not VERSION_NUMBER.fullmatch(version)
                        or Decimal(package.requires) != Decimal(version)):
                    raise ValueError(f"{path.name} · TARGET_APP_VER = {package.requires} · APP_VER = {version or '—'}")
            elif package.update and VERSION_NUMBER.fullmatch(version) and Decimal(package.version) < Decimal(version):
                raise ValueError(f"È già presente una versione più recente ({version}).")
            if package.update:
                version = package.version
        with TemporaryDirectory(prefix=".recompiler-pkg-", dir=disc) as temp:
            stage = Path(temp) / "data"
            updates_written = {name.casefold(): name for name in (update_index(disc) or ())}
            if updates and (installed / "USRDIR/EBOOT.BIN").is_file():
                updates_written.setdefault("usrdir/eboot.bin", "USRDIR/EBOOT.BIN")
            records = dlc_records(destination, serial)
            for source, package in items:
                log(f"Importo {source.name}…")
                target = stage / "dev_hdd0/game" / package.install_dir
                target.mkdir(parents=True, exist_ok=True)
                existing = private_game(disc, package.install_dir)
                if existing.is_symlink() or existing.is_junction():
                    raise ValueError("La cartella dei dati privati punta a un collegamento.")
                try:
                    for name, size, digest in package.extract(target, existing):
                        path = package.install_dir + "/" + name
                        if package.update:
                            records.pop(path.casefold(), None)
                            updates_written[name.casefold()] = name
                        elif package.install_dir != serial or name.casefold() not in updates_written:
                            records[path.casefold()] = (path, size, digest)
                except (ValueError, OSError) as error:
                    raise ValueError(f"{source.name} · {error}") from error
            if items and (records or (destination / DLC_INDEX).exists()):
                write_dlc_index(stage, serial, records)
            if updates:
                (stage / UPDATE_INDEX).write_text(json.dumps(sorted(updates_written.values()), ensure_ascii=False),
                                                  encoding="utf-8")
            core.add_licenses(stage, user, licenses)
            if destination.exists():
                publish_files(stage, destination)
            else:
                stage.rename(destination)
        return updates, len(items) - updates, version or title["app_version"] or ""
