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

    edges = defaultdict(set)
    for root in sorted(roots):
        (base, size), = symbols[root]
        start = base - text.header[3]
        if start < 0 or start + size > len(text.data) or addresses[base] != [root]:
            raise ValueError(f'ambiguous or non-text entry {root}')
        edges[root].add((root, 'self'))
        code = text.data[start:start + size]
        for branch in relative_branches(image.parent / 'native-insn.so', code, [(0, size)], ()):
            kind = {0xe8: 'call', 0xe9: 'jump', 0xeb: 'jump'}.get(code[branch['start']])
            if not kind or not branch['control_flow'] or 0 <= branch['target'] < size:
                continue
            for owner in addresses.get(base + branch['target'], ()):
                edges[owner].add((root, kind))

    ids = defaultdict(list)
    for row in btf_dump(image):
        if row['kind'] == 'FUNC' and row['name'] in edges:
            ids[row['name']].append(row['id'])
    for ordinal, pc, owner in candidates(image, edges, elf=elf):
        (base, size), = symbols[owner]
        if addresses[base] != [owner] or not base <= pc < base + size:
            raise ValueError(f'ambiguous warning owner {owner}')
        owner_id, = ids[owner]
        for root, kind in sorted(edges[owner]):
            root_id, = ids[root]
            yield root, root_id, kind, owner, owner_id, ordinal


def warning_owners(obj):
    """Identify the containing function of each relocated call in object order."""
    for i, rel in enumerate(obj.sections):
        if rel.header[1] != 9:  # SHT_REL
            continue
        sec = rel.header[7]
        code = obj.sections[sec]
        if not code.header[2] & 4:
            continue
        for off, info in obj.relocation_entries(i):
            if obj.symbol_name(obj.symbols[info >> 32]) != 'bpf_ebpfos_warn_once':
                continue
            if info & 0xffffffff != 10 or off % 8 or code.data[off] != 0x85:
                raise ValueError('expected a relocated call')
            owner, = (obj.symbol_name(sym) for sym in obj.symbols
                      if sym[1] & 15 == 2 and sym[3] == sec and sym[4] <= off
                      and off + 8 <= sym[4] + sym[5])
            yield owner


def compare(rows, obj, requests):
    defined = {obj.symbol_name(sym) for sym in obj.symbols if sym[1] & 15 == 2 and sym[5]}
    imports = {obj.symbol_name(sym) for sym in obj.symbols if not sym[3]}
    expected = Counter()
    for root, _, _, owner, _, ordinal in rows:
        if root not in defined or (owner in defined) == (owner in imports):
            raise ValueError(f'unresolved entry or owner {root} {owner}')
        if owner in defined:
            expected[owner, ordinal] += 1
    actual = Counter()
    for function, (ordinal, owner, _, _) in zip(warning_owners(obj), requests, strict=True):
        if function != owner:
            raise ValueError(f'call in {function}, request in {owner}')
        actual[owner, int(ordinal)] += 1
    if not actual or actual != expected:
        raise ValueError(f'missing {expected - actual}, unexpected {actual - expected}')
    return [(*row, 'definition' if row[3] in defined else 'import') for row in rows]


def report(image, out):
    cases = json.loads(Path(__file__).with_name('config.json').read_text())
    roots = {label: case['inputs'][0] for label, case in cases.items()}
    native = list(resident_sites(image, set(roots.values())))
    rows = []
    for label, root in roots.items():
        obj = ELF(out / label / 'lowered.o', machine=247)
        with (out / label / 'requests.tsv').open() as stream:
            rows.extend(compare([r for r in native if r[0] == root], obj,
                                csv.reader(stream, delimiter='\t')))
    writer = csv.writer(sys.stdout, lineterminator='\n')
    writer.writerow(['entry', 'entry_btf_id', 'edge', 'owner', 'owner_btf_id', 'ordinal', 'binding'])
    writer.writerows(rows)


if __name__ == '__main__':
    if sys.argv[1] == '--compare':
        _, _, image, out = sys.argv
        report(Path(image), Path(out))
    else:
        main(Path(sys.argv[1]), set(sys.argv[2:]))
