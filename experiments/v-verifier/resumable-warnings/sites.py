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
from tools.eval.specialization.addressing import branch_targets


def candidates(image, owners, *, elf=None):
    if elf is None:
        elf = ELF(image)
    table, = (s for s in elf.sections if s.name == '__bug_table')
    spans = [(base, base + size, name) for _, name, _, base, size in elf.functions()
             if name in owners]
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
    for _, name, _, base, size in elf.functions():
        symbols[name].append((base, size))
        addresses[base].append(name)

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


def warning_paths(obj, *, original=False):
    """Compare local instruction shapes, allowing the backend to reassign registers."""
    calls = set()
    for i, rel in enumerate(obj.sections):
        if rel.header[1] != 9:  # SHT_REL
            continue
        sec = rel.header[7]
        if not obj.sections[sec].header[2] & 4:
            continue
        for off, info in obj.relocation_entries(i):
            if obj.symbol_name(obj.symbols[info >> 32]) != 'bpf_ebpfos_warn_once':
                continue
            if original or info & 0xffffffff != 10 or off % 8 or (sec, off) in calls:
                raise ValueError('unexpected warning relocation')
            calls.add((sec, off))

    for _, owner, sec, start, size in sorted(obj.functions(), key=lambda f: (f[2], f[3])):
        code = obj.sections[sec].data[start:start + size]
        insns = list(struct.iter_unpack('<BBhi', code))
        for pc, (op, regs, off, imm) in enumerate(insns):
            address = sec, start + pc * 8
            if original:
                if (op, regs) != (0x85, 0x50):  # native sequence
                    continue
            elif address not in calls:
                continue
            else:
                calls.remove(address)
                if (op, regs, off, imm) != (0x85, 0x10, 0, -1):
                    raise ValueError(f'expected a relocated call in {owner}')
            guard, resume = pc - 1, pc + 1
            ordinal = None
            if not original:
                # The fair body saves a live register across two of its calls.
                if guard >= 0 and insns[guard][0] == 0xbf:
                    _, pair, _, _ = insns[guard]
                    dst, src = pair & 15, pair >> 4
                    if (dst not in range(6, 10) or src not in range(2, 6) or resume >= len(insns)
                            or insns[resume] != (0xbf, dst << 4 | src, 0, 0)):
                        raise ValueError(f'unpaired register copy in {owner}')
                    guard -= 1
                    resume += 1
                if guard < 0 or insns[guard][:3] != (0xb4, 1, 0):
                    raise ValueError(f'expected a site constant in {owner}')
                ordinal = insns[guard][3]
                guard -= 1
            targets, _, indirect, _ = branch_targets(insns)
            if guard < 0 or resume >= len(insns) or indirect or targets.intersection(range(guard + 1, resume)):
                raise ValueError(f'expected a single fallthrough into the warning in {owner}')
            jump, _, delta, limit = insns[guard]
            target = guard + 1 + delta
            if jump not in (0x15, 0x16, 0x26, 0x66, 0xa6) or not resume <= target < len(insns):
                raise ValueError(f'expected a conditional branch over the warning in {owner}')
            op, _, offset, value = insns[resume]
            yield owner, ordinal, (jump, limit, target - resume, op, offset, value)
    if calls:
        raise ValueError(f'unmatched warning relocations {calls}')


def warning_calls(obj):
    for owner, ordinal, _ in warning_paths(obj):
        yield owner, ordinal


def checked_calls(obj, requests):
    calls = list(warning_calls(obj))
    expected = [(owner, int(ordinal)) for ordinal, owner, _, _ in requests]
    if calls != expected:
        raise ValueError(f'object calls {calls}, requests {expected}')
    return calls


def compare(rows, obj, requests):
    defined = Counter(name for _, name, *_ in obj.functions())
    imports = {obj.symbol_name(sym) for sym in obj.symbols if not sym[3]}
    expected = Counter()
    for root, _, _, owner, _, ordinal in rows:
        if defined[root] != 1 or defined[owner] + (owner in imports) != 1:
            raise ValueError(f'unresolved entry or owner {root} {owner}')
        if owner in defined:
            expected[owner, ordinal] += 1
    actual = Counter(checked_calls(obj, requests))
    if not actual or actual != expected:
        raise ValueError(f'missing {expected - actual}, unexpected {actual - expected}')
    return [(*row, 'definition' if row[3] in defined else 'import') for row in rows]


def report(image, out, stream):
    cases = json.loads(Path(__file__).with_name('config.json').read_text())
    roots = {label: case['inputs'][0] for label, case in cases.items()}
    native = list(resident_sites(image, set(roots.values())))
    rows = []
    for label, root in roots.items():
        obj = ELF(out / label / 'lowered.o', machine=247)
        original = ELF(out / label / 'original.o', machine=247)
        before = [(owner, path) for owner, _, path in warning_paths(original, original=True)]
        after = [(owner, path) for owner, _, path in warning_paths(obj)]
        if before != after:
            raise ValueError(f'{label} warning paths changed: {before} vs {after}')
        with (out / label / 'requests.tsv').open() as requests:
            rows.extend(compare([r for r in native if r[0] == root], obj,
                                csv.reader(requests, delimiter='\t')))
    writer = csv.writer(stream, lineterminator='\n')
    writer.writerow(['entry', 'entry_btf_id', 'edge', 'owner', 'owner_btf_id', 'ordinal', 'binding'])
    writer.writerows(rows)


if __name__ == '__main__':
    if sys.argv[1] == '--compare':
        _, _, image, out = sys.argv
        report(Path(image), Path(out), sys.stdout)
    else:
        main(Path(sys.argv[1]), set(sys.argv[2:]))
