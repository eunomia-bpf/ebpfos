#!/usr/bin/env python3
"""Retain source layouts reached through pointer loads; no pointer safety claim."""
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
from tools.componentizer.effects.report import without_read_identities, without_range_proofs, prior_address_expressions

SOURCE = '''struct leaf {unsigned long value, other;};
struct holder {struct leaf *next, *other;};
int entry(struct holder *s,unsigned long n) {s->next->value=n; return 1;}
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('reader', 'before-reader', 'host', 'out'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    commands, rows = [], []

    def run(label, argv, data=None):
        argv = list(map(str, argv))
        result = subprocess.run(argv, input=data, capture_output=True, text=True)
        commands.append(dict(label=label, argv=argv, rc=result.returncode,
                             stdout=result.stdout, stderr=result.stderr))
        (out / 'commands.json.gz').write_bytes(gzip.compress(json.dumps(commands).encode()))
        result.check_returncode()
        return result.stdout

    cases = {
        'original': (SOURCE, True, True),
        'return-only': (SOURCE.replace('return 1;', 'return 7;'), True, True),
        'source-location': ('\n/* relocated */\n' + SOURCE, True, True),
        'parameter-name': (SOURCE.replace('*s,', '*renamed,').replace('s->', 'renamed->'), True, True),
        'different-pointer-cell': (SOURCE.replace('s->next->', 's->other->'), False, True),
        'different-pointee-field': (SOURCE.replace('->value=n', '->other=n'), False, True),
        'different-value': (SOURCE.replace('->value=n', '->value=n+1'), False, True),
        # Layout changes invisible in the opaque pointer field still refuse,
        # including an unused field with the same accessed address/IR type.
        'pointee-field-name': (SOURCE.replace('value, other', 'value, renamed'), False, True),
        'pointee-field-type': (SOURCE.replace('value, other', 'value; long other'), False, True),
        'pointee-size': (SOURCE.replace('value, other', 'value, other, extra'), False, True),
        'pointee-order': (SOURCE.replace('value, other', 'other, value'), False, True),
        'volatile-access': (SOURCE.replace('s->next->value=n', '*(volatile unsigned long *)&s->next->value=n'), False, True),
        'atomic-pointer': (SOURCE.replace('s->next->value=n', '__atomic_load_n(&s->next,0)->value=n'), False, True),
        'typed-atomic-load': (SOURCE, False, True),
        'unknown-call': (SOURCE.replace('return 1;', 'extern void opaque(void); opaque(); return 1;'), False, False),
        'integer-cast': (SOURCE.replace('s->next->value=n', '((struct leaf *)(unsigned long)n)->value=n'), False, False),
        'void-pointer': (SOURCE.replace('struct leaf *next, *other', 'void *next; struct leaf *other')
                         .replace('s->next->value', '((struct leaf *)s->next)->value'), False, False),
        'integer-cell': (SOURCE.replace('struct leaf *next, *other', 'unsigned long bits; struct leaf *other')
                         .replace('s->next->value', '(*(struct leaf **)&s->bits)->value'), False, False),
        'address-space': (SOURCE.replace('struct leaf *next, *other',
                            'struct leaf __attribute__((address_space(1))) *next; struct leaf *other'), False, False),
        'union-cell': (SOURCE.replace('struct holder {struct leaf *next, *other;}',
                                      'struct holder {union {struct leaf *next; unsigned long bits;}; struct leaf *other;}'), False, False),
        'array-cell': (SOURCE.replace('*next, *other', '*next[2], *other').replace('s->next->', 's->next[0]->'), False, True),
        'phi-pointer': (SOURCE.replace('s->next->value=n', '(n ? s->next : s->other)->value=n'), False, True),
        'outside-pointee': (SOURCE.replace('s->next->value=n', '((unsigned long *)s->next)[2]=n'), False, False),
        'partial-pointer': (SOURCE.replace('s->next->value=n', '((struct leaf *)(unsigned long)*(unsigned char *)&s->next)->value=n'), False, False),
        'scalar-pointer': (SOURCE.replace('struct leaf *next, *other', 'unsigned long *next, *other')
                           .replace('s->next->value=n', '*s->next=n'), False, True),
        'fragmented-global': (SOURCE.replace('int entry(', 'struct holder root;\nint entry(')
                              .replace('s->next->', 'root.next->'), False, False),
    }
    # Additional roots and chains get self-comparisons against their own source.
    independent = {
        'nested-cell': SOURCE.replace('struct holder {struct leaf *next, *other;}',
                                     'struct nested {struct leaf *next;}; struct holder {struct nested item;}')
                            .replace('s->next->', 's->item.next->'),
        'global-cell': SOURCE.replace('int entry(', 'struct holder root;\nint entry(').replace('s->next->', 'root.next->'),
        'global-pointer': SOURCE.replace('int entry(', 'struct leaf *root;\nint entry(').replace('s->next->', 'root->'),
        'two-loads': SOURCE.replace('struct holder {struct leaf *next, *other;}',
                                   'struct middle {struct leaf *next;}; struct holder {struct middle *next;}')
                          .replace('s->next->value', 's->next->next->value'),
        'copy-pointee': SOURCE.replace('s->next->value=n', '__builtin_memset(s->next,0,sizeof(*s->next))'),
        'packed-cell': SOURCE.replace('struct holder {struct leaf *next, *other;}',
                                      'struct __attribute__((packed)) holder {char prefix; struct leaf *next, *other;}'),
        'local-cell': SOURCE.replace('int entry(', '__attribute__((optnone)) int entry('),
    }
    original = None
    for name, (code, expected, complete) in list(cases.items()) + [
            (name, (code, True, True)) for name, code in independent.items()]:
        work = out / name
        work.mkdir(exist_ok=True)
        source, frontend, bitcode = (work / ('source' + suffix) for suffix in ('.c', '.frontend.bc', '.bc'))
        source.write_text(code)
        run(name + '-compile', ['clang-18', '-O1', '-g', '-fno-discard-value-names', '-Xclang',
                                '-disable-llvm-passes', '-emit-llvm', '-c', source, '-o', frontend])
        run(name + '-promote', ['opt-18', '-passes=sroa,mem2reg,simplifycfg', frontend, '-o', bitcode])
        if name == 'typed-atomic-load':
            text = run(name + '-disassemble', ['llvm-dis-18', bitcode, '-o', '-'])
            changed = re.sub(r'load ptr, ptr (%[-a-zA-Z0-9._]+), align ([0-9]+)',
                             r'load atomic ptr, ptr \1 monotonic, align \2', text, count=1)
            assert changed != text
            bitcode = work / 'atomic.ll'
            bitcode.write_text(changed)
        if name == 'fragmented-global':
            text = run(name + '-disassemble', ['llvm-dis-18', bitcode, '-o', '-'])
            changed, count = re.subn(r'(!DIGlobalVariableExpression\(var: !\d+, expr: )!DIExpression\(\)',
                r'\1!DIExpression(DW_OP_LLVM_fragment, 0, 64)', text, count=1)
            assert count == 1
            bitcode = work / 'fragmented.ll'
            bitcode.write_text(changed)
        reports = {}
        for side, reader in [('before', args.before_reader), ('after', args.reader)]:
            path = work / (side + '.json')
            run(name + '-' + side, [reader.resolve(), '--input', bitcode, '--function', 'entry',
                                    '--shared-state', '--output', path,
                                    *(['--address-diagnostics',work/'addresses.json'] if side=='after' else [])])
            reports[side] = json.loads(path.read_text())
        before, current = reports['before'], reports['after']
        assert current['complete'] == complete, (name, current['unresolved'])
        diagnostics = work/'addresses.json'
        audited = prior_address_expressions(current['definitions'],json.loads(diagnostics.read_text()))
        assert without_range_proofs(without_read_identities(before['definitions'])) == without_range_proofs(without_read_identities(audited)), (name, 'existing effects changed beyond address conversions')
        if original is None:
            original = current
        baseline = current if name in independent else original
        result = compare(baseline, current)
        host = json.loads(run(name + '-host', [args.host.resolve()], json.dumps(dict(old=baseline, new=current))))
        own = compare(current, current)
        self_host = json.loads(run(name + '-self-host', [args.host.resolve()], json.dumps(dict(old=current, new=current))))
        assert result['allowed'] == host['allowed'] == expected, (name, result, host)
        assert own['allowed'] == self_host['allowed'] == complete, (name, own, self_host)
        if complete:
            assert any(key in current for key in ('loaded_record_storage', 'record_choice_storage', 'source_pointer_storage')) and not before['complete'], name
            prior_errors = {'unresolved_shared_memory_base'}
            if name == 'atomic-pointer':prior_errors.add('erased_pointer_address')
            assert set(before['unresolved']) == prior_errors, (name, before['unresolved'])
        if name in ('pointee-field-name', 'pointee-field-type'):
            assert original['definitions'] == current['definitions'], name
            assert any(d['path'].startswith('/loaded_record_storage/') for d in result['differences']), name
        rows.append(dict(case=name, before_complete=int(before['complete']), complete=int(complete),
                         allowed=int(expected), self_allowed=int(own['allowed']), reason=result['reason'], kvm_runs=0))
    with (out / 'controls.csv').open('w') as stream:
        table = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
        table.writeheader()
        table.writerows(rows)
    print(json.dumps(dict(controls=len(rows), kvm_runs=0)))


if __name__ == '__main__':
    main()
