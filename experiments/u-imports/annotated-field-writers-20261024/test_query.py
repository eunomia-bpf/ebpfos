"""Keep individual pointer writes, replacement values and missing origins distinct."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import subprocess

p = argparse.ArgumentParser(description=__doc__)
p.add_argument('--probe', type=Path, required=True)
p.add_argument('--tool', type=Path, required=True)
p.add_argument('--out', type=Path, required=True)
a = p.parse_args()
r = a.out.resolve()
r.mkdir(parents=True, exist_ok=True)
commands, summary = [], []


def run(label, argv):
    argv = list(map(str, argv))
    q = subprocess.run(argv, capture_output=True)
    commands.append(dict(argv=argv, rc=q.returncode))
    (r / 'commands.json').write_text(json.dumps(commands, indent=2))
    (r / (label + '.log')).write_bytes(q.stdout + q.stderr)
    q.check_returncode()


source = r / 'reference.c'
source.write_text('struct cell { long n; }; struct links { struct cell *value; '
                  'struct cell __attribute__((btf_type_tag("percpu"))) *cpu; } object; '
                  'void set(struct links *p, unsigned long x) { p->cpu=0; }\n')
run('reference', ['clang-18', '-O1', '-g', '-target', 'bpf', '-c', source, '-o', r / 'reference.o'])
# Obtain the declaring field ID from this fixture's own BTF, independently
# of the source GEP spelling. The product census emits the qualifier row.
tool = a.tool.resolve()
run('reference-ir', ['clang-18', '-O1', '-g', '-emit-llvm', '-c', source, '-o', r / 'reference.bc'])
run('field-id', [tool, '--input', r / 'reference.bc', '--btf', r / 'reference.o',
                 '--table', r / 'reference.scalar', '--report', r / 'reference.sites',
                 '--pointer-table', r / 'reference.pointers', '--nullability', r / 'reference.nulls',
                 '--field-hints', r / 'reference.hints'])
with (r / 'reference.hints').open() as f:
    fields = [x for x in csv.DictReader(f, delimiter='\t') if x['field'] == 'cpu']
assert len(fields) == 1
key = fields[0]['btf_id'] + '\t8\n'
(r / 'fields.tsv').write_text(key)
(r / 'readers.txt').write_text('set\nerased\n')
prefix = '''target triple = "x86_64-pc-linux-gnu"
target datalayout = "e-m:e-p270:32:32-p271:32:32-p272:64:64-i64:64-f80:128-n8:16:32:64-S128"
%struct.links = type { ptr, ptr }
@target = global i64 0
'''
cases = {
    'two-writes': ('store ptr null, ptr %slot\nstore ptr @target, ptr %slot',
                   ['null', 'source_origin_needs_lifetime_and_null_check'], [0, 0]),
    'exchange': ('%old = atomicrmw xchg ptr %slot, ptr @target monotonic',
                 ['source_origin_needs_lifetime_and_null_check'], [0]),
    'compare-exchange': ('%pair = cmpxchg ptr %slot, ptr null, ptr @target monotonic monotonic',
                         ['source_origin_needs_lifetime_and_null_check'], [1]),
    'arithmetic-update': ('%old = atomicrmw add ptr %slot, i64 1 monotonic', ['unknown_new_word'], [0]),
    'encoded-address': ('store ptr inttoptr(i64 1024 to ptr), ptr %slot', ['integer_address_not_pointee'], [0]),
    'erased-origin': ('store ptr @target, ptr %slot', [], []),
}
for name, (body, expected, conditional) in cases.items():
    function = 'erased' if name == 'erased-origin' else 'set'
    ir = r / (name + '.ll')
    ir.write_text(prefix + 'define void @' + function + '(ptr %p, i64 %x) {\n'
                  '%slot = getelementptr %struct.links, ptr %p, i64 0, i32 1\n' + body + '\n'
                  '%read = load volatile ptr, ptr %slot\nret void\n}\n')
    old = hashlib.sha256(ir.read_bytes()).hexdigest()
    loads, writes = r / (name + '.loads'), r / (name + '.writes')
    run(name, [a.probe.resolve(), ir, r / 'reference.o', r / 'fields.tsv', r / 'readers.txt', loads, writes])
    assert old == hashlib.sha256(ir.read_bytes()).hexdigest()
    with writes.open() as f:
        rows = list(csv.DictReader(f, delimiter='\t'))
    assert [x['new_value'] for x in rows] == expected, (name, rows)
    assert [int(x['conditional']) for x in rows] == conditional
    assert len({x['instruction'] for x in rows}) == len(rows)
    assert all(x['field'] == 'cpu' and x['read_promotion'] == '0' for x in rows)
    with loads.open() as f:
        reads = list(csv.DictReader(f, delimiter='\t'))
    assert len(reads) == int(name != 'erased-origin'), (name, reads)
    summary.append(dict(case=name, writes=len(rows), reads=len(reads), input_unchanged=True))
(r / 'summary.json').write_text(json.dumps(summary, indent=2))
print('pointer-site controls', len(summary))
