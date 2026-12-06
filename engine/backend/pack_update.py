"""Pack a locally installed PS3 disc update and generate its launcher manifest."""

import argparse
import hashlib
from pathlib import Path
import re
import struct
from tempfile import TemporaryDirectory

from .prepare_dump import inspect, sfo

BOOT_FILES = ("USRDIR/EBOOT.BIN", "PARAM.SFO")
DATA_ONLY = 0x80000000
ARCHIVE = "UPDATE.BIN"
MANIFEST = "recompiler_title_update_manifest.h"
BINARY_MANIFEST = "recompiler_title_update_manifest.bin"


def literal(value):
    return '"' + ''.join(chr(byte) if 32 <= byte < 127 and byte not in (34, 92)
                         else f"\\{byte:03o}" for byte in value.encode("utf-8")) + '"'


def initializer(name, offset, size, digest):
    sha = ", ".join(f"0x{value:02x}" for value in digest)
    return f"{{{literal(name)}, {offset}, {size}, {{{sha}}}}}"


def pack(disc, update, output, include=None):
    title_id = inspect(disc)["title_id"]
    files = {}
    paths = update.rglob("*") if include is None else (update / name for name in include)
    for path in paths:
        relative = path.relative_to(update).as_posix()
        if (".." in path.relative_to(update).parts or any(c in relative for c in '\\:\r\n') or
                any(parent.is_symlink() or parent.is_junction()
                    for parent in (path, *path.parents) if parent.is_relative_to(update))):
            raise ValueError(f"Unsupported update path: {relative}")
        if path.is_file():
            files[relative] = path
        elif not path.is_dir():
            raise ValueError(f"Unsupported file type: {relative}")
    data_only = BOOT_FILES[0] not in files
    if BOOT_FILES[1] not in files or (not data_only and not files[BOOT_FILES[0]].stat().st_size):
        raise ValueError("Missing PARAM.SFO or empty update executable")
    if data_only and any(name.casefold() == BOOT_FILES[0].casefold() for name in files):
        raise ValueError("Unexpected spelling of USRDIR/EBOOT.BIN")
    fields = sfo(files["PARAM.SFO"])
    version = fields.get("APP_VER", "")
    if fields.get("TITLE_ID") != title_id or fields.get("CATEGORY") != "GD" or not re.fullmatch(r"[0-9]{2}\.[0-9]{2}", version):
        raise ValueError("The update must be game data for the exact disc title ID and a valid APP_VER")
    protected_disc = output.is_relative_to(disc) and output != disc / "recompiler-update"
    if output.exists() or output.is_relative_to(update) or protected_disc:
        raise ValueError("Choose a new output folder outside the disc and update folders")

    order = sorted(files.keys() - set(BOOT_FILES)) + [name for name in BOOT_FILES if name in files]
    with TemporaryDirectory(dir=output.parent) as scratch:
        pending = Path(scratch) / "packed"
        pending.mkdir()
        archive_hash = hashlib.sha256()
        rows = []
        records = bytearray()
        with (pending / ARCHIVE).open("xb") as bundle:
            for name in order:
                start = bundle.tell()
                file_hash = hashlib.sha256()
                with files[name].open("rb") as source:
                    while chunk := source.read(65536):
                        file_hash.update(chunk)
                        archive_hash.update(chunk)
                        bundle.write(chunk)
                size = bundle.tell() - start
                digest = file_hash.digest()
                rows.append("    " + initializer(name, start, size, digest) + ",")
                encoded = name.encode("utf-8") + b"\0"
                if len(encoded) > 4096:
                    raise ValueError(f"Unsupported update path: {name}")
                records += struct.pack("<QQ32sH", start, size, digest, len(encoded)) + encoded
                if len(records) + 80 > 2 * 1024 * 1024:
                    raise ValueError("The update manifest exceeds the runtime capacity")
            size, digest = bundle.tell(), archive_hash.digest()
            archive = initializer(ARCHIVE, 0, size, digest)
        (pending / MANIFEST).write_text("\n".join([
            "#pragma once", "", "#include <array>", "#include <cstdint>", "",
            "namespace recompiler_title_update", "{",
            f'inline constexpr const char title_id[] = "{title_id}";',
            f'inline constexpr const char update_version[] = "{version}";',
            "struct asset { const char* path; std::uint64_t offset, size; std::array<unsigned char, 32> hash; };",
            f"inline constexpr std::array<asset, {len(rows)}> assets{{{{",
            *rows, "}};", f"inline constexpr asset archive{archive};", "}", "",
        ]), encoding="utf-8", newline="\n")
        (pending / BINARY_MANIFEST).write_bytes(
            struct.pack("<10s6sQ32sI", title_id.encode("ascii"), version.encode("ascii"),
                        size, digest, len(rows) | (DATA_ONLY if data_only else 0)) + records)
        pending.rename(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("disc", "update", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    try:
        pack(args.disc.resolve(strict=True), args.update.resolve(strict=True), args.output.resolve())
    except (OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")
    print(args.output / ARCHIVE)
    print(args.output / MANIFEST)


if __name__ == "__main__":
    main()
