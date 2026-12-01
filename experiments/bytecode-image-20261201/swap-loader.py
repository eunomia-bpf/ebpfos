"""Write a copy of a bundle's rootfs.tar.gz whose usr/local/bin/image-link is the given binary.

usage: python3 swap-loader.py ROOTFS_IN ROOTFS_OUT LOADER
"""
import sys
import tarfile
from pathlib import Path

source, target, loader = sys.argv[1], sys.argv[2], Path(sys.argv[3])
with tarfile.open(source, 'r:gz') as old, tarfile.open(target, 'w:gz', compresslevel=1) as new:
    swapped = 0
    for member in old:
        if member.name == './usr/local/bin/image-link':
            member.size = loader.stat().st_size
            with loader.open('rb') as stream:
                new.addfile(member, stream)
            swapped += 1
        elif member.isfile():
            new.addfile(member, old.extractfile(member))
        else:
            new.addfile(member)
assert swapped == 1, swapped
print(target, Path(target).stat().st_size)
