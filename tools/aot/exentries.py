"""Count an image's exception-table entries by fixup type.

A compiled definition's probe loads are exactly its EX_TYPE_BPF entries: each
one is an address-range test and a fault continuation that the native function
it replaces does not have. Native code contributes the kernel's own entries
(EX_TYPE_UACCESS and friends), so the two images' tables are read the same way
and compared per type.

usage: exentries.py IMAGE[,LABEL]...   (CSV on stdout)
"""
import argparse
import csv
import struct
import sys
from collections import Counter
from pathlib import Path

from tools.aot.elf import ELF

ENTRY = 12
TYPE_BPF = 7


def entries(image):
    """Fixup-type histogram of one image's __ex_table section."""
    counts = Counter()
    for section in image.sections:
        if section.name != '__ex_table':
            continue
        for at in range(0, len(section.data) - ENTRY + 1, ENTRY):
            _, _, data = struct.unpack_from('<iiI', section.data, at)
            counts[data & 0xff] += 1
    return counts


def table(tagged):
    rows = []
    for tag, path in tagged:
        image = ELF(path, machine=62, relocatable=False,
                    load_symbols=False, load_data=True)
        counts = entries(image)
        rows.append(dict(image=tag, path=str(path), probe_loads=counts[TYPE_BPF],
                         kernel_entries=sum(counts.values()) - counts[TYPE_BPF],
                         total=sum(counts.values()),
                         types=','.join(f'{kind}:{count}' for kind, count in sorted(counts.items()))))
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('image', nargs='+', help='IMAGE or LABEL=IMAGE')
    args = parser.parse_args()
    tagged = []
    for item in args.image:
        tag, _, path = item.rpartition('=')
        tagged.append((tag or Path(path).stem, Path(path or item)))
    writer = csv.DictWriter(sys.stdout, ['image', 'path', 'probe_loads', 'kernel_entries',
                                         'total', 'types'], lineterminator='\n')
    writer.writeheader()
    writer.writerows(table(tagged))


if __name__ == '__main__':
    main()