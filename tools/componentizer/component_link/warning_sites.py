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
    limits = {'__start___bug_table', '__stop___bug_table', '_stext', '_etext',
              '__start_rodata', '__end_rodata'}
    bounds = {}
    for sym in elf.symbols:
        name = elf.symbol_name(sym)
        if name in limits:
            if name in bounds or not sym[3]:
                raise ValueError('ambiguous warning image boundary')
            bounds[name] = sym[4]
        elif sym[1] & 15 == 2 and name in owners:
            spans.append((sym[4], sym[4] + sym[5], name))
    record = struct.Struct('<iiH2x')
    if record_sizes(image.parent / 'btf-ids', image)['__bug_table'] != record.size:
        raise ValueError('expected relative address, format and flags')

    if bounds.keys() != limits:
        raise ValueError('missing warning image boundary')
    text_start, text_end = bounds['_stext'], bounds['_etext']
    ro_start, ro_end = bounds['__start_rodata'], bounds['__end_rodata']
    if text_start >= text_end or ro_start >= ro_end:
        raise ValueError('invalid warning image range')
    start = table.header[3]
    if (bounds['__start___bug_table'] != start or
            bounds['__stop___bug_table'] != start + len(table.data) or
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
        pc, message = base + offset, base + 4 + fmt
        # Both trap bytes must survive init. The format displacement is
        # relative to its own field and must point into resident rodata.
        if flags != 0x903 or not (text_start <= pc and pc + 2 <= text_end and
                                  ro_start <= message < ro_end):
            continue
        matches = [name for lo, hi, name in spans if lo <= pc and pc + 2 <= hi]
        if not matches:
            continue
        owner, = matches
        if data(pc, 2) == b'\x0f\x0b' and data(message, 1) == b'\0':
            yield index, pc, owner


def main(image, owners, stream=None):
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
        print(index, *(item for frame in fields for item in frame), sep='\t', file=stream)
    return [index for index, _, _ in sites]


def lower(image, owners, source, output):
    """Return resident ordinals only for an exact match with the linked warnings."""
    from tools import toolchain

    sites = output.with_suffix('.sites.tsv')
    with sites.open('w') as stream:
        ids = main(image, set(owners), stream)
    emitted = subprocess.check_output([toolchain.path('native-component'), '--warning-sites',
                                       source, sites, output], text=True)
    if sorted(int(row.partition('\t')[0]) for row in emitted.splitlines()) != ids:
        raise ValueError('linked warnings differ from resident sites')
    return ids


if __name__ == '__main__':
    main(Path(sys.argv[1]), set(sys.argv[2:]))
