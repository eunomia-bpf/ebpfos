"""Local failure conditions do not establish universal field invariants."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import subprocess

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--probe', type=Path, required=True)
parser.add_argument('--out', type=Path, required=True)
args = parser.parse_args()
out = args.out.resolve()
out.mkdir(parents=True, exist_ok=True)
commands, summary = [], []
(out / 'reader-names.txt').write_text('test\n')


def run(label, argv):
    argv = list(map(str, argv))
    result = subprocess.run(argv, capture_output=True)
    (out / (label + '.log')).write_bytes(result.stdout + result.stderr)
    commands.append(dict(argv=argv, rc=result.returncode))
    (out / 'commands.json').write_text(json.dumps(commands, indent=2))
    result.check_returncode()


header = r'''
struct cell { unsigned long value; };
struct owner { unsigned long pad; struct cell *pointer; unsigned long n; };
struct owner object;
unsigned long scalar;
#define RECORD(flags) asm volatile(".pushsection __bug_table,\"aw\"\n.popsection" : : "i"(0),"i"(0),"i"(0),"i"(flags),"i"(0))
'''
reference = out / 'reference.c'
reference.write_text(header + 'void test(struct owner *p,unsigned long x) {p->n=x;}\n')
run('reference', ['clang-18', '-O1', '-g', '-target', 'bpf', '-c', reference, '-o', out / 'reference.o'])
# (body, annotation source, local candidate, expected properties)
cases = {
    'terminal-upper': ('if(p->n>=8){RECORD(0);__builtin_unreachable();}', 'bug_record', 1, ['unsigned_max=7']),
    'returning-warning': ('if(p->n>=8){RECORD(1);}', 'warning_record', 0, ['unsigned_max=7']),
    'warning-unreachable': ('if(p->n>=8){RECORD(1);__builtin_unreachable();}', 'warning_record', 0, ['unsigned_max=7']),
    'bug-marker-returns': ('if(p->n>=8){RECORD(0);}', 'bug_record', 0, ['unsigned_max=7']),
    'terminal-nonnull': ('if(!p->pointer){RECORD(0);__builtin_unreachable();}', 'bug_record', 1, ['nonnull']),
    'terminal-null-allowed': ('if(p->pointer){RECORD(0);__builtin_unreachable();}', 'bug_record', 1, []),
    'signed-negative-allowed': ('if((long)p->n>=8){RECORD(0);__builtin_unreachable();}', 'bug_record', 1, []),
    'context-only': ('if(x){if(p->n>=8){RECORD(0);__builtin_unreachable();}}', 'bug_record', 1, ['unsigned_max=7']),
    'intrinsic-trap': ('if(p->n>=8)__builtin_trap();', 'trap_intrinsic', 1, ['unsigned_max=7']),
    'unreachable-alone': ('if(p->n>=8)__builtin_unreachable();', None, 0, []),
    'assume-alone': ('__builtin_assume(p->n<8);', None, 0, []),
    'unrelated-value': ('if(x>=8){RECORD(0);__builtin_unreachable();}', 'bug_record', 1, []),
    'bare-ud2': ('if(p->n>=8){asm volatile("ud2");__builtin_unreachable();}', 'decoded_ud2', 1, ['unsigned_max=7']),
    'labelled-ud2': ('if(p->n>=8){asm volatile("1: ud2");__builtin_unreachable();}', 'decoded_ud2', 1, ['unsigned_max=7']),
    'bare-nonnull': ('if(!p->pointer){asm volatile("ud2");__builtin_unreachable();}', 'decoded_ud2', 1, ['nonnull']),
    'ud2-source-returns': ('if(p->n>=8){asm volatile("ud2");}', None, 0, []),
    'literal-trap-bytes': ('if(p->n>=8){asm volatile(".byte 0x0f,0x0b");__builtin_unreachable();}', None, 0, []),
    'extra-instruction': ('if(p->n>=8){asm volatile("nop;ud2");__builtin_unreachable();}', None, 0, []),
    'exception-section': (r'if(p->n>=8){asm volatile("ud2\n.pushsection __ex_table,\"a\"\n.popsection");__builtin_unreachable();}', None, 0, []),
    'empty-unreachable': ('if(p->n>=8){asm volatile("");__builtin_unreachable();}', None, 0, []),
    'erased-storage': ('struct owner *q=(void *)x;if(q->n>=8){asm volatile("ud2");__builtin_unreachable();}', 'decoded_ud2', 1, []),
    'erased-pointer-field': ('struct owner *q=(void *)x;if(!q->pointer){asm volatile("ud2");__builtin_unreachable();}', 'decoded_ud2', 1, []),
    'scalar-cell': ('if(scalar>=8){asm volatile("ud2");__builtin_unreachable();}', 'decoded_ud2', 1, []),
}
for name, (body, source, candidate, properties) in cases.items():
    c = out / (name + '.c')
    c.write_text(header + 'void test(struct owner *p,unsigned long x) {' + body + '}\n')
    bc = out / (name + '.bc')
    run(name + '-source', ['clang-18', '-O1', '-g', '-emit-llvm', '-c', c, '-o', bc])
    before = hashlib.sha256(bc.read_bytes()).hexdigest()
    target = out / (name + '.tsv')
    run(name + '-query', [args.probe.resolve(), bc, out / 'reference.o', target, out / 'reader-names.txt'])
    assert hashlib.sha256(bc.read_bytes()).hexdigest() == before
    with target.open() as file:
        rows = list(csv.DictReader(file, delimiter='\t'))
    annotations = [r for r in rows if r['kind'] == 'annotation']
    fields = [r for r in rows if r['kind'] == 'guard_field']
    assert len(annotations) == int(source is not None), (name, rows)
    if source:
        assert annotations[0]['source'] == source and int(annotations[0]['local_candidate']) == candidate, (name, rows)
    assert sorted(r['property'] for r in fields) == sorted(properties), (name, rows)
    assert all(r['type'] == 'owner' and r['field'] == ('pointer' if r['property'] == 'nonnull' else 'n') for r in fields)
    assert all(r['read_promotion'] == '0' for r in rows)
    reader_fields = [r for r in rows if r['kind'] == 'reader_field']
    keys = {(r['btf_id'], r['offset']) for r in fields if r['local_candidate'] == '1'}
    assert all((r['btf_id'], r['offset']) in keys for r in reader_fields)
    assert bool(reader_fields) == bool(properties and candidate), (name, rows)
    if name == 'scalar-cell':
        assert len([r for r in rows if r['kind'] == 'guard_cell']) == 1
    summary.append(dict(case=name, annotations=len(annotations), fields=len(fields),
                        reader_fields=len(reader_fields), local_candidate=candidate,
                        read_promotion=0, input_unchanged=True))
(out / 'summary.json').write_text(json.dumps(summary, indent=2))
print(json.dumps(dict(controls=len(summary), read_promotions=0, input_unchanged=True)))
