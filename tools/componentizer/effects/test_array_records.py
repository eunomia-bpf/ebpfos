#!/usr/bin/env python3
"""Constant array cells retain source pointee layouts, not live-pointer facts."""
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

SOURCE = '''struct leaf {unsigned long value, other;};
struct holder {struct leaf *slots[2];};
int entry(struct holder *s,unsigned long n){s->slots[1]->value=n;return 1;}
'''
NESTED = SOURCE.replace('struct leaf *slots[2];', 'struct pair {struct leaf *pointer;unsigned long other;} slots[2];').replace('slots[1]->', 'slots[1].pointer->')
MATRIX = SOURCE.replace('*slots[2]', '*slots[2][3]').replace('slots[1]->', 'slots[1][2]->')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('reader', 'before-reader', 'host', 'out'):
        parser.add_argument('--'+name, type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    commands, reports, inputs, rows = [], {}, {}, []

    def run(label, argv, data=None):
        argv = list(map(str, argv))
        result = subprocess.run(argv, input=data, capture_output=True, text=True)
        commands.append(dict(label=label, argv=argv, rc=result.returncode,
                             stdout=result.stdout, stderr=result.stderr))
        (out/'commands.json.gz').write_bytes(gzip.compress(json.dumps(commands).encode()))
        result.check_returncode()
        return result.stdout

    # name, original family, source/mutation, contained, complete after
    cases = [
        ('original', 'original', SOURCE, True, True),
        ('return-only', 'original', SOURCE.replace('return 1;', 'return 7;'), True, True),
        ('source-location', 'original', '\n/* moved */\n'+SOURCE, True, True),
        ('parameter-name', 'original', SOURCE.replace('*s,', '*h,').replace('s->', 'h->'), True, True),
        ('other-index', 'original', SOURCE.replace('slots[1]->', 'slots[0]->'), False, True),
        ('other-field', 'original', SOURCE.replace('->value=n', '->other=n'), False, True),
        ('other-value', 'original', SOURCE.replace('->value=n', '->value=n+1'), False, True),
        ('other-layout', 'original', SOURCE.replace('value, other', 'other, value'), False, True),
        ('larger-array', 'original', SOURCE.replace('*slots[2]', '*slots[3]'), False, True),
        ('extra-write', 'original', SOURCE.replace('return 1;', 's->slots[1]->other=1;return 1;'), False, True),
        ('volatile', 'original', SOURCE.replace('unsigned long value, other', 'volatile unsigned long value, other'), False, True),
        ('dynamic-index', 'original', SOURCE.replace('slots[1]->', 'slots[n&1]->'), False, True),
        ('outside-array', 'original', SOURCE.replace('slots[1]->', 'slots[2]->'), False, False),
        ('negative-index', 'original', SOURCE.replace('slots[1]->', 'slots[-1]->'), False, False),
        ('partial-cell', 'original', SOURCE.replace('s->slots[1]->value=n', '(*(struct leaf **)((char *)s+4))->value=n'), False, False),
        ('erased-element', 'original', SOURCE.replace('struct leaf *slots', 'void *slots').replace('s->slots[1]->', '((struct leaf *)s->slots[1])->'), False, False),
        ('union-array', 'original', SOURCE.replace('struct holder {struct leaf *slots[2];}', 'struct holder {union {struct leaf *slots[2];unsigned long words[2];};}'), False, False),
        ('loop', 'original', SOURCE.replace('s->slots[1]->value=n;', 'for(unsigned long i=0;i<n;++i)s->slots[1]->value=i;'), False, True),
        ('nested', 'nested', NESTED, True, True),
        ('nested-index', 'nested', NESTED.replace('slots[1].', 'slots[0].'), False, True),
        ('matrix', 'matrix', MATRIX, True, True),
        ('matrix-index', 'matrix', MATRIX.replace('slots[1][2]', 'slots[0][2]'), False, True),
        ('matrix-dimensions', 'matrix', MATRIX.replace('*slots[2][3]', '*slots[3][2]').replace('slots[1][2]', 'slots[2][1]'), False, True),
        ('global', 'global', SOURCE.replace('int entry(', 'struct holder global;\nint entry(').replace('s->slots', 'global.slots'), True, True),
        ('global-index', 'global', SOURCE.replace('int entry(', 'struct holder global;\nint entry(').replace('s->slots[1]', 'global.slots[0]'), False, True),
        ('local', 'local', SOURCE.replace('s->slots[1]->value=n;', 'struct holder local;local.slots[1]=s->slots[0];local.slots[1]->value=n;'), True, True),
        ('bounded', 'bounded', SOURCE.replace('->value=n', '->value=n&7'), True, True),
        ('narrow', 'bounded', SOURCE.replace('->value=n', '->value=n&3'), True, True),
        ('wide', 'bounded', SOURCE.replace('->value=n', '->value=n&15'), False, True),
        ('zero-count', 'original', 'count: 0', False, False),
        ('wrong-count', 'original', 'count: 3', False, False),
        ('unknown-count', 'original', 'count: -1', False, False),
        ('nonzero-lower', 'original', 'count: 2, lowerBound: 1', False, False),
        ('explicit-upper', 'original', 'count: 2, upperBound: 3', False, False),
        ('explicit-stride', 'original', 'count: 2, stride: 128', False, False),
        ('data-location', 'original', 'data-location', False, False),
    ]
    for name, family, code, allowed, complete in cases:
        work = out/name
        work.mkdir(exist_ok=True)
        path = work/'source.bc'
        if code.startswith(('struct ', '\n')):
            source = work/'source.c';source.write_text(code)
            run(name+'-compile', ['clang-18', '-O1', '-g', '-fno-discard-value-names', '-Xclang',
                                 '-disable-llvm-passes', '-emit-llvm', '-c', source, '-o', work/'frontend.bc'])
            run(name+'-promote', ['opt-18', '-passes=mem2reg,simplifycfg', work/'frontend.bc', '-o', path])
        else:
            text = run(name+'-disassemble', ['llvm-dis-18', inputs[family], '-o', '-'])
            if code == 'data-location':
                text, count = re.subn(r'(!DICompositeType\(tag: DW_TAG_array_type,.*?)(\))',
                                      r'\1, dataLocation: !DIExpression(DW_OP_push_object_address)\2', text)
            else:
                text, count = re.subn(r'!DISubrange\(count: 2\)', '!DISubrange('+code+')', text)
            assert count, name
            path = work/'source.ll';path.write_text(text)
            run(name+'-verify', ['opt-18', '-passes=verify', path, '-disable-output'])
        inputs[name] = path
        pair = {}
        for side, reader in [('before', args.before_reader), ('after', args.reader)]:
            target = work/(side+'.json')
            run(name+'-'+side, [reader.resolve(), '--input', path, '--function', 'entry', '--shared-state', '--output', target])
            pair[side] = json.loads(target.read_text())
        before, current = pair['before'], pair['after']
        assert not before['complete'], (name, before['unresolved'])
        assert without_range_proofs(before['definitions']) == without_range_proofs(current['definitions']), (name, 'source graph changed')
        assert current['complete'] == complete, (name, current['unresolved'])
        reports[name] = current
        result = compare(reports[family], current)
        actual = json.loads(run(name+'-host', [args.host.resolve()], json.dumps(dict(old=reports[family], new=current))))
        own = compare(current, current)
        own_host = json.loads(run(name+'-self-host', [args.host.resolve()], json.dumps(dict(old=current, new=current))))
        assert result['allowed'] == actual['allowed'] == allowed, (name, result, actual)
        assert own['allowed'] == own_host['allowed'] == complete, (name, own, own_host)
        if complete:
            assert 'loaded_record_storage' in current or 'source_pointer_storage' in current, name
        rows.append(dict(case=name, before_complete=0, complete=int(complete), allowed=int(allowed),
                         self_allowed=int(complete), reason=result['reason'], kvm_runs=0))
    with (out/'controls.csv').open('w') as stream:
        table = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
        table.writeheader();table.writerows(rows)
    print(json.dumps(dict(controls=len(rows), kvm_runs=0)))


if __name__ == '__main__':
    main()
