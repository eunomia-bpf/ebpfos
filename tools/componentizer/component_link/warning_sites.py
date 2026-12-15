"""Find candidate no-message warning sites in one native image."""
import json
from pathlib import Path
import struct
import subprocess
import sys

from tools.aot.btf import record_sizes
from tools.aot.elf import ELF


def candidates(image, owners):
    elf = ELF(image)
    table, = (s for s in elf.sections if s.name == '__bug_table')
    spans = []
    bounds = {}
    for sym in elf.symbols:
        name = elf.symbol_name(sym)
        if name in ('__start___bug_table', '__stop___bug_table'):
            if name in bounds or not sym[3]:
                raise ValueError('ambiguous warning table boundary')
            bounds[name] = sym[4]
        elif sym[1] & 15 == 2 and name in owners:
            spans.append((sym[4], sym[4] + sym[5], name))
    record = struct.Struct('<iiH2x')
    if record_sizes(image.parent / 'btf-ids', image)['__bug_table'] != record.size:
        raise ValueError('expected relative address, format and flags')

    start = table.header[3]
    if (bounds.get('__start___bug_table') != start or
            bounds.get('__stop___bug_table') != start + len(table.data) or
            len(table.data) % record.size or len(table.data) // record.size > 1 << 32):
        raise ValueError('expected the complete resident warning table')

    def data(address, size):
        section, = (s for s in elf.sections if s.header[2] & 2 and
                    s.header[3] <= address <= s.header[3] + len(s.data) - size)
        start = address - section.header[3]
        return section.data[start:start + size]

    # Ordinals count every linked record, including unrelated owners and traps.
    for index, (offset, fmt, flags) in enumerate(record.iter_unpack(table.data)):
        base = start + index * record.size
        pc = base + offset
        matches = [name for lo, hi, name in spans if lo <= pc and pc + 2 <= hi]
        if not matches or flags != 0x903:
            continue
        owner, = matches
        if data(pc, 2) == b'\x0f\x0b' and data(base + 4 + fmt, 1) == b'\0':
            yield index, pc, owner


def main(image, owners):
    sites = list(candidates(image, owners))
    if not sites:
        raise ValueError('no matching warning records')
    cmd = ['llvm-symbolizer-18', '--output-style=JSON', '--inlines', '--obj=' + str(image)]
    locations = json.loads(subprocess.check_output(cmd + [hex(pc) for _, pc, _ in sites]))
    for (index, pc, owner), loc in zip(sites, locations, strict=True):
        frames = loc['Symbol']
        if int(loc['Address'], 16) != pc or frames[-1]['FunctionName'] != owner:
            raise ValueError('warning owner mismatch')
        fields = [(f['FunctionName'], f['FileName'], f['Line'], f['Column'], f['Discriminator'])
                  for f in frames]
        print(index, *(item for frame in fields for item in frame), sep='\t')


if __name__ == '__main__':
    main(Path(sys.argv[1]), set(sys.argv[2:]))
