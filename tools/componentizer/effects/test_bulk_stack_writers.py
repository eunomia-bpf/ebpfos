#!/usr/bin/env python3
"""Check source-declared local bulk writes without granting field authority."""
import argparse
import csv
import gzip
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from tools.componentizer.effects.hints import audit

SOURCE = '''struct leaf {unsigned long n;};
struct cell {unsigned long index; struct leaf *next;};
struct cell retained;
void set(struct cell *p,unsigned long x){p->index=x&3;}
__attribute__((optnone,noinline)) void build(struct cell *input,unsigned long size) {
 struct cell scratch; BODY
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
        result = subprocess.run(list(map(str, argv)), capture_output=True, text=True)
        commands.append(dict(label=label, argv=list(map(str, argv)), rc=result.returncode,
                             stdout=result.stdout, stderr=result.stderr))
        (out / 'commands.json.gz').write_bytes(gzip.compress(json.dumps(commands).encode()))
        result.check_returncode()

    def check(name, condition):
        assert condition, name
        controls.append(dict(check=name, passed=1, kvm_runs=0))

    cases = {
        'zero-fill': ('__builtin_memset(&scratch,0,sizeof(scratch));', 2),
        'nonzero-fill': ('__builtin_memset(&scratch,255,sizeof(scratch));', 2),
        'unknown-fill': ('__builtin_memset(&scratch,size,sizeof(scratch));', 2),
        'copy': ('__builtin_memcpy(&scratch,input,sizeof(scratch));', 2),
        'move': ('__builtin_memmove(&scratch,input,sizeof(scratch));', 2),
        'every-fill': ('__builtin_memset(&scratch,0,sizeof(scratch)); '
                       '__builtin_memset(&scratch,255,sizeof(scratch));', 4),
        'partial-pointer': ('__builtin_memset((char *)&scratch+8,0,1);', 1),
        'partial-scalar': ('__builtin_memset(&scratch,255,1);', 1),
        'member-only': ('__builtin_memset(&scratch.index,1,sizeof(scratch.index));', 1),
        'unknown-length': ('__builtin_memset(&scratch,0,size);', 0),
        'past-object': ('__builtin_memset((char *)&scratch+sizeof(scratch),0,1);', 0),
        'zero-length': ('__builtin_memset(&scratch,0,0);', 0),
        'array-object': ('__builtin_memset(&scratch,0,sizeof(scratch));', 0),
        'other-object': ('__builtin_memset((struct cell *)&scratch,0,sizeof(scratch));', 2),
    }
    for name, (body, count) in cases.items():
        code = SOURCE.replace('BODY', body)
        if name == 'array-object':
            code = code.replace('struct cell scratch;', 'struct cell scratch[2];')
        if name == 'other-object':
            code = code.replace('struct cell retained;', 'struct cell retained; '
                                'struct other {unsigned long a; struct leaf *z;}; struct other other_retained;')
            code = code.replace('struct cell scratch;', 'struct other scratch;')
        work = out / name
        work.mkdir(exist_ok=True)
        source = work / 'source.c'
        source.write_text(code)
        # The BPF backend cannot lower a variable-sized memset. Its separate
        # BTF object supplies only native declarations/layouts to this source
        # inventory; retain the actual variable-length intrinsic in the IR.
        btf_source = source
        if name == 'unknown-length':
            btf_source = work / 'btf.c'
            btf_source.write_text(code.replace('memset(&scratch,0,size)',
                                               'memset(&scratch,0,sizeof(scratch))'))
        for path, flags in [(work / 'source.bc', ['-emit-llvm']), (work / 'source.o', [])]:
            run(name + '-compile', ['clang-18', '-target', 'bpf', '-O1', '-g', '-fno-discard-value-names',
                                    *flags, '-c', source if flags else btf_source, '-o', path])
        images = {}
        for side, reader in [('before', args.before_field_reader), ('after', args.field_reader)]:
            directory = work / side
            run(name + '-' + side, [sys.executable, str(ROOT / 'tools/compiler.py'), 'effects', 'image',
                '--input', work / 'source.bc', '--btf', work / 'source.o', '--field-reader', reader.resolve(),
                '--protocol-reader', args.protocol_reader.resolve(), '--cache', directory / 'cache',
                '--output', directory / 'effects.csv', '--retain-work', directory / 'tables'])
            with (directory / 'effects.csv').open() as stream:
                images[side] = list(csv.DictReader(stream))
        old, new = images['before'], images['after']
        added = [r for r in new if r['kind'] == 'field_write' and r['function'] == 'build']
        check(name + '-source-fields', len(added) == count and
              not any(r['kind'] == 'field_write' and r['function'] == 'build' for r in old))
        def key(row):
            return tuple(row[k] for k in ('function', 'instruction', 'btf_id', 'offset', 'bytes'))
        phases = {key(r) for r in new if r['kind'] == 'memory_effect' and
                  r['operation'] == 'stack_construction_write' and r['btf_id']}
        check(name + '-construction-phase', all(key(r) in phases for r in added))
        old_unknowns = [r for r in old if r['kind'] == 'unknown']
        check(name + '-unknowns-retained', all(r in new for r in old_unknowns))
        check(name + '-authority-unchanged', all((work / 'before/tables' / table).read_bytes() ==
              (work / 'after/tables' / table).read_bytes() for table in
              ('fields.scalar', 'fields.sites', 'fields.pointers')))
        field = next(r for r in new if r['kind'] == 'field_write' and r['type'] == 'cell' and r['field'] == 'index')
        contract = dict(btf_id=int(field['btf_id']), offset=int(field['offset']), property='unsigned_max=3')
        facts, _ = audit(work / 'after/effects.csv', [contract], work / 'write-checks.csv')
        fact = facts[(contract['btf_id'], contract['offset'])]
        check(name + '-no-grant', not fact['source_writes_checked'] and all(r['read_promotion'] == '0' for r in new))
        if name == 'zero-fill':
            check('zero-fill-values', {r['value_kind'] for r in added} == {'exact_unsigned_word', 'null'} and
                  all(r['maximum'] == '0' for r in added if r['field'] == 'index'))
        if name == 'nonzero-fill':
            check('nonzero-fill-values', fact['violations'] == 1 and
                  any(r['value_kind'] == 'integer_address_not_pointee' for r in added))
        if name in ('copy', 'move', 'unknown-fill', 'partial-scalar'):
            check(name + '-unknown-value', fact['unknown_values'] > 0 and not fact['violations'])
        if name == 'partial-pointer':
            check('partial-pointer-not-null', len(added) == 1 and added[0]['value_kind'] == 'partial_bulk_pointer')
        if name == 'every-fill':
            check('every-bulk-write-checked', fact['writes'] == 3 and fact['checked'] == 3 and fact['violations'] == 1)
        if name == 'member-only':
            check('member-fill-exact', added[0]['minimum'] == added[0]['maximum'] == str(0x0101010101010101))
        if name == 'other-object':
            check('cast-keeps-source-object', {r['type'] for r in added} == {'other'} and
                  {r['field'] for r in added} == {'a', 'z'} and not fact['violations'])
    with (out / 'controls.csv').open('w') as stream:
        table = csv.DictWriter(stream, fieldnames=['check', 'passed', 'kvm_runs'], lineterminator='\n')
        table.writeheader()
        table.writerows(controls)
    print(json.dumps(dict(controls=len(controls), kvm_runs=0)))


if __name__ == '__main__':
    main()
