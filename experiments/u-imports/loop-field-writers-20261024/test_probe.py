"""Check that condition dependencies remain distinct from termination proofs."""
import argparse
import csv
import json
from pathlib import Path
import subprocess

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--tool', type=Path, required=True)
parser.add_argument('--out', type=Path, required=True)
args = parser.parse_args()
out = args.out.resolve()
out.mkdir(parents=True, exist_ok=True)
record = 'struct record { unsigned sequence, limit; struct record *next; };\n'
cases = {
    'refresh': 'while (*(volatile unsigned *)&p->sequence & 1) {} return 0;',
    'atomic_refresh': 'while (__atomic_load_n(&p->sequence, 0) & 1) {} return 0;',
    'snapshot': 'unsigned bound=p->limit; for (unsigned i=0;i<bound;i++) sink(i); return 0;',
    'body_only': 'while(n--) sink(p->sequence); return 0;',
    'pointer_walk': 'while(p) p=*(struct record *volatile *)&p->next; return 0;',
    'hidden_call': 'while(read_sequence(p)&1) sink(n); return 0;',
    'no_exit': 'for(;;) __asm__ volatile("" ::: "memory");',
    'no_loop': 'return p->sequence;',
}
reference = out / 'reference.c'
reference.write_text(record + 'struct record target;\n' + ''.join(
    f'unsigned {name}(struct record *p,unsigned n) {{return 0;}}\n' for name in cases))
source = out / 'cases.c'
source.write_text(record + 'extern void sink(unsigned); extern unsigned read_sequence(struct record *);\n' + ''.join(
    f'unsigned {name}(struct record *p,unsigned n) {{{body}}}\n' for name, body in cases.items()))
commands = []


def run(label, command):
    command = list(map(str, command))
    result = subprocess.run(command, capture_output=True)
    commands.append(dict(label=label, argv=command, rc=result.returncode))
    (out / (label + '.log')).write_bytes(result.stdout + result.stderr)
    (out / 'commands.json').write_text(json.dumps(commands, indent=2))
    result.check_returncode()


run('reference', ['clang-18', '-g', '-O1', '-target', 'bpf', '-c', reference, '-o', out / 'reference.o'])
run('source', ['clang-18', '-g', '-O1', '-emit-llvm', '-S', source, '-o', out / 'cases.ll'])
(out / 'selected.txt').write_text(''.join(name + '\n' for name in cases))
original = (out / 'cases.ll').read_bytes()
run('probe', [args.tool.resolve(), out / 'cases.ll', out / 'reference.o', out / 'selected.txt', out / 'observations.tsv'])
assert (out / 'cases.ll').read_bytes() == original
with (out / 'observations.tsv').open() as file:
    rows = list(csv.DictReader(file, delimiter='\t'))
assert all(None not in row and row['read_promotion'] == '0' for row in rows)
fields = lambda name: [r for r in rows if r['function'] == name and r['kind'] == 'condition_field']
assert any(r['field'] == 'sequence' and r['volatile'] == '1' and r['in_loop'] == '1' for r in fields('refresh'))
assert any(r['field'] == 'sequence' and r['atomic'] == '1' and r['in_loop'] == '1' for r in fields('atomic_refresh'))
assert any(r['field'] == 'limit' and r['in_loop'] == '0' for r in fields('snapshot'))
assert not fields('body_only')
assert any(r['field'] == 'next' for r in fields('pointer_walk'))
assert not fields('hidden_call') and any(r['function'] == 'hidden_call' and r['kind'] == 'call_condition' for r in rows)
assert any(r['function'] == 'no_exit' and r['kind'] == 'no_exit' for r in rows)
assert any(r['function'] == 'no_loop' and r['kind'] == 'no_natural_loop' for r in rows) and not fields('no_loop')
summary = dict(cases=len(cases), read_promotions=0, input_unchanged=True,
               assertions=['volatile refresh', 'atomic refresh', 'snapshot outside loop', 'body-only load excluded',
                           'pointer edge', 'opaque call unresolved', 'no exit', 'no loop', 'no input rewrite', 'no read promotion'])
(out / 'summary.json').write_text(json.dumps(summary, indent=2))
print(json.dumps(summary))
