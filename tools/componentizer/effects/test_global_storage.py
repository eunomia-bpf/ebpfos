#!/usr/bin/env python3
"""Bind source constant data, including transitive globals, in RT contracts."""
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
from tools.componentizer.effects.report import without_range_proofs

SOURCE = '''struct state {unsigned long value;};
static const unsigned long limit=3;
__attribute__((noinline)) static unsigned long fetch(const unsigned long *p){return *p;}
int entry(struct state *s){s->value=fetch(&limit);return 1;}
'''
TABLE = SOURCE.replace('static const unsigned long limit=3;', '''static const unsigned long limit=3, other=5;
static const unsigned long *const table[2]={&limit,&other};''').replace('fetch(&limit)', 'fetch(table[0])')
MUTABLE = '''struct state {unsigned long value;};
static volatile unsigned long counter=3;
int entry(struct state *s){s->value=counter;return 1;}
'''
CYCLE = '''struct state {unsigned long value;};
struct node {const struct node *next;unsigned long value;};
static const struct node node={&node,3};
int entry(struct state *s){s->value=node.next->value;return 1;}
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('reader', 'before-reader', 'host', 'full-host', 'out'):
        parser.add_argument('--'+name, type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    commands, rows, reports, inputs = [], [], {}, {}

    def run(label, argv, data=None):
        argv = list(map(str, argv))
        result = subprocess.run(argv, input=data, capture_output=True, text=True)
        commands.append(dict(label=label, argv=argv, rc=result.returncode,
                             stdout=result.stdout, stderr=result.stderr))
        (out/'commands.json.gz').write_bytes(gzip.compress(json.dumps(commands).encode()))
        result.check_returncode()
        return result.stdout

    # name, original family, C source or IR mutation, previous verdict,
    # corrected verdict, corrected completeness, shared-state
    cases = [
        ('original', 'original', SOURCE, True, True, True, True),
        ('unchanged', 'original', SOURCE, True, True, True, True),
        ('source-location', 'original', '\n/* moved */\n'+SOURCE, True, True, True, True),
        ('return-only', 'original', SOURCE.replace('return 1;', 'return 7;'), True, True, True, True),
        ('unread-constant', 'original', SOURCE+'static const unsigned long unused __attribute__((used))=4096;\n', True, True, True, True),
        ('constant-value', 'original', SOURCE.replace('limit=3', 'limit=4096'), True, False, True, True),
        ('constant-alignment', 'original', 'alignment', True, False, True, True),
        ('constant-became-mutable', 'original', 'mutable', True, False, True, True),
        ('constant-physical-type', 'original', 'physical-type', True, False, True, True),
        ('partial-global-fragment', 'original', 'fragment', True, False, False, True),
        ('partial-global-offset', 'original', 'offset', True, False, False, True),
        ('table', 'table', TABLE, True, True, True, True),
        ('table-leaf-value', 'table', TABLE.replace('limit=3', 'limit=4096'), True, False, True, True),
        ('table-other-leaf', 'table', TABLE.replace('other=5', 'other=4096'), True, False, True, True),
        ('table-order', 'table', TABLE.replace('{&limit,&other}', '{&other,&limit}'), True, False, True, True),
        ('table-offset', 'table', TABLE.replace('table[0]', 'table[1]'), False, False, True, True),
        ('table-undefined', 'table', 'undefined', True, False, False, True),
        ('mutable-table', 'mutable-table', TABLE.replace('const unsigned long limit', 'unsigned long limit'), True, True, True, True),
        ('mutable-table-initializer', 'mutable-table', TABLE.replace('const unsigned long limit', 'unsigned long limit').replace('limit=3', 'limit=4096'), True, True, True, True),
        ('mutable', 'mutable', MUTABLE, True, True, True, True),
        ('mutable-initializer', 'mutable', MUTABLE.replace('counter=3', 'counter=4096'), True, True, True, True),
        ('mutable-current-value', 'mutable', MUTABLE.replace('=counter;', '=counter+1;'), False, False, True, True),
        ('volatile-constant', 'volatile-constant', MUTABLE.replace('volatile', 'const volatile'), True, True, True, True),
        ('volatile-constant-value', 'volatile-constant', MUTABLE.replace('volatile', 'const volatile').replace('counter=3', 'counter=4096'), True, False, True, True),
        ('volatile-address-space', 'volatile-constant', 'address-space', True, False, True, True),
        ('cycle', 'cycle', CYCLE, True, True, True, True),
        ('cycle-value', 'cycle', CYCLE.replace('{&node,3}', '{&node,4096}'), False, False, True, True),
        ('full-original', 'full-original', SOURCE, True, True, True, False),
        ('full-constant-value', 'full-original', SOURCE.replace('limit=3', 'limit=4096'), True, False, True, False),
    ]
    for name, family, code, previous, expected, complete, shared in cases:
        work = out/name
        work.mkdir(exist_ok=True)
        path = work/'source.bc'
        if code.startswith(('struct ', '\n')):
            source = work/'source.c'
            source.write_text(code)
            run(name+'-compile', ['clang-18', '-O1', '-g', '-fno-discard-value-names', '-Xclang',
                                 '-disable-llvm-passes', '-emit-llvm', '-c', source, '-o', work/'frontend.bc'])
            run(name+'-promote', ['opt-18', '-passes=sroa,mem2reg,simplifycfg', work/'frontend.bc', '-o', path])
        else:
            text = run(name+'-disassemble', ['llvm-dis-18', inputs[family], '-o', '-'])
            if code == 'alignment':
                text, count = re.subn(r'(@limit = .*), align 8', r'\1, align 16', text)
            elif code == 'mutable':
                text, count = re.subn(r'(@limit = .*?)constant i64', r'\1global i64', text)
            elif code == 'physical-type':
                text, count = re.subn(r'(@limit = .*?constant )i64 3', r'\1[2 x i32] [i32 3, i32 0]', text)
            elif code in ('fragment', 'offset'):
                expression = 'DW_OP_LLVM_fragment, 0, 32' if code == 'fragment' else 'DW_OP_plus_uconst, 8'
                text, count = re.subn(r'(!DIGlobalVariableExpression\(var: !\d+, expr: !DIExpression)\(\)',
                                      r'\1('+expression+')', text)
            elif code == 'undefined':
                text, count = re.subn(r'(@other = .*?constant i64 )5', r'\1undef', text)
            elif code == 'address-space':
                text, count = re.subn(r'(@counter = internal )', r'\1addrspace(1) ', text)
                text = text.replace('ptr @counter', 'ptr addrspace(1) @counter')
            else:
                raise AssertionError(code)
            assert count, (name, code)
            path = work/'source.ll'
            path.write_text(text)
            run(name+'-verify', ['opt-18', '-passes=verify', path, '-disable-output'])
        inputs[name] = path
        pair = {}
        for side, reader in [('before', args.before_reader), ('after', args.reader)]:
            target = work/(side+'.json')
            run(name+'-'+side, [reader.resolve(), '--input', path, '--function', 'entry',
                               *(['--shared-state'] if shared else []), '--output', target])
            pair[side] = json.loads(target.read_text())
        assert pair['before']['complete'], (name, pair['before']['unresolved'])
        assert pair['after']['complete'] == complete, (name, pair['after']['unresolved'])
        assert without_range_proofs(pair['before']['definitions']) == without_range_proofs(pair['after']['definitions']), name
        reports[name] = pair
        for side, allowed in [('before', previous), ('after', expected)]:
            old, new = reports[family][side], pair[side]
            result = compare(old, new)
            host = args.host if shared else args.full_host
            actual = json.loads(run(name+'-'+side+'-host', [host.resolve()], json.dumps(dict(old=old, new=new))))
            assert result['allowed'] == actual['allowed'] == allowed, (name, side, result, actual)
            own = compare(new, new)
            own_host = json.loads(run(name+'-'+side+'-self-host', [host.resolve()], json.dumps(dict(old=new, new=new))))
            assert own['allowed'] == own_host['allowed'] == new['complete'], (name, side)
        if family in ('original', 'table') and complete:
            globals = pair['after']['global_storage']
            assert 'limit' in globals, name
            assert globals['limit']['constant'] == (name != 'constant-became-mutable'), name
            if family == 'table':
                assert {'limit', 'other', 'table'} == set(globals), name
        rows.append(dict(case=name, passed=1, before_allowed=int(previous), allowed=int(expected),
                         complete=int(complete), reason=result['reason'], kvm_runs=0))
    # RT must compare the candidate with every resident version, including
    # a version whose constant data differs from the selected original.
    for name, resident_name, expected in [('resident-same', 'original', True),
                                           ('resident-constant-value', 'constant-value', False)]:
        for side, allowed in [('before', True), ('after', expected)]:
            old = reports['original'][side]
            resident = reports[resident_name][side]
            tool = all(compare(version, old)['allowed'] for version in (old, resident))
            actual = json.loads(run(name+'-'+side+'-host', [args.host.resolve()],
                json.dumps(dict(old=old, new=old, resident=[resident]))))
            assert tool == actual['allowed'] == allowed and actual['compared'] == 2, (name, side, actual)
        rows.append(dict(case=name, passed=1, before_allowed=1, allowed=int(expected),
                         complete=1, reason=actual['reason'], kvm_runs=0))
    with (out/'controls.csv').open('w') as stream:
        table = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
        table.writeheader();table.writerows(rows)
    print(json.dumps(dict(controls=len(rows), formerly_accepted_changes_refused=sum(
        r['before_allowed'] and not r['allowed'] for r in rows), kvm_runs=0)))


if __name__ == '__main__':
    main()
