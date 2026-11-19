#!/usr/bin/env python3
"""Source-derived write containment and the real RT host preflight agree."""
import argparse
import copy
import csv
from functools import partial
import json
from pathlib import Path
import shlex
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from verifier.tools.componentizer.effects.contract import compare as compare_contract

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


def configuration_controls(out):
    """Check this standalone interface without running a compiler or proof tool."""
    from types import SimpleNamespace
    from unittest.mock import patch
    from verifier.tools.componentizer.effects import contract, scalar, history, replay
    from verifier.runtime.link import compatibility, compatibility_batch

    selected = out/'selected cache'
    binary = out/'record-only-checker'
    verdict = dict(allowed=True, reason='source_effects_equal', differences=[])
    records = []
    contract.checker.cache_clear()
    try:
        with patch.object(contract, 'compiler_dependencies', return_value=[]), \
             patch.object(contract.subprocess, 'run') as compile_, \
             patch.object(contract.os, 'replace') as install:
            result = contract.checker(selected)
        assert result == selected/'contract/contract'
        assert Path(compile_.call_args.args[0][-1]).parent == result.parent
        assert install.call_args.args[1] == result
        records.append('explicit cache build path; compiler/install intercepted')
    finally:
        contract.checker.cache_clear()
    for root in (None, selected):
        with patch.object(contract, 'checker', return_value=binary) as locate, \
             patch.object(contract.subprocess, 'run', return_value=SimpleNamespace(stdout=json.dumps(verdict))) as run:
            assert contract.compare({}, {}, cache_root=root) == verdict
            locate.assert_called_once_with(*([] if root is None else [root]))
            assert run.call_args.args[0] == [str(binary)]
        records.append('compare default' if root is None else 'compare explicit cache')
    with patch.object(contract, 'checker') as locate, \
         patch.object(contract.subprocess, 'run', return_value=SimpleNamespace(stdout=json.dumps(verdict))):
        assert contract.compare({}, {}, binary=binary, cache_root=selected) == verdict
        locate.assert_not_called()
    records.append('explicit checker bypasses cache build')
    old, new = out/'old.json', out/'new.json'
    old.write_text('{}')
    new.write_text('{}')
    with patch.object(contract, 'compare', return_value=verdict) as compare:
        contract.main(['--old', str(old), '--new', str(new), '--cache-root', str(selected)])
    assert compare.call_args.kwargs['cache_root'] == selected
    records.append('contract command cache argument')
    output = out/'record-only.lean'
    with patch.object(scalar, 'checker', return_value=binary) as locate, \
         patch.object(scalar.subprocess, 'check_output', return_value=b'configuration fixture\n'), \
         patch.object(scalar.subprocess, 'run'):
        scalar.certify(old, new, 'entry', 'Fixture', out, output, cache_root=selected)
    locate.assert_called_once_with(selected)
    records.append('scalar certificate cache; checker/Lean intercepted')
    arguments = ['scalar', '--ir', str(old), '--object', str(new), '--function', 'entry',
                 '--namespace', 'Fixture', '--project', str(out), '--output', str(output),
                 '--cache-root', str(selected)]
    with patch.object(sys, 'argv', arguments), patch.object(scalar, 'certify') as certify:
        scalar.main()
    assert certify.call_args.kwargs['cache_root'] == selected
    records.append('scalar command cache argument')

    class Bound(Exception):
        pass
    def binding(function, **options):
        assert options == dict(cache_root=selected)
        raise Bound
    for module, arguments in (
        (history, [argument for name in ('config', 'reader', 'host', 'source-command', 'kernel-build', 'out')
                   for argument in ('--'+name, str(out/name))]),
        (replay, [argument for name in ('config', 'reader', 'host', 'out')
                  for argument in ('--'+name, str(out/name))])):
        with patch.object(module, 'partial', side_effect=binding):
            try:
                module.main([*arguments, '--cache-root', str(selected)])
            except Bound:
                records.append(module.__name__+' binds cache before work')
            else:
                raise AssertionError('cache binding not reached')

    source = dict(ir='record-only.bc', function='entry')
    plan = dict(format=1, functions=['entry'], members=[dict(function='entry', old=[source], new=source)])
    plan_path = out/'plan.json'
    plan_path.write_text(json.dumps(plan))
    with patch.object(compatibility, 'compare_contract', return_value=verdict) as compare, \
         patch.object(compatibility_batch.SourceBatches, 'derive', return_value={}):
        with patch.object(sys, 'argv', ['compatibility', '--plan', str(plan_path), '--reader', str(binary),
                                     '--out', str(out/'batch-records'), '--cache-root', str(selected)]):
            compatibility.main()
        assert compare.call_args.kwargs['cache_root'] == selected
    records.append('standalone plan command and batch comparison cache')

    summary = dict(configuration_controls=len(records), controls=records,
                   compiler_runs=0, comparison_runs=0, lean_runs=0, kvm_runs=0)
    (out/'configuration-controls.json').write_text(json.dumps(summary, indent=2)+'\n')
    print(json.dumps(summary))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--reader', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--cache-root', type=Path)
    parser.add_argument('--configuration-only', action='store_true',
                        help='exercise host argument handoffs with compiler/comparison execution intercepted')
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    if args.configuration_only:
        configuration_controls(out)
        return
    compare = partial(compare_contract, cache_root=args.cache_root)
    cache_arguments = ['--cache-root', str(args.cache_root)] if args.cache_root is not None else []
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
    run('host-build', ['clang++-18', '-O2', ROOT / 'verifier/tools/componentizer/effects/test_contract_host.cpp', *flags, '-std=c++17', '-fexceptions', '-o', host])
    def source(name, code, shared=True, promote=False):
        path = out / (name + '.c')
        path.write_text(code)
        run(name + '-compile', ['clang-18', '-O1', '-g', '-fno-inline', '-fno-discard-value-names', *(['-Xclang', '-disable-llvm-passes'] if promote else []), '-emit-llvm', '-c', path, '-o', out / (name + '.bc')])
        if promote:
            passes = promote if isinstance(promote, str) else 'sroa,mem2reg,simplifycfg'
            run(name + '-promote', ['opt-18', '-passes=' + passes, out / (name + '.bc'), '-o', out / (name + '.bc')])
        run(name + '-read', [args.reader.resolve(), '--input', out / (name + '.bc'), '--function', 'entry', *(['--shared-state'] if shared else []), '--output', out / (name + '.json')])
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
                         extension_used=int(verdict.get('extension_used', False)), compared=actual['compared'], kvm_runs=0,
                         guarded_update=int(verdict.get('guarded_update', False))))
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
    (out / 'export-extensions.json').write_text(json.dumps({'entry': dict(format=1, write_ranges=[dict(path='/instructions/3/effect/0', bits=64, minimum='0', maximum='15')])}))
    for name, candidate, declaration, expected in [
        ('contract-cli-narrow', 'narrow', False, True),
        ('contract-cli-wide-refused', 'wide', False, False),
        ('contract-cli-extension', 'wide', True, True),
    ]:
        argv = [sys.executable, '-c', 'from verifier.tools.componentizer.effects.contract import main;main()', *cache_arguments, '--old', out / 'old.json',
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
        argv = [sys.executable, '-c', 'from verifier.runtime.link.compatibility import main;main()', *cache_arguments, '--old', out / 'old.bc',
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
            assert result['functions'][0].get('extension_used', False) == declaration
        else:
            assert result['functions'][0]['allowed'] is False and result['functions'][1]['allowed'] is True
        rows.append(dict(case=name, expected=int(expected), tool=int(result['allowed']), host='',
                         checked_write_ranges=sum(r.get('checked_write_ranges', 0) for r in result['functions']),
                         extension_used=int(any(r.get('extension_used') for r in result['functions'])),
                         compared=result['compared_versions'], kvm_runs=0))
    # Empty shared-state effects may survive a changed arithmetic algorithm.
    # This deliberately says nothing about termination or correct results.
    pure_header = 'struct state {unsigned long value;}; '
    pure_signature = 'unsigned long entry(struct state *p,unsigned long x)'
    pure_body = '{unsigned long y=0;while(x>1){x>>=1;y+=x;}return y;}'
    pure_code = pure_header + pure_signature + pure_body
    pure = source('pure-loop', pure_code, promote=True)
    assert pure['complete'] and pure['definitions']['$entry']['effect_free_integer_entry']
    for name, body in {
        'pure-loop-return': pure_body.replace('return y;', 'return y+7;'),
        'pure-loop-condition': pure_body.replace('x>1', 'x>2'),
        'pure-loop-removed': '{return x+3;}',
        'pure-switch': '{switch(x){case 1:return 3;case 7:return 9;default:return x;}}',
    }.items():
        candidate = source(name, pure_header + pure_signature + body, promote=True)
        assert candidate['definitions']['$entry']['effect_free_integer_entry']
        check(name, candidate, True, original=pure)
    for name, body in {
        'pure-new-write': '{p->value=x;return x;}',
        'pure-new-read': '{return p->value+x;}',
        'pure-volatile-read': '{return *(volatile unsigned long *)&p->value;}',
        'pure-new-atomic': '{__atomic_store_n(&p->value,x,3);return x;}',
        'pure-new-fence': '{__atomic_thread_fence(5);return x;}',
        'pure-new-call': '{extern void opaque(void);opaque();return x;}',
        'pure-new-assembly': '{asm volatile("" ::: "memory");return x;}',
        'pure-assume': '{__builtin_assume(x!=0);return x;}',
        'pure-pointer-conversion': '{return (unsigned long)p;}',
        'pure-float-conversion': '{return (double)x;}',
    }.items():
        candidate = source(name, pure_header + pure_signature + body, promote=True)
        assert not candidate['definitions']['$entry'].get('effect_free_integer_entry')
        check(name, candidate, False, original=pure)
    helper = pure_header + '__attribute__((noinline)) static unsigned long helper(unsigned long x){return x+1;} ' + pure_signature + '{p->value=helper(x)&7;return 0;}'
    helper_old = source('pure-helper-old', helper, promote=True)
    helper_new = source('pure-helper-new', helper.replace('return x+1;', 'return x+2;'), promote=True)
    assert helper_old['complete'] and helper_new['complete']
    assert not helper_new['definitions']['helper'].get('effect_free_integer_entry')
    check('pure-helper-result-remains-exact', helper_new, False, original=helper_old)
    branch = pure_header + pure_signature + '{if(x) p->value=3;return 0;}'
    branch_old = source('effectful-branch-old', branch, promote=True)
    branch_new = source('effectful-branch-new', branch.replace('if(x)', 'if(x<2)'), promote=True)
    assert branch_old['complete'] and branch_new['complete']
    check('effectful-branch-remains-exact', branch_new, False, original=branch_old)
    complete_old = source('pure-complete-old', pure_code, shared=False)
    complete_new = source('pure-complete-new', pure_header + pure_signature + '{return x+3;}', shared=False)
    check('complete-source-loop-remains-exact', complete_new, False, original=complete_old)
    # Retain scalar recurrence equations and their incoming CFG edges. This
    # makes an unchanged effectful loop comparable; it proves no loop bound.
    loop_code = '''struct state {unsigned long value, other;};
void entry(struct state *p,unsigned long n) {
 unsigned long y=1;
 for(unsigned long i=0;i<n;++i) { y=y*3+1; p->value=y&7; }
}'''
    loop_old = source('scalar-loop-old', loop_code, promote=True)
    assert loop_old['complete'], loop_old['unresolved']
    merges = [event for block in loop_old['definitions']['$entry']['blocks']
              for event in block['events'] if event['kind'] == 'scalar_merge']
    assert len(merges) == 2 and all(len(event['incoming']) == 2 for event in merges), merges
    check('scalar-loop-equal', loop_old, True, original=loop_old)
    for name, code, expected in [
        ('scalar-loop-narrow', loop_code.replace('y&7', 'y&3'), True),
        ('scalar-loop-widen', loop_code.replace('y&7', 'y&15'), False),
        ('scalar-loop-initial', loop_code.replace('y=1', 'y=2'), False),
        ('scalar-loop-recurrence', loop_code.replace('y*3+1', 'y*5+1'), False),
        ('scalar-loop-count', loop_code.replace('i<n', 'i<=n'), False),
        ('scalar-loop-stride', loop_code.replace('++i', 'i+=2'), False),
        ('scalar-loop-destination', loop_code.replace('p->value=', 'p->other='), False),
        ('scalar-loop-write-removed', loop_code.replace('p->value=y&7;', ''), False),
        ('scalar-loop-undefined', loop_code.replace('y=1', 'y'), False),
    ]:
        candidate = source(name, code, promote=True)
        check(name, candidate, expected, original=loop_old)
    merge_code = '''struct state {unsigned long value;};
void entry(struct state *p,unsigned long x,unsigned long y) {
 unsigned long z;
 if(x) z=y+1; else z=y+2;
 p->value=z&7;
}'''
    merge_old = source('scalar-merge-old', merge_code, promote='sroa,mem2reg')
    assert merge_old['complete'], merge_old['unresolved']
    assert any(event['kind'] == 'scalar_merge' for block in merge_old['definitions']['$entry']['blocks']
               for event in block['events'])
    check('scalar-merge-equal', merge_old, True, original=merge_old)
    for name, code in [
        ('scalar-merge-arms', merge_code.replace('z=y+1; else z=y+2', 'z=y+2; else z=y+1')),
        ('scalar-merge-condition', merge_code.replace('if(x)', 'if(x==2)')),
        ('scalar-merge-new-read', merge_code.replace('z=y+1', 'z=p->value+1')),
    ]:
        check(name, source(name, code, promote='sroa,mem2reg'), False, original=merge_old)
    pointer_loop = '''struct state {unsigned long value; struct state *next;};
void entry(struct state *p,unsigned long n) {
 for(unsigned long i=0;i<n;++i) { p->value=1; p=p->next; }
}'''
    pointer_report = source('pointer-loop-unknown', pointer_loop, promote=True)
    assert pointer_report['complete'] and pointer_report.get('source_pointer_storage')
    # Source effects alone prove neither loop termination nor pointer lifetime.
    check('pointer-loop-source-only', pointer_report, True, original=pointer_report)
    guard_code = '''struct state {unsigned long value, other;};
int entry(struct state *p,struct state *q,unsigned long x) {
 p->value=x&7; p->other=3; return 0;
}'''
    guard_old = source('guard-old', guard_code, promote=True)
    guard_prefix = guard_code.replace(' p->value=', ' if(!x) return -1;\n p->value=', 1)
    guard_extension = dict(format=1, write_ranges=[dict(path='/definitions/$entry/blocks/0/events/0',
                                                       bits=64, minimum='0', maximum='15')])
    for name, code, expected, declaration in [
        ('guard-complete-update', guard_prefix, True, None),
        ('guard-narrow-update', guard_prefix.replace('x&7', 'x&3'), True, None),
        ('guard-null-before-update', guard_prefix.replace('if(!x)', 'if(!p)'), True, None),
        ('guard-two-before-update', guard_prefix.replace('if(!x) return -1;', 'if(!x) return -1; if(x>20) return -2;'), True, None),
        ('guard-wider-refused', guard_prefix.replace('x&7', 'x&15'), False, None),
        ('guard-wider-declared', guard_prefix.replace('x&7', 'x&15'), True, guard_extension),
        ('guard-different-field', guard_prefix.replace('p->value=', 'q->value='), False, guard_extension),
        ('guard-missing-write', guard_prefix.replace('p->other=3;', ''), False, None),
        ('guard-new-write', guard_prefix.replace('p->other=3;', 'p->other=3; q->other=1;'), False, None),
        ('guard-reordered-writes', guard_prefix.replace('p->value=x&7; p->other=3;', 'p->other=3; p->value=x&7;'), False, None),
        ('guard-partial-update', guard_code.replace('p->other=3;', 'if(!x) return -1; p->other=3;'), False, None),
        ('guard-field-read', guard_prefix.replace('if(!x)', 'if(p->other)'), False, None),
        ('guard-new-volatile', guard_prefix.replace('p->value=x&7;', '*(volatile unsigned long *)&p->value=x&7;'), False, None),
        ('guard-new-atomic', guard_prefix.replace('p->value=x&7;', '__atomic_store_n(&p->value,x&7,3);'), False, None),
        ('guard-loop', guard_prefix.replace('p->value=x&7;', 'while(x) {p->value=x&7; --x;}'), False, None),
        ('guard-new-call', guard_prefix.replace('p->value=x&7;', 'extern void opaque(void); opaque(); p->value=x&7;'), False, None),
    ]:
        candidate = source(name, code, promote=True)
        check(name, candidate, expected, declaration, original=guard_old)
        if expected:
            assert compare(guard_old, candidate, declaration).get('guarded_update'), name
    guarded = reports['guard-complete-update']
    check('guard-all-resident-versions', guarded, False, resident=[reports['guard-narrow-update']], original=guard_old)
    check('guard-keeps-complete-source-strict', source('guard-complete-new', guard_prefix, shared=False, promote=True),
          False, original=source('guard-complete-old', guard_code, shared=False, promote=True))
    for name, instruction in [('atomic', '__atomic_store_n(&p->value,x&7,3);'),
                               ('volatile', '*(volatile unsigned long *)&p->value=x&7;')]:
        code = guard_code.replace('p->value=x&7;', instruction)
        original = source('guard-' + name + '-old', code, promote=True)
        candidate = source('guard-' + name + '-new', code.replace(' '+instruction, ' if(!x) return -1; '+instruction), promote=True)
        check('guard-never-skips-' + name, candidate, False, original=original)
    for name, expected in [('guard-complete-update', True), ('guard-partial-update', False)]:
        destination = out / (name + '-runtime')
        run(name + '-runtime', [sys.executable, '-c', 'from verifier.runtime.link.compatibility import main;main()', *cache_arguments, '--old', out / 'guard-old.bc',
            '--new', out / (name + '.bc'), '--reader', args.reader.resolve(), '--shared-state', '--complete-effects', '--function', 'entry',
            '--out', destination], expected_rc=0 if expected else 1)
        receipt = json.loads((destination / 'comparison.json').read_text())
        assert receipt['allowed'] == expected
        rows.append(dict(case=name+'-runtime', expected=int(expected), tool=int(receipt['allowed']), host='',
                         checked_write_ranges=0, extension_used=0, compared=1, kvm_runs=0))
    with (out / 'controls.csv').open('w') as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    print(json.dumps(dict(controls=len(rows), host_checks=sum(r['host'] != '' for r in rows), kvm_runs=0)))


if __name__ == '__main__':
    main()
