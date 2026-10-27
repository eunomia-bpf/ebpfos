#!/usr/bin/env python3
"""Recover source stack writes while retaining phase and authority obligations."""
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
from tools.componentizer.effects.hints import audit

SOURCE = '''struct leaf {unsigned long n;}; struct leaf target;
struct cell {unsigned long index; struct leaf *next;};
void set(struct cell *p,unsigned long x){p->index=x&3; p->next=&target;}
unsigned long read(struct cell *p){return p->index;}
__attribute__((optnone,noinline)) void build(unsigned long x) {
 struct cell scratch; scratch.index=128; scratch.next=0;
}
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('field-reader', 'before-field-reader', 'protocol-reader', 'out'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    commands, controls = [], []

    def run(label, argv):
        argv = list(map(str, argv))
        result = subprocess.run(argv, capture_output=True, text=True)
        commands.append(dict(label=label, argv=argv, rc=result.returncode,
                             stdout=result.stdout, stderr=result.stderr))
        (out / 'commands.json.gz').write_bytes(gzip.compress(json.dumps(commands).encode()))
        result.check_returncode()
        return result.stdout

    def check(name, condition):
        assert condition, name
        controls.append(dict(check=name, passed=1, kvm_runs=0))

    cases = {
        'literal': (SOURCE, 2, 'cell'),
        'every-write': (SOURCE.replace('scratch.index=128;', 'scratch.index=1; scratch.index=128;'), 3, 'cell'),
        'bounded': (SOURCE.replace('scratch.index=128;', 'scratch.index=x&3;'), 2, 'cell'),
        'unknown-value': (SOURCE.replace('scratch.index=128;', 'scratch.index=x;'), 2, 'cell'),
        'nonnull': (SOURCE.replace('scratch.next=0;', 'scratch.next=&target;'), 2, 'cell'),
        'typedef': (SOURCE.replace('struct cell scratch;', 'typedef struct cell local_t; local_t scratch;'), 2, 'cell'),
        'volatile': (SOURCE.replace('struct cell scratch;', 'volatile struct cell scratch;'), 2, 'cell'),
        'unrepresented-other-object': (SOURCE.replace('__attribute__', 'struct other {unsigned long a; struct leaf *z;};\n__attribute__')
                         .replace('struct cell scratch; scratch.index=128; scratch.next=0;',
                                  'struct other scratch; ((struct cell *)&scratch)->index=128; ((struct cell *)&scratch)->next=0;'), 0, 'other'),
        'other-object': (SOURCE.replace('__attribute__', 'struct other {unsigned long a; struct leaf *z;}; struct other retained;\n__attribute__')
                         .replace('struct cell scratch; scratch.index=128; scratch.next=0;',
                                  'struct other scratch; ((struct cell *)&scratch)->index=128; ((struct cell *)&scratch)->next=0;'), 2, 'other'),
        'array-object': (SOURCE.replace('struct cell scratch;', 'struct cell scratch[2];')
                        .replace('scratch.index', 'scratch[0].index').replace('scratch.next', 'scratch[0].next'), 0, 'cell'),
        'shadowed-declaration': (SOURCE.replace('struct cell scratch;',
                             'struct cell {unsigned long index; struct leaf *next;}; struct cell scratch;'), 0, 'cell'),
        'partial-store': (SOURCE.replace('scratch.index=128; scratch.next=0;',
                                        '*(unsigned char *)&scratch=9;'), 0, 'cell'),
        'multi-field-store': (SOURCE.replace('scratch.index=128; scratch.next=0;',
                                           '*(__int128 *)&scratch=1;'), 0, 'cell'),
    }
    for name, (code, expected, declared) in cases.items():
        work = out / name
        work.mkdir(exist_ok=True)
        source, bitcode, btf = [work / ('source' + suffix) for suffix in ('.c', '.bc', '.o')]
        source.write_text(code)
        for path, flags in [(bitcode, ['-emit-llvm']), (btf, [])]:
            run(name + '-compile', ['clang-18', '-target', 'bpf', '-O1', '-g', '-fno-discard-value-names',
                                    *flags, '-c', source, '-o', path])
        images = {}
        for side, reader in [('before', args.before_field_reader), ('after', args.field_reader)]:
            directory = work / side
            run(name + '-' + side, [sys.executable, str(ROOT / 'tools/compiler.py'), 'effects', 'image',
                '--input', bitcode, '--btf', btf, '--field-reader', reader.resolve(),
                '--protocol-reader', args.protocol_reader.resolve(), '--cache', directory / 'cache',
                '--output', directory / 'effects.csv', '--retain-work', directory / 'tables'])
            with (directory / 'effects.csv').open() as stream:
                images[side] = list(csv.DictReader(stream))
        new = [row for row in images['after'] if row['kind'] == 'field_write' and row['function'] == 'build']
        old = [row for row in images['before'] if row['kind'] == 'field_write' and row['function'] == 'build']
        check(name + '-source-fields', not old and len(new) == expected and all(row['type'] == declared for row in new))
        phases = {(row['btf_id'], row['offset']) for row in images['after'] if row['kind'] == 'memory_effect' and
                  row['function'] == 'build' and row['operation'] == 'stack_construction_write' and row['btf_id']}
        check(name + '-phase-retained', all((row['btf_id'], row['offset']) in phases for row in new) and
              any(row['kind'] == 'unknown' and row['operation'] == 'stack_construction_write' for row in images['after']))
        for table in ('fields.scalar', 'fields.sites', 'fields.pointers'):
            check(name + '-' + table + '-authority-unchanged',
                  (work / 'before/tables' / table).read_bytes() == (work / 'after/tables' / table).read_bytes())
        field = next(row for row in images['after'] if row['kind'] == 'field_write' and row['type'] == 'cell' and row['field'] == 'index')
        contract = dict(btf_id=int(field['btf_id']), offset=int(field['offset']), property='unsigned_max=3')
        facts, _ = audit(work / 'after/effects.csv', [contract], work / 'write-checks.csv')
        fact = facts[(contract['btf_id'], contract['offset'])]
        check(name + '-no-source-or-read-grant', not fact['source_writes_checked'] and
              all(row['read_promotion'] == '0' for row in images['after']))
        if name in ('literal', 'every-write'):
            check(name + '-stack-value-refutes-bound', fact['violations'] == 1)
        if name == 'every-write':
            check('each-recorded-store-checked', fact['writes'] == 3 and fact['checked'] == 2)
        if name == 'unknown-value':
            check('unproved-stack-value-stays-unknown', fact['unknown_values'] > 0)
        if name == 'other-object':
            check('cast-layout-does-not-change-source-object', not fact['violations'] and
                  {row['field'] for row in new} == {'a', 'z'})
    # Missing or partial local debug bindings must not be replaced by a GEP
    # spelling, even when the separately compiled BTF has a plausible record.
    original = out / 'literal'
    text = run('disassemble', ['llvm-dis-18', original / 'source.bc', '-o', '-'])
    declaration = next(line for line in text.splitlines(True)
                       if 'call void @llvm.dbg.declare(metadata ptr %scratch,' in line)
    for name, changed in [('missing-declaration', text.replace(declaration, '')),
                           ('fragment-declaration', text.replace(declaration,
                               declaration.replace('!DIExpression()', '!DIExpression(DW_OP_LLVM_fragment, 0, 64)'))),
                           ('wrong-source-size', re.sub(r'(name: "cell",[^\n]*size: )128', r'\g<1>64', text, count=1))]:
        assert changed != text, name
        path = out / (name + '.ll')
        path.write_text(changed)
        directory = out / name
        run(name, [sys.executable, str(ROOT / 'tools/compiler.py'), 'effects', 'image', '--input', path,
            '--btf', original / 'source.o', '--field-reader', args.field_reader.resolve(),
            '--protocol-reader', args.protocol_reader.resolve(), '--cache', directory / 'cache',
            '--output', directory / 'effects.csv'])
        with (directory / 'effects.csv').open() as stream:
            values = list(csv.DictReader(stream))
        check(name + '-stays-unresolved', not any(row['kind'] == 'field_write' and row['function'] == 'build' for row in values)
              and any(row['kind'] == 'unknown' and row['operation'] == 'stack_construction_write' for row in values))
    with (out / 'controls.csv').open('w') as stream:
        writer = csv.DictWriter(stream, fieldnames=controls[0], lineterminator='\n')
        writer.writeheader()
        writer.writerows(controls)
    print(json.dumps(dict(controls=len(controls), kvm_runs=0)))


if __name__ == '__main__':
    main()
