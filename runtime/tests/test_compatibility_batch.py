"""Exercise real source containment, complete batches and resident conflicts."""
import argparse
import csv
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from runtime.link.compatibility_batch import SourceBatches


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--reader', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    out = a.out.resolve(); out.mkdir(parents=True, exist_ok=False)
    commands, rows = [], []
    def run(argv, expected=0):
        q = subprocess.run(list(map(str, argv)), capture_output=True, text=True)
        commands.append(dict(argv=list(map(str, argv)), rc=q.returncode, stdout=q.stdout, stderr=q.stderr))
        (out/'commands.json').write_text(json.dumps(commands, indent=2))
        assert q.returncode == expected, (argv, q.returncode, q.stderr)
        return q
    def source(label, function, field='x', mask=7):
        path = out/(label+'.c')
        path.write_text('struct state { unsigned x,y; };\nvoid '+function+
                        '(struct state *p,unsigned v) { p->'+field+'=v&'+str(mask)+'; }\n')
        bc = path.with_suffix('.bc')
        run(['clang-18', '-O1', '-g', '-fno-discard-value-names', '-Xclang', '-disable-llvm-passes', '-emit-llvm', '-c', path, '-o', bc])
        run(['opt-18', '-passes=sroa,mem2reg,simplifycfg', bc, '-o', bc])
        return dict(ir=str(bc), function=function)
    old = source('first-old', 'first')
    narrow = source('first-narrow', 'first', mask=3)
    resident = source('first-resident', 'first', mask=1)
    wide = source('first-wide', 'first', mask=15)
    second = source('second', 'second', field='y')
    bad = source('second-bad', 'second', field='x')
    batches = SourceBatches(a.reader, out/'batches')
    def member(name, before, after):
        return dict(function=name, old=[before], new=after)
    first = member('first', old, narrow)
    other = member('second', second, second)
    def check(label, names, members, expected, reason=None):
        plan = dict(format=1, functions=names, members=members)
        r = batches.check(plan, label=label)
        assert r['allowed'] == expected, (label, r)
        if reason:
            assert any(row['reason']==reason for row in r['functions']), (label, r)
        rows.append(dict(case=label, allowed=int(r['allowed']), expected=int(expected), functions=len(names), kvm_runs=0))
        return r
    check('separate-units', ['first', 'second'], [first, other], True)
    r = check('missing-sibling', ['first', 'second'], [first], False, 'source_pair_unavailable')
    assert r['functions'][0]['allowed']  # A successful member cannot publish a partial fix.
    check('refused-sibling', ['first', 'second'], [first, member('second', second, bad)], False, 'source_effects_differ')
    conflicted = dict(first, old=[old, resident])
    r = check('resident-conflict', ['first'], [conflicted], False, 'source_effects_differ')
    assert [r['allowed'] for r in r['functions'][0]['co_running']] == [True, False]
    check('missing-baseline', ['first'], [dict(first, old=[])], False, 'source_pair_unavailable')
    check('empty-changed-functions', [], [], False)
    check('wrong-source-root', ['first'], [dict(first, new=dict(narrow, function='absent'))], False, 'source_reader_failed')
    extension = dict(format=1, write_ranges=[dict(path='/definitions/$entry/blocks/0/events/0', bits=32, minimum='0', maximum='15')])
    check('declared-range', ['first'], [dict(member('first', old, wide), extensions=extension)], True)
    for label, names, members in [
        ('duplicate-member', ['first'], [first, first]),
        ('extra-member', ['second'], [first]),
        ('duplicate-required-function', ['first', 'first'], [first]),
    ]:
        try:
            check(label, names, members, False)
        except ValueError:
            rows.append(dict(case=label, allowed=0, expected=0, functions=len(names), kvm_runs=0))
        else:
            raise AssertionError(label+' was not rejected')
    plan = out/'cli.json'; plan.write_text(json.dumps(dict(format=1, functions=['first', 'second'], members=[first])))
    run([sys.executable, ROOT/'tools/rt.py', 'compatibility', '--plan', plan, '--reader', a.reader,
         '--out', out/'cli', '--shared-state', '--linux-primitives'], expected=1)
    assert not json.loads((out/'cli/comparison.json').read_text())['allowed']
    rows.append(dict(case='public-plan-cli', allowed=0, expected=0, functions=2, kvm_runs=0))
    run([sys.executable, ROOT/'tools/rt.py', 'compatibility', '--old', old['ir'], '--new', narrow['ir'],
         '--function', 'first', '--reader', a.reader, '--out', out/'legacy', '--shared-state', '--linux-primitives'])
    assert json.loads((out/'legacy/comparison.json').read_text())['allowed']
    rows.append(dict(case='legacy-cli', allowed=1, expected=1, functions=1, kvm_runs=0))
    # The captured plan must survive retirement of the borrowed source IR.
    for path in out.glob('*.bc'):
        path.rename(path.with_suffix('.retired'))
    run([sys.executable, ROOT/'tools/rt.py', 'compatibility', '--plan', out/'batches/separate-units/plan.json.gz',
         '--reader', a.reader, '--out', out/'relocated', '--shared-state', '--linux-primitives'])
    assert json.loads((out/'relocated/comparison.json').read_text())['allowed']
    rows.append(dict(case='retained-plan-replay', allowed=1, expected=1, functions=2, kvm_runs=0))
    with (out/'results.csv').open('w') as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator='\n')
        writer.writeheader(); writer.writerows(rows)
    print(json.dumps(dict(controls=len(rows), passed=len(rows), kvm_runs=0)))


if __name__ == '__main__':
    main()
