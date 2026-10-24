#!/usr/bin/env python3
"""Source layouts for acyclic pointer choices retain all addresses and edges."""
import argparse
import csv
import gzip
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from tools.componentizer.effects.contract import compare
from tools.componentizer.effects.report import without_read_identities, without_range_proofs, prior_address_expressions

SOURCE = '''struct cell {unsigned long value, other; struct cell *next;};
int entry(struct cell *left,struct cell *right,unsigned long n) {
 struct cell *selected;
 if(n&1) selected=left; else selected=right;
 selected->value=n; return 1;
}
'''
LOADED = '''struct cell {unsigned long value, other; struct cell *next;};
struct holder {struct cell *left, *right;};
int entry(struct holder *h,unsigned long n) {
 struct cell *selected=n ? h->left : h->right;
 selected->value=n; return 1;
}
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('reader', 'before-reader', 'host', 'out'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    commands, rows, observed = [], [], {}

    def run(label, argv, data=None):
        argv = list(map(str, argv))
        result = subprocess.run(argv, input=data, capture_output=True, text=True)
        commands.append(dict(label=label, argv=argv, rc=result.returncode,
                             stdout=result.stdout, stderr=result.stderr))
        (out / 'commands.json.gz').write_bytes(gzip.compress(json.dumps(commands).encode()))
        result.check_returncode()
        return result.stdout

    # Each family compares only against its own original source CFG.
    cases = [
        ('select', SOURCE, True, True, 'select', True),
        ('return-only', SOURCE.replace('return 1;', 'return 9;'), True, True, 'select', True),
        ('source-location', '\n/* moved */\n' + SOURCE, True, True, 'select', True),
        ('parameter-name', SOURCE.replace('left', 'first').replace('right', 'second'), True, True, 'select', True),
        ('condition', SOURCE.replace('n&1', 'n&2'), False, True, 'select', True),
        ('other-arm', SOURCE.replace('selected=left; else selected=right',
                                     'selected=right; else selected=left'), False, True, 'select', True),
        ('other-value', SOURCE.replace('->value=n', '->value=n+1'), False, True, 'select', True),
        ('other-field', SOURCE.replace('->value=n', '->other=n'), False, True, 'select', True),
        ('new-write', SOURCE.replace('return 1;', 'selected->other=1; return 1;'), False, True, 'select', True),
        ('volatile', SOURCE.replace('selected->value=n', '*(volatile unsigned long *)&selected->value=n'), False, True, 'select', True),
        # simplifycfg turns the undefined NULL-dereference arm into an assume;
        # keep its source PHI here to exercise the missing-layout refusal.
        ('null-arm', SOURCE.replace('selected=right', 'selected=0'), False, True, 'select', False),
        ('integer-arm', SOURCE.replace('selected=right', 'selected=(struct cell *)n'), False, False, 'select', True),
        ('interior-arm', SOURCE.replace('selected=right', 'selected=(struct cell *)((char *)right+8)'), False, True, 'select', True),
        ('void-arm', SOURCE.replace('struct cell *right', 'void *right'), False, True, 'select', True),
        ('array-arm', SOURCE.replace('selected=right', 'selected=&array[0]').replace('struct cell *selected;',
                                      'struct cell array[2]; struct cell *selected;'), False, False, 'select', True),
        ('different-source-type', SOURCE.replace('int entry(', 'struct other {unsigned long value, other; struct cell *next;};\nint entry(')
             .replace('struct cell *right', 'struct other *right').replace('selected=right', 'selected=(struct cell *)right'), False, True, 'select', True),
        ('outside-object', SOURCE.replace('selected->value=n', '((unsigned long *)selected)[3]=n'), False, False, 'select', True),
        ('negative-offset', SOURCE.replace('selected->value=n', '((unsigned long *)selected)[-1]=n'), False, False, 'select', True),
        ('cyclic-walk', SOURCE.replace('selected->value=n;',
            'for(unsigned long i=0;i<n;++i) { selected->value=n; selected=selected->next; }'), False, True, 'select', False),
        ('phi', SOURCE, True, True, 'phi', False),
        ('phi-return', SOURCE.replace('return 1;', 'return 9;'), True, True, 'phi', False),
        ('phi-condition', SOURCE.replace('n&1', 'n&2'), False, True, 'phi', False),
        ('phi-arm', SOURCE.replace('selected=left; else selected=right',
                                   'selected=right; else selected=left'), False, True, 'phi', False),
        ('bounded', SOURCE.replace('->value=n', '->value=n&7'), True, True, 'bounded', True),
        ('narrowed', SOURCE.replace('->value=n', '->value=n&3'), True, True, 'bounded', True),
        ('widened', SOURCE.replace('->value=n', '->value=n&15'), False, True, 'bounded', True),
        ('loaded', LOADED, True, True, 'loaded', True),
        ('loaded-return', LOADED.replace('return 1;', 'return 9;'), True, True, 'loaded', True),
        ('loaded-layout-name', LOADED.replace('value, other', 'value, renamed'), False, True, 'loaded', True),
        ('loaded-layout-type', LOADED.replace('value, other', 'value; long other'), False, True, 'loaded', True),
        ('loaded-arm', LOADED.replace('n ? h->left : h->right', 'n ? h->right : h->left'), False, True, 'loaded', True),
        ('byte-fill', SOURCE.replace('selected->value=n', '__builtin_memset(selected,0,sizeof(*selected))'), True, True, 'byte-fill', True),
        ('byte-copy', SOURCE.replace('selected->value=n', '__builtin_memcpy(selected,left,sizeof(*selected))'), True, True, 'byte-copy', True),
    ]
    for name, code, expected, complete, reference, simplify in cases:
        work = out / name
        work.mkdir(exist_ok=True)
        source, frontend, bitcode = (work / ('source' + suffix) for suffix in ('.c', '.frontend.bc', '.bc'))
        source.write_text(code)
        run(name + '-compile', ['clang-18', '-O1', '-g', '-fno-discard-value-names', '-Xclang',
                                '-disable-llvm-passes', '-emit-llvm', '-c', source, '-o', frontend])
        run(name + '-promote', ['opt-18', '-passes=sroa,mem2reg' + (',simplifycfg' if simplify else ''), frontend, '-o', bitcode])
        reports = {}
        for side, reader in [('before', args.before_reader), ('after', args.reader)]:
            target = work / (side + '.json')
            run(name + '-' + side, [reader.resolve(), '--input', bitcode, '--function', 'entry',
                                    '--shared-state', '--output', target,
                                    *(['--address-diagnostics',work/'addresses.json'] if side=='after' else [])])
            reports[side] = json.loads(target.read_text())
        before, current = reports['before'], reports['after']
        # Integer pointer alternatives remain unresolved for memory; their
        # exact value expression is now retained in the shared graph.
        diagnostics = work/'addresses.json'
        audited = prior_address_expressions(current['definitions'],json.loads(diagnostics.read_text()))
        assert without_range_proofs(without_read_identities(before['definitions'])) == without_range_proofs(without_read_identities(audited)), (name, 'source graph changed beyond address conversions')
        assert not before['complete'] and current['complete'] == complete, (name, before['unresolved'], current['unresolved'])
        observed[name] = current
        original = observed[reference]
        result = compare(original, current)
        host = json.loads(run(name + '-host', [args.host.resolve()], json.dumps(dict(old=original, new=current))))
        own = compare(current, current)
        self_host = json.loads(run(name + '-self-host', [args.host.resolve()], json.dumps(dict(old=current, new=current))))
        assert result['allowed'] == host['allowed'] == expected, (name, result, host)
        assert own['allowed'] == self_host['allowed'] == complete, (name, own, self_host)
        if complete:
            assert current.get('record_choice_storage') or current.get('source_pointer_storage'), name
        if name in ('select', 'phi'):
            target = work / 'choices.json'
            run(name + '-inventory', [args.reader.resolve(), '--input', bitcode,
                                      '--record-choices', '--output', target])
            inventory = json.loads(target.read_text())
            assert inventory['functions'] == 1 and inventory['choices']
            assert all(row['function'] == 'entry' and row['operation'] == name and
                       row['source_record'] == 'cell' and row['source_bits'] == 192
                       for row in inventory['choices'])
        if name in ('loaded-layout-name', 'loaded-layout-type'):
            assert original['definitions'] == current['definitions'], name
            assert any(d['path'].startswith('/record_choice_storage/') for d in result['differences']), name
        rows.append(dict(case=name, before_complete=0, complete=int(complete), allowed=int(expected),
                         self_allowed=int(own['allowed']), reason=result['reason'], kvm_runs=0))
    assert any(e['kind'] == 'pointer_merge' for b in observed['phi']['definitions']['$entry']['blocks'] for e in b['events'])
    # Both versions may still run: matching the original alone cannot widen
    # the source write range of a resident narrowed version.
    for name, candidate, expected in [('resident-contained', 'narrowed', True),
                                       ('resident-widening', 'bounded', False)]:
        original, resident, current = observed['bounded'], observed['narrowed'], observed[candidate]
        assert compare(original, current)['allowed']
        assert compare(resident, current)['allowed'] == expected
        host = json.loads(run(name + '-host', [args.host.resolve()],
                              json.dumps(dict(old=original, resident=[resident], new=current))))
        assert host['allowed'] == expected, (name, host)
        rows.append(dict(case=name, before_complete=0, complete=1, allowed=int(expected),
                         self_allowed=1, reason=host['reason'], kvm_runs=0))
    with (out / 'controls.csv').open('w') as stream:
        table = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
        table.writeheader()
        table.writerows(rows)
    print(json.dumps(dict(controls=len(rows), kvm_runs=0)))


if __name__ == '__main__':
    main()
