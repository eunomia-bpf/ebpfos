#!/usr/bin/env python3
"""Bounded array writers join one field fact; no admission claim."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import subprocess


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('baseline', 'tool', 'out'):
        parser.add_argument('--'+name, type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    prefix = '''struct node { int *pointer; unsigned long marker; };
struct slots { struct node nodes[2]; };
struct matrix { int *cells[2][2]; };
int target;
void direct(struct node *p) { p->pointer=&target; }
'''
    cases = {
        'masked-null': 'void change(struct slots *p, unsigned i) { p->nodes[i&1].pointer=0; }',
        'selected-null': 'void change(struct slots *p, unsigned i) { p->nodes[i?1:0].pointer=0; }',
        'masked-source': 'void change(struct slots *p, unsigned i) { p->nodes[i&1].pointer=&target; }',
        'masked-poison': 'void change(struct slots *p, unsigned i) { p->nodes[i&1].pointer=(int *)256; }',
        'nested-null': 'void change(struct matrix *p, unsigned i, unsigned j) { p->cells[i&1][j&1]=0; }',
        'unbounded': 'void change(struct slots *p, unsigned i) { p->nodes[i].pointer=0; }',
        'negative': 'void change(struct slots *p, int i) { p->nodes[(i&1)-1].pointer=0; }',
        'past-end': 'void change(struct slots *p, unsigned i) { p->nodes[i&3].pointer=0; }',
        'partial': 'void change(struct slots *p, unsigned i) { ((unsigned char *)&p->nodes[i&1].pointer)[1]=0; }',
    }
    summary = []

    def run(label, command):
        result = subprocess.run(list(map(str, command)), capture_output=True)
        (args.out/(label+'.log')).write_bytes(result.stdout+result.stderr)
        result.check_returncode()

    def rows(path):
        return list(csv.DictReader(path.open(), delimiter='\t'))

    for name, code in cases.items():
        work = args.out/name
        work.mkdir(exist_ok=True)
        (work/'source.c').write_text(prefix+code+'\n')
        run(name+'-ir', ['clang-18', '-O1', '-g', '-emit-llvm', '-c', work/'source.c', '-o', work/'source.bc'])
        run(name+'-btf', ['clang-18', '-target', 'bpf', '-O1', '-g', '-c', work/'source.c', '-o', work/'reference.o'])
        identity = hashlib.sha256((work/'source.bc').read_bytes()).hexdigest()
        for arm, tool in [('baseline', args.baseline), ('fixed', args.tool), ('repeat', args.tool)]:
            stem = work/arm
            run(name+'-'+arm, [tool.resolve(), '--input', work/'source.bc', '--btf', work/'reference.o',
                '--table', str(stem)+'.scalar', '--load-table', str(stem)+'.load',
                '--report', str(stem)+'.sites', '--pointer-table', str(stem)+'.pointers',
                '--nullability', str(stem)+'.facts'])
        assert identity == hashlib.sha256((work/'source.bc').read_bytes()).hexdigest()
        for extension in ('scalar', 'load', 'sites'):
            assert (work/('baseline.'+extension)).read_bytes() == (work/('fixed.'+extension)).read_bytes()
        for extension in ('scalar', 'load', 'sites', 'pointers', 'facts'):
            assert (work/('fixed.'+extension)).read_bytes() == (work/('repeat.'+extension)).read_bytes()
        facts = rows(work/'fixed.facts')
        writers = [r for r in rows(work/'fixed.pointers') if r['function']=='change']
        recognized = name in ('masked-null', 'selected-null', 'masked-source', 'masked-poison', 'nested-null')
        if recognized:
            field = next(r for r in facts if r['type']==('matrix' if name=='nested-null' else 'node'))
            assert field['writes']==('1' if name=='nested-null' else '2'), field
            assert len(writers)==(4 if name=='nested-null' else 2), writers
            assert not [r for r in rows(work/'baseline.pointers') if r['function']=='change']
            assert field['nulls']==('1' if name.endswith('null') else '0'), field
            assert field['integer_addresses']==('1' if name=='masked-poison' else '0'), field
            assert field['unknown_writers']=='0', field
            assert len({(r['field_btf_id'],r['field_offset']) for r in writers})==1
        else:
            assert not writers, writers
            assert all(int(r['unknown_writers'])>0 for r in facts), facts
            assert (work/'baseline.facts').read_bytes() == (work/'fixed.facts').read_bytes()
        assert all(r['effective_nullable']=='1' for r in facts), facts
        summary.append(dict(case=name, recognized=recognized, destinations=len(writers), passed=True))
    (args.out/'summary.json').write_text(json.dumps(summary, indent=2))
    print('BOUNDED_POINTER_WRITERS', len(summary))


if __name__ == '__main__':
    main()
