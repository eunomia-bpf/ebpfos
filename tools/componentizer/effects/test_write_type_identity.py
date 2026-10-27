#!/usr/bin/env python3
"""Ambiguous GEP names cannot add F authority; ordinary declarations stay equal."""
import argparse
import csv
import json
from pathlib import Path
import subprocess

SOURCE = '''
struct left {unsigned long first, second;};
struct right {unsigned long value, other;};
void left_write(struct left *p) {p->first=1;}
void right_write(struct right *p) {p->value=2;}
void cast_write(struct right *p) {((struct left *)p)->first=3;}
void joined_write(struct right *p, unsigned choose) {
  unsigned long *slot=choose ? &p->value : &p->other; *slot=4;
}
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['before', 'after', 'authority', 'out']:
        parser.add_argument('--'+name, type=Path, required=True)
    args = parser.parse_args(); out = args.out.resolve(); out.mkdir(parents=True, exist_ok=True)
    commands = []

    def run(argv):
        result = subprocess.run(list(map(str, argv)), capture_output=True, text=True)
        commands.append(dict(argv=result.args, rc=result.returncode,
                             stdout=result.stdout, stderr=result.stderr))
        (out/'commands.json').write_text(json.dumps(commands, indent=2))
        result.check_returncode(); return result.stdout

    (out/'source.c').write_text(SOURCE)
    run(['clang-18', '-g', '-O1', '-target', 'bpf', '-c', out/'source.c', '-o', out/'types.o'])
    run(['clang-18', '-g', '-O1', '-Xclang', '-disable-llvm-passes', '-emit-llvm',
         '-c', out/'source.c', '-o', out/'frontend.bc'])
    run(['opt-18', '-passes=sroa,mem2reg,simplifycfg', out/'frontend.bc', '-S', '-o', out/'source.ll'])
    original = (out/'source.ll').read_text()
    merged = '\n'.join(line for line in original.splitlines()
                       if not line.startswith('%struct.right =')).replace('%struct.right', '%struct.left')
    assert merged != original
    rows = []
    for case, source in [('original', original), ('merged', merged)]:
        folder = out/case; folder.mkdir(exist_ok=True); unit = folder/'source.ll'; unit.write_text(source)
        tables = {}
        for arm in ['before', 'after']:
            prefix = folder/arm
            run([getattr(args, arm).resolve(), '--input', unit, '--btf', out/'types.o',
                 '--table', prefix.with_suffix('.scalar.tsv'), '--report', prefix.with_suffix('.sites.tsv'),
                 '--load-table', prefix.with_suffix('.fields.tsv'), '--write-types', prefix.with_suffix('.types.tsv')])
            tables[arm] = list(csv.DictReader(prefix.with_suffix('.types.tsv').open(), delimiter='\t'))
        for leaf in ['scalar.tsv', 'sites.tsv', 'fields.tsv']:
            assert (folder/('before.'+leaf)).read_bytes() == (folder/('after.'+leaf)).read_bytes()
        def types(arm, name):
            return {r['type'] for r in tables[arm] if r['function'] == name and r['btf_id'] != '0'}
        assert types('before', 'left_write') == types('after', 'left_write') == {'left'}
        assert types('after', 'right_write') == {'right'}
        assert types('before', 'cast_write') == {'left', 'right'}
        assert types('after', 'cast_write') == {'right'}
        assert types('before', 'right_write') == ({'left', 'right'} if case == 'merged' else {'right'})
        # This joined destination has no independent nominal binding. Leave
        # it unresolved rather than manufacturing the source argument type.
        assert types('after', 'joined_write') == (set() if case == 'merged' else {'right'})
        assert types('before', 'joined_write') == ({'left'} if case == 'merged' else {'right'})
        rows.append(dict(case=case, function='joined_write', requested_type='inventory only',
            before_eligible='left' in types('before', 'joined_write'), after_eligible=False,
            ordinary_declarations_equal=True, passed=True, verifier_runs=0))
        left = next(r['btf_id'] for r in tables['before'] if r['type'] == 'left')
        right = next(r['btf_id'] for r in tables['before'] if r['type'] == 'right')
        for function in ['right_write', 'cast_write']:
            for type_name, type_id in [('left', left), ('right', right)]:
                request = folder/(function+'-'+type_name+'.tsv')
                request.write_text(f'function\tbtf_id\toffset\tsize\n{function}\t{type_id}\t8\t8\n')
                eligible = {}
                for arm in ['before', 'after']:
                    prefix = folder/(arm+'-'+function+'-'+type_name)
                    result = json.loads(run([args.authority.resolve(), folder/(arm+'.types.tsv'),
                        folder/(arm+'.fields.tsv'), request, prefix.with_suffix('.fields.tsv'),
                        prefix.with_suffix('.tiers.csv')]))
                    eligible[arm] = bool(result['eligible_requests'])
                assert eligible['after'] == (type_name == 'right')
                assert eligible['before'] == (type_name == 'right' or function == 'cast_write' or case == 'merged')
                rows.append(dict(case=case, function=function, requested_type=type_name,
                    before_eligible=eligible['before'], after_eligible=eligible['after'],
                    ordinary_declarations_equal=True, passed=True, verifier_runs=0))
    with (out/'results.csv').open('w') as stream:
        writer = csv.DictWriter(stream, list(rows[0]), lineterminator='\n')
        writer.writeheader(); writer.writerows(rows)
    print(json.dumps(dict(controls=len(rows), passed=True, verifier_runs=0)))


if __name__ == '__main__':
    main()
