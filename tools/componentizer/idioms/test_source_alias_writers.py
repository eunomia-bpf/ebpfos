#!/usr/bin/env python3
"""Replaceable aliases cannot close whole-image field-writer obligations."""
import argparse
import csv
import gzip
import hashlib
import json
from pathlib import Path
import subprocess


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tool', type=Path, required=True)
    parser.add_argument('--baseline', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)

    def run(label, command):
        command = list(map(str, command))
        result = subprocess.run(command, capture_output=True)
        (out / (label + '.json.gz')).write_bytes(gzip.compress(json.dumps({
            'argv': command, 'rc': result.returncode,
            'stdout': result.stdout.decode(errors='replace'),
            'stderr': result.stderr.decode(errors='replace'),
        }).encode()))
        result.check_returncode()

    source = out / 'types.c'
    source.write_text('struct node { struct node *next; };\n'
                      'void live(struct node *n, struct node *v) { if(v) n->next=v; }\n'
                      'void probe(struct node *n) { (void)n; }\n')
    run('types', ['clang-18', '-target', 'bpf', '-O1', '-g', '-c', source,
                  '-o', out / 'types.o'])
    rows = []
    for binding, linkage, replaceable in [('fixed', '', False),
                                          ('weak', 'weak ', True),
                                          ('weak_odr', 'weak_odr ', False)]:
        for effect in ['', ' memory(none)', ' memory(read)']:
            label = binding + ('-' + effect.strip().replace('(', '-').replace(')', '')
                               if effect else '')
            ir = out / (label + '.ll')
            ir.write_text('target datalayout="e-m:e-p:64:64-i64:64-n8:16:32:64-S128"\n'
                          'define void @live(ptr %n,ptr %v) {\n'
                          ' %ok=icmp ne ptr %v,null\n'
                          ' br i1 %ok,label %write,label %done\n'
                          'write: store ptr %v,ptr %n\n'
                          ' br label %done\ndone: ret void\n}\n'
                          'define internal void @local(ptr %n) { ret void }\n'
                          '@bound=' + linkage + 'alias void(ptr),ptr @local\n'
                          'define void @probe(ptr %n) {\n'
                          ' call void @bound(ptr %n)' + effect + '\n ret void\n}\n')
            before_hash = hashlib.sha256(ir.read_bytes()).hexdigest()
            facts = {}
            for arm, tool in [('before', args.baseline), ('after', args.tool)]:
                prefix = out / (label + '-' + arm)
                run(label + '-' + arm, [tool.resolve(), '--input', ir,
                    '--btf', out / 'types.o', '--table', str(prefix) + '.scalar',
                    '--report', str(prefix) + '.sites', '--load-table', str(prefix) + '.load',
                    '--pointer-table', str(prefix) + '.pointers',
                    '--nullability', str(prefix) + '.facts', '--complete-image'])
                fields = list(csv.DictReader(Path(str(prefix) + '.facts').open(), delimiter='\t'))
                fact = next(row for row in fields if row['type'] == 'node' and row['field'] == 'next')
                hints = list(csv.DictReader(Path(str(prefix) + '.facts.hints.tsv').open(), delimiter='\t'))
                inferred = [row for row in hints if row['source'] == '1']
                expected_closed = not (arm == 'after' and replaceable)
                assert fact['candidate_nonnull'] == str(int(expected_closed)), (label, arm, fact)
                assert fact['unknown_writers'] == str(int(not expected_closed)), (label, arm, fact)
                assert fact['writes'] == fact['nonnull_candidates'] == '1', (label, arm, fact)
                assert fact['effective_nullable'] == '1', (label, arm, fact)
                assert len(inferred) == int(expected_closed), (label, arm, hints)
                assert all(row['read_promotion'] == '0' for row in hints), (label, arm, hints)
                facts[arm] = fact
            for suffix in ['scalar', 'sites', 'load', 'pointers']:
                assert (out / (label + '-before.' + suffix)).read_bytes() == (
                    out / (label + '-after.' + suffix)).read_bytes(), (label, suffix)
            assert hashlib.sha256(ir.read_bytes()).hexdigest() == before_hash
            rows.append(dict(case=label, before_candidate=facts['before']['candidate_nonnull'],
                             after_candidate=facts['after']['candidate_nonnull'],
                             unknown_writers=facts['after']['unknown_writers'],
                             effective_nullable=1, read_promotions=0, unchanged_tables=4))
    with (out / 'checks.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    print('SOURCE_ALIAS_WRITER_CONTROLS', len(rows), 'withdrawn=3 unchanged_tables=36 read_promotions=0')


if __name__ == '__main__':
    main()
