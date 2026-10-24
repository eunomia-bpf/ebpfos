"""Exact new words can refute a candidate; loose upper bounds cannot."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import subprocess
from report import compare_write

parser = argparse.ArgumentParser(description=__doc__)
for name in ('tool', 'baseline', 'out'):
    parser.add_argument('--' + name, type=Path, required=True)
args = parser.parse_args()
out = args.out.resolve()
out.mkdir(parents=True, exist_ok=True)
commands, summary = [], []


def run(label, argv):
    argv = list(map(str, argv))
    p = subprocess.run(argv, capture_output=True)
    (out / (label + '.log')).write_bytes(p.stdout + p.stderr)
    commands.append(dict(label=label, argv=argv, rc=p.returncode))
    (out / 'commands.json').write_text(json.dumps(commands, indent=2))
    p.check_returncode()


def rows(path):
    with path.open() as source:
        return list(csv.DictReader(source, delimiter='\t'))


common = 'struct cell { unsigned long n; };\n'
signature = 'void set(struct cell *p,unsigned long x)'
reference = out / 'reference.c'
reference.write_text(common + 'struct cell original;\n' + signature + '{p->n=x;}\n')
run('reference', ['clang-18', '-O1', '-g', '-target', 'bpf', '-c', reference, '-o', out / 'reference.o'])
cases = {
    'zero': ('p->n=0;', '0', True),
    'constant': ('p->n=1024;', '1024', True),
    'negative-constant': ('p->n=-1UL;', str(2**64 - 1), True),
    'truncated-constant': ('p->n=(unsigned char)256;', '0', True),
    'masked-value': ('p->n=x&15;', '15', False),
    'unknown': ('p->n=x;', '', False),
    'atomic-exchange': ('__atomic_exchange_n(&p->n,7,0);', '7', True),
    'atomic-and': ('__atomic_fetch_and(&p->n,7,0);', '7', False),
    'atomic-minimum': ('__atomic_fetch_min(&p->n,7,0);', '7', False),
    'atomic-add': ('__atomic_fetch_add(&p->n,7,0);', '', False),
    'decoded-constant': ('asm volatile("movq %1,%0":"=m"(p->n):"r"(7UL));', '7', True),
    'decoded-mask': ('asm volatile("movq %1,%0":"=m"(p->n):"r"(x&15));', '15', False),
    'whole-fill': ('__builtin_memset(&p->n,0xa5,8);', str(int('a5'*8, 16)), True),
    'partial-fill': ('__builtin_memset(&p->n,0xa5,4);', '', False),
    'unknown-fill': ('__builtin_memset(&p->n,x,8);', '', False),
    'integer-initializer': ('', '1024', True),
    'symbolic-initializer': ('', '', False),
}
for name, (body, maximum, exact) in cases.items():
    c, raw, bc = (out / (name + suffix) for suffix in ('.c', '-raw.bc', '.bc'))
    initializer = ('struct cell original={1024};\n' if name == 'integer-initializer' else
                   'extern int anchor; struct cell original={(unsigned long)&anchor};\n' if name == 'symbolic-initializer' else '')
    c.write_text(common + initializer + signature + '{' + body + '}\n')
    run(name + '-source', ['clang-18', '-O1', '-g', '-Xclang', '-disable-llvm-passes', '-emit-llvm', '-c', c, '-o', raw])
    run(name + '-promote', ['opt-18', '-passes=function(mem2reg),verify', raw, '-o', bc])
    before_hash = hashlib.sha256(bc.read_bytes()).hexdigest()
    for arm, tool in [('before', args.baseline), ('after', args.tool)]:
        prefix = str(out / (name + '-' + arm))
        run(name + '-' + arm, [tool.resolve(), '--input', bc, '--btf', out / 'reference.o',
            '--table', prefix + '.scalar', '--report', prefix + '.sites', '--pointer-table', prefix + '.pointers',
            '--nullability', prefix + '.nulls', '--field-hints', prefix + '.hints',
            '--postconditions', prefix + '.post', '--construction-calls', prefix + '.construction', '--complete-image'])
    assert hashlib.sha256(bc.read_bytes()).hexdigest() == before_hash
    before, after = (out / (name + '-' + arm) for arm in ('before', 'after'))
    old, new = (rows(Path(str(p) + '.hints.writers.tsv')) for p in (before, after))
    assert [{k: v for k, v in r.items() if k != 'exact_value'} for r in new] == old, name
    chosen = [r for r in new if r['function'] == ('@original' if 'initializer' in name else 'set')]
    assert len(chosen) == 1, (name, chosen)
    r = chosen[0]
    assert r['maximum'] == maximum and r['exact_value'] == str(int(exact)), (name, r)
    assert r['read_promotion'] == '0'
    expected_status = ('unknown_new_value' if not maximum else 'bounded_within_candidate' if int(maximum) <= 7 else
                       'exact_counterexample' if exact else 'upper_bound_not_sufficient')
    assert compare_write(r, 7) == expected_status, (name, r)
    suffixes = ('.scalar', '.sites', '.pointers', '.nulls', '.hints', '.post', '.construction',
                '.hints.writers.tsv.fields.tsv', '.hints.writers.tsv.unknown.tsv',
                '.hints.writers.tsv.effects.tsv', '.hints.writers.tsv.arguments.tsv')
    for suffix in suffixes:
        assert Path(str(before) + suffix).read_bytes() == Path(str(after) + suffix).read_bytes(), (name, suffix)
    summary.append(dict(case=name, maximum=maximum, exact_value=exact, unchanged_outputs=len(suffixes), input_unchanged=True))
(out / 'summary.json').write_text(json.dumps(summary, indent=2))
print(json.dumps(dict(controls=len(summary), unchanged_outputs=sum(r['unchanged_outputs'] for r in summary))))
