"""Find candidate no-message warning sites in one native image."""
from collections import Counter, defaultdict
import csv
import json
from pathlib import Path
import struct
import subprocess
import sys

from tools.aot.btf import record_sizes
from tools.aot.elf import ELF, btf_dump
from tools.aot.x86 import relative_branches


def candidates(image, owners, *, elf=None):
    if elf is None:
        elf = ELF(image)
    table, = (s for s in elf.sections if s.name == '__bug_table')
    spans = [(sym[4], sym[4] + sym[5], elf.symbol_name(sym)) for sym in elf.symbols
             if sym[1] & 15 == 2 and elf.symbol_name(sym) in owners]
    record = struct.Struct('<iiH2x')
    if record_sizes(image.parent / 'btf-ids', image)['__bug_table'] != record.size:
        raise ValueError('expected relative address, format and flags')

    def data(address, size):
        section, = (s for s in elf.sections if s.header[2] & 2 and
                    s.header[3] <= address <= s.header[3] + len(s.data) - size)
        start = address - section.header[3]
        return section.data[start:start + size]

    for index, (offset, fmt, flags) in enumerate(record.iter_unpack(table.data)):
        base = table.header[3] + index * record.size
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


def resident_sites(image, roots):
    """Measure self and one direct native edge without reading component inputs."""
    elf = ELF(image)
    text, = (s for s in elf.sections if s.name == '.text')
    symbols = defaultdict(list)
    addresses = defaultdict(list)
    for sym in elf.symbols:
        if sym[1] & 15 == 2 and sym[5]:
            name = elf.symbol_name(sym)
            symbols[name].append((sym[4], sym[5]))
            addresses[sym[4]].append(name)

    edges = defaultdict(list)
    for root in sorted(roots):
        (base, size), = symbols[root]
        start = base - text.header[3]
        if start < 0 or start + size > len(text.data) or addresses[base] != [root]:
            raise ValueError(f'ambiguous or non-text entry {root}')
        edges[root].append((root, 'self'))
        code = text.data[start:start + size]
        for branch in relative_branches(image.parent / 'native-insn.so', code, [(0, size)], ()):
            kind = {0xe8: 'call', 0xe9: 'jump', 0xeb: 'jump'}.get(code[branch['start']])
            if not kind or not branch['control_flow'] or 0 <= branch['target'] < size:
                continue
            for owner in addresses.get(base + branch['target'], ()):
                edges[owner].append((root, kind))

    ids = defaultdict(list)
    for row in btf_dump(image):
        if row['kind'] == 'FUNC' and row['name'] in edges:
            ids[row['name']].append(row['id'])
    for ordinal, pc, owner in candidates(image, edges, elf=elf):
        (base, size), = symbols[owner]
        if addresses[base] != [owner] or not base <= pc < base + size:
            raise ValueError(f'ambiguous warning owner {owner}')
        owner_id, = ids[owner]
        for root, kind in edges[owner]:
            root_id, = ids[root]
            yield root, root_id, kind, owner, owner_id, ordinal


def compare(rows, requests):
    native = Counter((root, owner, ordinal) for root, _, _, owner, _, ordinal in rows)
    submitted = Counter((root, owner, int(ordinal)) for root, owner, ordinal in requests)
    if not native or native != submitted:
        raise ValueError(f'missing {native - submitted}, unexpected {submitted - native}')


def report(image, out):
    cases = json.loads(Path(__file__).with_name('config.json').read_text())
    roots = {label: case['inputs'][0] for label, case in cases.items()}
    rows = list(resident_sites(image, set(roots.values())))
    compare(rows, ((root, owner, ordinal) for label, root in roots.items()
                   for ordinal, owner, _, _ in csv.reader(
                       (out / label / 'requests.tsv').read_text().splitlines(), delimiter='\t')))
    writer = csv.writer(sys.stdout, lineterminator='\n')
    writer.writerow(['entry', 'entry_btf_id', 'edge', 'owner', 'owner_btf_id', 'ordinal'])
    writer.writerows(rows)


if __name__ == '__main__':
    if sys.argv[1] == '--compare':
        _, _, image, out = sys.argv
        report(Path(image), Path(out))
    else:
        main(Path(sys.argv[1]), set(sys.argv[2:]))
