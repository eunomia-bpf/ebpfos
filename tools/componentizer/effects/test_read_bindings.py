#!/usr/bin/env python3
"""Repeated reads retain their distinct values in source effects and RT checks."""
import argparse
import csv
import gzip
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from tools.componentizer.effects.contract import compare
from tools.componentizer.effects.report import without_read_identities

SOURCE = '''struct node {unsigned refs;};
struct holder {struct node *volatile current;};
__attribute__((noinline)) static void get_ref(struct node *p){__atomic_fetch_add(&p->refs,1,0);}
__attribute__((noinline)) static void put_ref(struct node *p){__atomic_fetch_sub(&p->refs,1,0);}
int entry(struct holder *h,unsigned long n){
 struct node *first=h->current; struct node *second=h->current;
 get_ref(first); put_ref(first); return 1;
}
'''
SCALAR = '''struct state {volatile unsigned long current; unsigned long saved;};
__attribute__((noinline)) static void sink(struct state *p,unsigned long x){p->saved=x;}
int entry(struct state *s){unsigned long first=s->current;unsigned long second=s->current;
 sink(s,first);return 1;}
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('reader', 'before-reader', 'host', 'full-host', 'out'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    commands, rows, reports = [], [], {}

    def run(label, argv, data=None):
        argv = list(map(str, argv))
        result = subprocess.run(argv, input=data, capture_output=True, text=True)
        commands.append(dict(label=label, argv=argv, rc=result.returncode,
                             stdout=result.stdout, stderr=result.stderr))
        (out / 'commands.json.gz').write_bytes(gzip.compress(json.dumps(commands).encode()))
        result.check_returncode()
        return result.stdout

    pointer = SOURCE.replace('int entry(', 'struct node *entry(').replace('return 1;', 'return first;')
    saved = SOURCE.replace('struct node *volatile current;', 'struct node *volatile current; struct node *saved;')
    saved = saved.replace('return 1;', 'h->saved=first; return 1;')
    returned = SCALAR.replace('sink(s,first);return 1;', 'return first;')
    # family, source, old verdict, corrected verdict, shared-state, atomic IR
    cases = [
        ('original', 'original', SOURCE, True, True, True, False),
        ('return-only', 'original', SOURCE.replace('return 1;', 'return 9;'), True, True, True, False),
        ('source-location', 'original', '\n/* moved */\n'+SOURCE, True, True, True, False),
        ('local-names', 'original', SOURCE.replace('first', 'earlier').replace('second', 'later'), True, True, True, False),
        ('scalar-before-read', 'original', SOURCE.replace('struct node *first=', 'unsigned long extra=n+1; struct node *first=')
            .replace('return 1;', 'return extra;'), True, True, True, False),
        ('wrong-acquire', 'original', SOURCE.replace('get_ref(first)', 'get_ref(second)'), True, False, True, False),
        ('wrong-release', 'original', SOURCE.replace('put_ref(first)', 'put_ref(second)'), True, False, True, False),
        ('both-later', 'original', SOURCE.replace('get_ref(first); put_ref(first)', 'get_ref(second); put_ref(second)'), True, False, True, False),
        ('read-order', 'original', SOURCE.replace('first=h->current; struct node *second=h->current',
                                                'second=h->current; struct node *first=h->current'), True, False, True, False),
        ('changed-volatility', 'original', SOURCE.replace('*volatile current', '*current'), False, False, True, False),
        ('one-read', 'original', SOURCE.replace('second=h->current', 'second=first'), False, False, True, False),
        ('extra-read', 'original', SOURCE.replace('get_ref(first);', 'struct node *third=h->current; get_ref(first);'), False, False, True, False),
        ('atomic-original', 'atomic-original', SOURCE, True, True, True, True),
        ('atomic-acquire', 'atomic-original', SOURCE.replace('get_ref(first)', 'get_ref(second)'), True, False, True, True),
        ('pointer-return', 'pointer-return', pointer, True, True, True, False),
        ('later-pointer-return', 'pointer-return', pointer.replace('return first;', 'return second;'), True, False, True, False),
        ('pointer-store', 'pointer-store', saved, True, True, True, False),
        ('later-pointer-store', 'pointer-store', saved.replace('h->saved=first', 'h->saved=second'), True, False, True, False),
        ('scalar-call', 'scalar-call', SCALAR, True, True, True, False),
        ('later-scalar-call', 'scalar-call', SCALAR.replace('sink(s,first)', 'sink(s,second)'), True, False, True, False),
        ('shared-scalar-return', 'shared-scalar-return', returned, True, True, True, False),
        ('shared-later-return', 'shared-scalar-return', returned.replace('return first;', 'return second;'), True, True, True, False),
        ('full-scalar-return', 'full-scalar-return', returned, True, True, False, False),
        ('full-later-return', 'full-scalar-return', returned.replace('return first;', 'return second;'), True, False, False, False),
    ]
    for name, family, code, expected_before, expected, shared, atomic in cases:
        work = out / name
        work.mkdir(exist_ok=True)
        source, frontend, bitcode = (work / ('source' + suffix) for suffix in ('.c', '.frontend.bc', '.bc'))
        source.write_text(code)
        run(name+'-compile', ['clang-18', '-O1', '-g', '-fno-discard-value-names', '-Xclang',
                             '-disable-llvm-passes', '-emit-llvm', '-c', source, '-o', frontend])
        run(name+'-promote', ['opt-18', '-passes=sroa,mem2reg,simplifycfg', frontend, '-o', bitcode])
        if atomic:
            text = run(name+'-disassemble', ['llvm-dis-18', bitcode, '-o', '-'])
            text, count = re.subn(r'load volatile ptr, ptr (%[-a-zA-Z0-9._]+), align ([0-9]+)',
                                  r'load atomic volatile ptr, ptr \1 acquire, align \2', text)
            assert count == 2
            bitcode = work/'atomic.ll'
            bitcode.write_text(text)
        pair = {}
        for side, reader in [('before', args.before_reader), ('after', args.reader)]:
            path = work/(side+'.json')
            run(name+'-'+side, [reader.resolve(), '--input', bitcode, '--function', 'entry',
                               *(['--shared-state'] if shared else []), '--output', path])
            pair[side] = json.loads(path.read_text())
            assert pair[side]['complete'], (name, side, pair[side]['unresolved'])
        assert without_read_identities(pair['before']) == without_read_identities(pair['after']), name
        for definition in pair['after']['definitions'].values():
            reads = [e['id'] for block in definition['blocks'] for e in block['events'] if e['kind']=='read']
            assert reads == ['r'+str(i) for i in range(len(reads))], (name, reads)
        reports[name] = pair
        for side, verdict in [('before', expected_before), ('after', expected)]:
            old, new = reports[family][side], pair[side]
            result = compare(old, new)
            host_path = args.host if shared else args.full_host
            host = json.loads(run(name+'-'+side+'-host', [host_path.resolve()], json.dumps(dict(old=old,new=new))))
            assert result['allowed'] == host['allowed'] == verdict, (name, side, result, host)
            assert compare(new, new)['allowed']
            if expected_before and not expected:
                assert reports[family]['before'] == pair['before'], name
                if side == 'after':
                    assert any('load(r' in json.dumps(d) for d in result['differences']), name
        rows.append(dict(case=name, passed=1, before_allowed=int(expected_before), allowed=int(expected),
                         complete=1, reason=result['reason'], kvm_runs=0))
    with (out/'controls.csv').open('w') as stream:
        table = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
        table.writeheader()
        table.writerows(rows)
    print(json.dumps(dict(controls=len(rows), formerly_accepted_rewirings=sum(r['before_allowed'] and not r['allowed'] for r in rows), kvm_runs=0)))


if __name__ == '__main__':
    main()
