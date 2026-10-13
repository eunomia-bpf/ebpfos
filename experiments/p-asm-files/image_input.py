"""Read the original assembly ELF in memory, without a canonical image copy."""
import bz2
import hashlib
import lzma
from pathlib import Path
import tarfile
import zlib

CANONICAL_IMAGE = Path('/workspaces/canonical/20261006-2d3e88d9f/image.bzImage')
ORIGINAL_ELF_SHA256 = '6fd788c7198253fb35302a571326f4990274b97eafbde2c6642ad769b7c7a0c4'


def compressed_elf(path, expected=ORIGINAL_ELF_SHA256):
    data = Path(path).read_bytes()
    for magic, decode in [
            (b'\x1f\x8b\x08', lambda raw: zlib.decompress(raw, 31)),
            (b'\xfd7zXZ\x00', lambda raw: lzma.LZMADecompressor().decompress(raw)),
            (b'BZh', lambda raw: bz2.BZ2Decompressor().decompress(raw))]:
        offset = 0
        while (offset := data.find(magic, offset)) >= 0:
            try: elf = decode(data[offset:])
            except (ValueError, EOFError, OSError, lzma.LZMAError, zlib.error):
                offset += 1; continue
            if elf.startswith(b'\x7fELF'):
                actual = hashlib.sha256(elf).hexdigest()
                if actual != expected:
                    raise ValueError(f'compressed source ELF changed: {actual}, expected {expected}')
                return elf
            offset += 1
    raise ValueError(f'no original compressed ELF in {path}')


def read_original_elf(archive_path, member, compressed_image=CANONICAL_IMAGE):
    if Path(archive_path).is_file():
        with tarfile.open(archive_path) as archive:
            return archive.extractfile(member).read()
    return compressed_elf(compressed_image)
