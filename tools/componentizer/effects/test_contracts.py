#!/usr/bin/env python3
"""Source-derived write containment and the real RT host preflight agree."""
import argparse
import copy
import csv
import json
from pathlib import Path
import shlex
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from tools.componentizer.effects.contract import compare

SOURCE = '''
struct state { unsigned long value, other; unsigned lock, other_lock; };
__attribute__((noinline)) static void acquire(unsigned *p) { __atomic_store_n(p,1,3); }
__attribute__((noinline)) static void release(unsigned *p) { __atomic_store_n(p,0,3); }
void entry(struct state *p,struct state *q,unsigned long x) {
 acquire(&p->lock);
 p->value=x&7;
 release(&p->lock);
}
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--reader', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    commands, reports, rows = [], {}, []
    def run(label, argv, data=None, expected_rc=0):
        argv = list(map(str, argv))
        p = subprocess.run(argv, input=data, capture_output=True, text=True)
        commands.append(dict(label=label, argv=argv, rc=p.returncode, stdout=p.stdout, stderr=p.stderr))
        (out / 'commands.json').write_text(json.dumps(commands, indent=2))
        assert p.returncode == expected_rc, (label, p.returncode, p.stderr)
        return p.stdout
    flags = shlex.split(subprocess.check_output(['llvm-config-18', '--cxxflags', '--ldflags', '--system-libs', '--libs', 'support'], text=True))
    host = out / 'host-check'
    run('host-build', ['clang++-18', '-O2', ROOT / 'tools/componentizer/effects/test_contract_host.cpp', *flags, '-std=c++17', '-fexceptions', '-o', host])
    def source(name, code):
        path = out / (name + '.c')
        path.write_text(code)
        run(name + '-compile', ['clang-18', '-O1', '-g', '-fno-inline', '-fno-discard-value-names', '-emit-llvm', '-c', path, '-o', out / (name + '.bc')])
        run(name + '-read', [args.reader.resolve(), '--input', out / (name + '.bc'), '--function', 'entry', '--shared-state', '--output', out / (name + '.json')])
        reports[name] = json.loads((out / (name + '.json')).read_text())
        return reports[name]
    old = source('old', SOURCE)
    assert old['complete'], old
    event_path = '/definitions/$entry/blocks/0/events/1'
    assert old['definitions']['$entry']['blocks'][0]['events'][1]['value_range']['maximum'] == '7'
    extension = dict(format=1, write_ranges=[dict(path=event_path, bits=64, minimum='0', maximum='15')])
    def check(name, candidate, expected, declaration=None, resident=None, original=None):
        before = old if original is None else original
        verdict = compare(before, candidate, declaration)
        payload = dict(old=before, new=candidate, extensions=declaration, resident=resident or [])
        actual = json.loads(run(name + '-host', [host], json.dumps(payload)))
        if resident:
            expected_tool = all(compare(version, candidate, declaration)['allowed'] for version in [before, *resident])
        else:
            expected_tool = verdict['allowed']
        assert expected_tool == expected == actual['allowed'], (name, verdict, actual)
        (out / (name + '-comparison.json')).write_text(json.dumps(dict(tool=verdict, host=actual), indent=2))
        rows.append(dict(case=name, expected=int(expected), tool=int(expected_tool), host=int(actual['allowed']),
                         checked_write_ranges=verdict.get('checked_write_ranges', 0),
                         extension_used=int(verdict.get('extension_used', False)), compared=actual['compared'], kvm_runs=0))
    check('equal', old, True)
    narrow = source('narrow', SOURCE.replace('x&7', 'x&3'))
    check('narrow', narrow, True)
    constant = source('constant', SOURCE.replace('x&7', '3'))
    check('constant', constant, True)
    wide = source('wide', SOURCE.replace('x&7', 'x&15'))
    check('wide-refused', wide, False)
    check('wide-declared', wide, True, extension)
    for name, declaration in {
        'wrong-store-extension': dict(format=1, write_ranges=[dict(path=event_path + '0', bits=64, minimum='0', maximum='15')]),
        'short-extension': dict(format=1, write_ranges=[dict(path=event_path, bits=64, minimum='0', maximum='8')]),
        'wrong-width-extension': dict(format=1, write_ranges=[dict(path=event_path, bits=32, minimum='0', maximum='15')]),
        'invalid-extension': dict(format=2, write_ranges=[]),
        'duplicate-extension': dict(format=1, write_ranges=extension['write_ranges'] * 2),
    }.items():
        check(name, wide, False, declaration)
    variants = {
        'different-field': SOURCE.replace('p->value=x&7', 'p->other=x&3'),
        'different-object': SOURCE.replace('p->value=x&7', 'q->value=x&3'),
        'different-lock': SOURCE.replace('&p->lock', '&p->other_lock').replace('x&7', 'x&3'),
        'lock-removed': SOURCE.replace(' acquire(&p->lock);', '').replace(' release(&p->lock);', '').replace('x&7', 'x&3'),
        'write-outside-lock': SOURCE.replace(' acquire(&p->lock);\n p->value=x&7;', ' p->value=x&3;\n acquire(&p->lock);'),
        'new-write': SOURCE.replace('p->value=x&7;', 'p->value=x&3; q->other=1;'),
        'conditional-write': SOURCE.replace('p->value=x&7;', 'if(x) p->value=x&3;'),
        'unknown-call': SOURCE.replace('p->value=x&7;', 'extern void opaque(void); opaque(); p->value=x&3;'),
        'atomic-store': SOURCE.replace('p->value=x&7;', '__atomic_store_n(&p->value,x&3,3);'),
        'atomic-add': SOURCE.replace('p->value=x&7;', '__atomic_fetch_add(&p->value,x&3,0);'),
        'assumption': SOURCE.replace('p->value=x&7;', '__builtin_assume(x<8);p->value=x;'),
        'negative-value': SOURCE.replace('p->value=x&7;', 'p->value=-1;'),
    }
    for name, code in variants.items():
        check(name, source(name, code), False, extension)
    check('all-resident-versions', old, False, resident=[narrow])
    check('narrow-all-residents', narrow, False, resident=[constant])
    check('constant-all-residents', constant, True, resident=[narrow])
    check('extension-all-residents', wide, True, extension, resident=[narrow])
    unknown = copy.deepcopy(old)
    unknown['complete'] = False
    unknown['unresolved'] = ['unresolved_external:opaque']
    check('extension-never-waives-unknown', unknown, False, extension)
    forged_atomic = copy.deepcopy(narrow)
    forged_atomic['definitions']['$entry']['blocks'][0]['events'][1]['order'] = '5:scope=system'
    check('range-never-waives-atomic-order', forged_atomic, False, extension)
    small = SOURCE.replace('unsigned long value, other', 'unsigned value, other').replace('unsigned long x', 'unsigned x')
    unbounded32 = source('unbounded32', small.replace('x&7', 'x'))
    increment32 = source('increment32', small.replace('x&7', 'x+1'))
    check('word-width-is-not-a-value-invariant', increment32, False, original=unbounded32)
    bounded32 = source('bounded32', small)
    narrow32 = source('narrow32', small.replace('x&7', 'x&3'))
    check('bounded-32-bit-write', narrow32, True, original=bounded32)
    (out / 'extensions.json').write_text(json.dumps(extension))
    (out / 'export-extensions.json').write_text(json.dumps({'entry': extension}))
    for name, candidate, declaration, expected in [
        ('contract-cli-narrow', 'narrow', False, True),
        ('contract-cli-wide-refused', 'wide', False, False),
        ('contract-cli-extension', 'wide', True, True),
    ]:
        argv = [sys.executable, ROOT / 'tools/componentizer/effects/contract.py', '--old', out / 'old.json',
                '--new', out / (candidate + '.json')]
        if declaration:
            argv += ['--extensions', out / 'extensions.json']
        result = json.loads(run(name, argv, expected_rc=0 if expected else 1))
        assert result['allowed'] == expected
        rows.append(dict(case=name, expected=int(expected), tool=int(result['allowed']), host='',
                         checked_write_ranges=result.get('checked_write_ranges', 0),
                         extension_used=int(result.get('extension_used', False)), compared=1, kvm_runs=0))
    for name, declaration, resident, expected in [
        ('runtime-cli-narrow', False, False, True),
        ('runtime-cli-batch-refused', False, False, False),
        ('runtime-cli-extension', True, False, True),
        ('runtime-cli-resident-extension', True, True, True),
    ]:
        candidate = 'narrow' if name == 'runtime-cli-narrow' else 'wide'
        argv = [sys.executable, ROOT / 'tools/rt.py', 'compatibility', '--old', out / 'old.bc',
                '--new', out / (candidate + '.bc'), '--reader', args.reader.resolve(), '--shared-state',
                '--function', 'entry', '--function', 'release', '--out', out / name]
        if declaration:
            argv += ['--extensions', out / 'export-extensions.json']
        if resident:
            argv += ['--old', out / 'narrow.bc']
        run(name, argv, expected_rc=0 if expected else 1)
        result = json.loads((out / name / 'comparison.json').read_text())
        assert result['allowed'] == expected
        if expected:
            assert result['reason'] == ('source_effects_extended' if declaration else 'source_effects_within_contract')
        else:
            assert result['functions'][0]['allowed'] is False and result['functions'][1]['allowed'] is True
        rows.append(dict(case=name, expected=int(expected), tool=int(result['allowed']), host='',
                         checked_write_ranges=sum(r.get('checked_write_ranges', 0) for r in result['functions']),
                         extension_used=int(any(r.get('extension_used') for r in result['functions'])),
                         compared=result['compared_versions'], kvm_runs=0))
    with (out / 'controls.csv').open('w') as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    print(json.dumps(dict(controls=len(rows), host_checks=sum(r['host'] != '' for r in rows), kvm_runs=0)))


if __name__ == '__main__':
    main()
