#!/usr/bin/env python3
"""F through actual BTF value subobjects must not grant neighboring storage."""
import argparse
import csv
import json
from pathlib import Path
import struct
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'eval/whole_image'))
from scope_codegen import sections

SOURCE = '''struct written {unsigned first,second;};
typedef struct written written_alias;
struct other {unsigned value;};
struct container {unsigned prefix;written_alias record;
 struct written array[2];struct written *indirect;
 union {struct written record;unsigned raw[2];} choice;unsigned suffix;};
unsigned entry(struct container *p,struct other *q) {
 return p->record.first+p->array[1].second+(unsigned)(long)p->indirect+
        p->choice.raw[0]+p->suffix+q->value;}
'''


def records(data):
    b = sections(data)['.BTF']
    _, _, _, header, to, tl, so, sl = struct.unpack_from('<HBBIIIII', b)
    strings = b[header + so:header + so + sl]
    name = lambda off: strings[off:].split(b'\0', 1)[0].decode()
    types = {}; cursor = header + to; end = cursor + tl; index = 0
    while cursor < end:
        index += 1; nm, info, size = struct.unpack_from('<III', b, cursor)
        kind, count = info >> 24 & 31, info & 65535
        words = {1: 1, 2: 0, 3: 3, 4: 3*count, 5: 3*count, 6: 2*count,
                 7: 0, 8: 0, 9: 0, 10: 0, 11: 0, 12: 0, 13: 2*count,
                 14: 1, 15: 3*count, 16: 0, 17: 1, 18: 0, 19: 3*count}[kind]
        if kind == 4:
            members = {}
            for i in range(count):
                member, tid, bit = struct.unpack_from('<III', b, cursor + 12 + i*12)
                assert not bit % 8
                members[name(member)] = bit // 8
            types[name(nm)] = (index, size, members)
        cursor += 12 + 4*words
    return types


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--tool', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args(); out = a.out.resolve(); out.mkdir(parents=True, exist_ok=True)
    commands = []

    def run(argv, expected=0):
        argv = list(map(str, argv)); r = subprocess.run(argv, capture_output=True, text=True)
        commands.append(dict(argv=argv, rc=r.returncode, stdout=r.stdout, stderr=r.stderr))
        (out / 'commands.json').write_text(json.dumps(commands, indent=2))
        assert r.returncode == expected, commands[-1]
        return r.stdout

    (out / 'source.c').write_text(SOURCE)
    run(['clang-18', '-target', 'bpf', '-O1', '-g', '-c', out / 'source.c',
         '-o', out / 'source.o'])
    types = records((out / 'source.o').read_bytes())
    container, _, members = types['container']; written, width, _ = types['written']
    other = types['other'][0]
    cases = [
        ('typedef_subobject', container, members['record'] + 4, 4, written, True),
        ('array_element', container, members['array'] + width + 4, 4, written, True),
        ('cross_record_boundary', container, members['record'] + width - 2, 4, written, False),
        ('cross_array_element', container, members['array'] + width - 2, 4, written, False),
        ('neighbor_before', container, members['prefix'], 4, written, False),
        ('neighbor_after', container, members['suffix'], 4, written, False),
        ('pointer_not_followed', container, members['indirect'], 4, written, False),
        ('union_member_unselected', container, members['choice'], 4, written, False),
        ('another_type', container, members['record'], 4, other, False),
        ('unresolved_source', container, members['record'], 4, 0, False),
        ('direct_type', written, 4, 4, written, True),
        ('existing_exact', container, members['prefix'], 4, 0, True),
        ('existing_inner', container, members['record'], 4, written, True),
    ]
    header = 'function\tbtf_id\toffset\tsize\n'
    (out / 'types.tsv').write_text('function\tinstruction\tbtf_id\ttype\tsource\n' +
        ''.join(f'{n}\t1\t{typ}\t\tsource_layout\n' for n, _, _, _, typ, _ in cases))
    (out / 'original.tsv').write_text(header +
        f'existing_exact\t{container}\t{members["prefix"]}\t4\n' +
        f'existing_inner\t{container}\t{members["record"]}\t4\n')
    (out / 'requests.tsv').write_text(header + ''.join(
        f'{n}\t{typ}\t{off}\t{size}\n' for n, typ, off, size, _, _ in cases))
    argv = [a.tool.resolve(), out / 'source.o', *[out / f for f in
            ['types.tsv', 'original.tsv', 'requests.tsv', 'fields.tsv', 'tiers.csv']]]
    counts = json.loads(run(argv))
    rows = list(csv.DictReader((out / 'fields.tsv').open(), delimiter='\t'))
    actual = {r['function'] for r in rows}
    assert actual == {n for n, _, _, _, _, allowed in cases if allowed}, actual
    assert counts['added_rows'] == 3 and counts['F_functions'] == 3, counts
    tiers = list(csv.DictReader((out / 'tiers.csv').open()))
    assert {r['function'] for r in tiers} == {'typedef_subobject', 'array_element', 'direct_type'}
    # Metadata must still exclude every measured refused span.
    for n, typ, off, size, _, allowed in cases:
        present = any(r['function'] == n and int(r['btf_id']) == typ and
                      int(r['offset']) == off and int(r['size']) == size for r in rows)
        assert present == allowed, (n, rows)
    result = [dict(case=n, allowed=int(n in actual), expected=int(allowed), passed=1)
              for n, _, _, _, _, allowed in cases]
    with (out / 'results.csv').open('w') as f:
        w = csv.DictWriter(f, list(result[0]), lineterminator='\n'); w.writeheader(); w.writerows(result)
    print(json.dumps(dict(controls=len(result), passed=True, verifier_runs=0)))


if __name__ == '__main__':
    main()
