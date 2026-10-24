"""Unknown or replaceable initialization cannot close a field writer graph."""
import argparse
import csv
import json
from pathlib import Path
import subprocess

parser = argparse.ArgumentParser(description=__doc__)
for option in ('tool', 'baseline', 'out'):
    parser.add_argument('--' + option, type=Path, required=True)
args = parser.parse_args()
out = args.out.resolve()
out.mkdir(parents=True, exist_ok=True)
commands, summary = [], []


def run(label, command):
    command = list(map(str, command))
    result = subprocess.run(command, capture_output=True)
    commands.append(dict(label=label, argv=command, rc=result.returncode))
    (out / (label + '.log')).write_bytes(result.stdout + result.stderr)
    (out / 'commands.json').write_text(json.dumps(commands, indent=2))
    result.check_returncode()


def records(path):
    with path.open() as file:
        return list(csv.DictReader(file, delimiter='\t'))


reference = out / 'reference.c'
reference.write_text('struct cell { unsigned long n; }; struct links { struct cell *value; unsigned long n; };\n'
                     'struct cell target; struct links seed;\n'
                     'void set(struct links *p) {p->value=&target; p->n=7;}\n')
run('reference', ['clang-18', '-O1', '-g', '-target', 'bpf', '-c', reference, '-o', out / 'reference.o'])
initial = '%struct.links {ptr @target,i64 31}'
cases = {
    'missing-constant': ('external constant %struct.links', True, 1),
    'missing-mutable': ('external global %struct.links', False, 0),
    'missing-weak-constant': ('extern_weak constant %struct.links', True, 1),
    'weak-constant': ('weak constant ' + initial, True, 1),
    'weak-mutable': ('weak global ' + initial, True, 1),
    'weak-odr-hidden': ('weak_odr hidden constant ' + initial, True, 1),
    'linkonce-odr': ('linkonce_odr constant ' + initial, True, 1),
    'available-externally': ('available_externally constant ' + initial, True, 1),
    'external-initialized-constant': ('externally_initialized constant ' + initial, True, 1),
    'external-initialized-mutable': ('externally_initialized global ' + initial, False, 0),
    'strong-constant': ('hidden constant ' + initial, True, 0),
    'strong-mutable': ('hidden global ' + initial, True, 0),
}
for name, (definition, old_closed, added) in cases.items():
    ir = out / (name + '.ll')
    ir.write_text('target datalayout = "e-m:e-p:64:64-i64:64-i128:128-n32:64-S128"\n'
                  'target triple = "bpf"\n%struct.cell=type {i64}\n%struct.links=type {ptr,i64}\n'
                  '@target=hidden global %struct.cell zeroinitializer\n@seed=' + definition + '\n'
                  'define void @set(ptr %p) {\nstore ptr @target,ptr %p\n'
                  '%n=getelementptr %struct.links,ptr %p,i32 0,i32 1\nstore i64 7,ptr %n\nret void\n}\n')
    original = ir.read_bytes()
    for arm, tool in [('before', args.baseline), ('after', args.tool)]:
        prefix = out / (name + '-' + arm)
        run(name + '-' + arm, [tool.resolve(), '--input', ir, '--btf', out / 'reference.o',
                               '--table', str(prefix) + '.scalar', '--report', str(prefix) + '.sites',
                               '--pointer-table', str(prefix) + '.pointers', '--nullability', str(prefix) + '.nulls',
                               '--field-hints', str(prefix) + '.hints', '--postconditions', str(prefix) + '.post',
                               '--construction-calls', str(prefix) + '.construction', '--complete-image'])
    assert ir.read_bytes() == original
    before, after = (out / (name + '-' + arm) for arm in ('before', 'after'))
    unchanged = ('.scalar', '.sites', '.pointers', '.post', '.construction', '.hints.writers.tsv.arguments.tsv', '.hints.writers.tsv')
    for suffix in unchanged:
        assert Path(str(before) + suffix).read_bytes() == Path(str(after) + suffix).read_bytes(), (name, suffix)
    old, new = (records(Path(str(p) + '.hints.writers.tsv.unknown.tsv')) for p in (before, after))
    assert len(new) - len(old) == added, (name, old, new)
    previous, current = (records(Path(str(p) + '.hints.writers.tsv.fields.tsv')) for p in (before, after))
    old_field = next(r for r in previous if r['type'] == 'links')
    new_field = next(r for r in current if r['type'] == 'links')
    assert (old_field['writer_graph_closed'] == '1') == old_closed, (name, old_field)
    new_closed = old_closed and not added
    assert (new_field['writer_graph_closed'] == '1') == new_closed, (name, new_field)
    assert all(r['read_promotion'] == '0' for r in records(Path(str(after) + '.hints')))
    if name in ('missing-constant', 'missing-weak-constant'):
        old_pointer = next(r for r in records(Path(str(before) + '.nulls')) if r['type'] == 'links')
        new_pointer = next(r for r in records(Path(str(after) + '.nulls')) if r['type'] == 'links')
        assert old_pointer['candidate_nonnull'] == '1' and new_pointer['candidate_nonnull'] == '0'
        assert new_pointer['effective_nullable'] == '1'
    summary.append(dict(case=name, added_obligations=added, old_census_closed=old_closed,
                        new_census_closed=new_closed, unchanged_outputs=len(unchanged), read_promotion=0))
(out / 'summary.json').write_text(json.dumps(summary, indent=2))
print(json.dumps(dict(cases=len(summary), unsupported_closed_censuses_withheld=sum(r['old_census_closed'] and not r['new_census_closed'] for r in summary),
                     unchanged_outputs=sum(r['unchanged_outputs'] for r in summary), read_promotions=0)))
