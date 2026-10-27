#!/usr/bin/env python3
"""Conflicting nominal GEP types cannot supply exact field authority."""
import argparse
import csv
import json
from pathlib import Path
import subprocess

from test_write_type_identity import SOURCE


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['before', 'after', 'out']:
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve(); out.mkdir(parents=True, exist_ok=True)
    commands, results = [], []

    def run(argv):
        p = subprocess.run(list(map(str, argv)), capture_output=True, text=True)
        commands.append(dict(argv=p.args, rc=p.returncode, stdout=p.stdout, stderr=p.stderr))
        (out/'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
        p.check_returncode()

    source = SOURCE + '\nstruct right global; void global_write(void){global.value=5;}\n'
    (out/'source.c').write_text(source)
    run(['clang-18', '-g', '-O1', '-target', 'bpf', '-c', out/'source.c', '-o', out/'types.o'])
    erased = '''struct left {unsigned long first,second;};
struct right {unsigned long value,other;};
void keep_left(struct left *p){p->first=1;}
void keep_right(struct right *p){p->value=1;}
void left_write(void *p){} void right_write(void *p){}
void cast_write(void *p){} void joined_write(void *p,unsigned choose){}
struct right global; void global_write(void){global.value=5;}
'''
    (out/'erased.c').write_text(erased)
    run(['clang-18', '-g', '-O1', '-target', 'bpf', '-c', out/'erased.c', '-o', out/'erased.o'])
    run(['clang-18', '-g', '-O1', '-Xclang', '-disable-llvm-passes', '-emit-llvm',
         '-c', out/'source.c', '-o', out/'frontend.bc'])
    run(['opt-18', '-passes=sroa,mem2reg,simplifycfg', out/'frontend.bc', '-S', '-o', out/'source.ll'])
    original = (out/'source.ll').read_text()
    merged = '\n'.join(l for l in original.splitlines()
                       if not l.startswith('%struct.right =')).replace('%struct.right', '%struct.left')
    assert merged != original
    names = ['left_write', 'right_write', 'cast_write', 'joined_write', 'global_write']
    for layout, ir in [('original', original), ('merged', merged)]:
        for binding in ['bound', 'erased']:
            folder = out/(layout+'-'+binding); folder.mkdir(exist_ok=True)
            # Erased native pointer prototypes exercise the layout fallback;
            # original debug variables and physical IR stay available.
            unit = folder/'source.ll'; unit.write_text(ir)
            tables = {}
            for arm in ['before', 'after']:
                prefix = folder/arm
                run([getattr(args, arm).resolve(), '--input', unit, '--btf',
                     out/('types.o' if binding == 'bound' else 'erased.o'),
                     '--table', prefix.with_suffix('.scalar.tsv'),
                     '--report', prefix.with_suffix('.sites.tsv'),
                     '--load-table', prefix.with_suffix('.fields.tsv'),
                     '--write-types', prefix.with_suffix('.types.tsv')])
                tables[arm] = list(csv.DictReader(prefix.with_suffix('.fields.tsv').open(), delimiter='\t'))
            assert (folder/'before.types.tsv').read_bytes() == (folder/'after.types.tsv').read_bytes()
            written = csv.DictReader((folder/'before.types.tsv').open(), delimiter='\t')
            left = next(r['btf_id'] for r in written if r['type'] == 'left')
            def fields(arm, name):
                return {(r['btf_id'], r['offset'], r['size']) for r in tables[arm]
                        if r['function'] == name}
            for name in names:
                before, after = fields('before', name), fields('after', name)
                assert after <= before
                ambiguous = name == 'cast_write' or layout == 'merged' and name in ['right_write', 'joined_write']
                if ambiguous:
                    assert not any(r[0] == left for r in after)
                else:
                    assert before == after and after, (layout, binding, name, before, after)
                results.append(dict(layout=layout, binding=binding, function=name,
                    before_fields=len(before), after_fields=len(after), added_fields=len(after-before),
                    conflicting_name_withheld=ambiguous, passed=True, verifier_runs=0))
    assert any(r['before_fields'] > r['after_fields'] for r in results)
    with (out/'results.csv').open('w') as stream:
        w = csv.DictWriter(stream, list(results[0]), lineterminator='\n')
        w.writeheader(); w.writerows(results)
    print(json.dumps(dict(controls=len(results), passed=True, verifier_runs=0)))


if __name__ == '__main__':
    main()
