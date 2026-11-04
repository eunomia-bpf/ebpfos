"""A layout-only GEP cannot supply a declaring field writer or value bound."""
import argparse
import csv
import json
import re
from pathlib import Path
import subprocess

parser = argparse.ArgumentParser(description=__doc__)
for option in ('tool', 'baseline', 'out'):
    parser.add_argument('--' + option, type=Path, required=True)
args = parser.parse_args()
out = args.out.resolve()
out.mkdir(parents=True, exist_ok=True)
header = ('struct cell { unsigned long value; };\n'
          'struct links { unsigned long pad; struct cell *value; unsigned long n; struct links *next; };\n'
          'struct prefix { unsigned long prefix_pad; struct cell *foreign; unsigned long count; };\n'
          'struct prefix extra; struct cell target; extern void warning(void);\n')
cases = {
    'prefix-scalar': ('while(p!=end) { p->n=x&7; p=p->next; }', 'count', '7'),
    'prefix-pointer': ('while(p!=end) { p->value=0; p=p->next; }', 'foreign', None),
    'scalar-mask': ('while(p!=end) { p->n=x&7; p=p->next; }', 'n', '7'),
    'scalar-guard': ('if(x>7) __builtin_trap(); while(p!=end) { p->n=x; p=p->next; }', 'n', '7'),
    'warning-continues': ('if(x>7) warning(); while(p!=end) { p->n=x; p=p->next; }', 'n', ''),
    'pointer-null': ('while(p!=end) { p->value=0; p=p->next; }', 'value', None),
    'pointer-live': ('while(p!=end) { p->value=&target; p=p->next; }', 'value', None),
    'atomic-exchange': ('while(p!=end) { __atomic_exchange_n(&p->n,x&7,0); p=p->next; }', 'n', '7'),
    'atomic-add': ('while(p!=end) { __atomic_fetch_add(&p->n,x&7,0); p=p->next; }', 'n', ''),
    'partial': ('while(p!=end) { *(volatile unsigned *)&p->n=1; p=p->next; }', '', None),
    'already-bound': ('p->n=x&7;', '', None),
    'no-debug': ('while(p!=end) { p->n=x&7; p=p->next; }', '', None),
    'no-aggregate-gep': ('while(p!=end) { p->value=0; p=p->next; }', '', None),
}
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
reference.write_text(header + 'struct links sample;\nvoid writer(struct links *p,struct links *end,unsigned long x) {p->n=x;}\n')
run('reference', ['clang-18', '-O1', '-g', '-target', 'bpf', '-c', reference, '-o', out / 'reference.o'])
no_gep_header = header.replace('unsigned long pad; ', '')
no_gep_reference = out / 'reference-no-gep.c'
no_gep_reference.write_text(no_gep_header + 'struct links sample;\nvoid writer(struct links *p,struct links *end,unsigned long x) {p->n=x;}\n')
run('reference-no-gep', ['clang-18', '-O1', '-g', '-target', 'bpf', '-c', no_gep_reference, '-o', out / 'reference-no-gep.o'])
for name, (body, field, maximum) in cases.items():
    source = out / (name + '.c')
    local_header = no_gep_header if name == 'no-aggregate-gep' else header
    source.write_text(local_header + 'void writer(struct links *p,struct links *end,unsigned long x) {' + body + '}\n')
    ir = out / (name + '.ll')
    run(name + '-source', ['clang-18', '-O1', '-g0' if name == 'no-debug' else '-g', '-emit-llvm', '-S', source, '-o', ir])
    if name.startswith('prefix-'):
        member = '2' if name == 'prefix-scalar' else '1'
        text, count = re.subn(r'(getelementptr inbounds )%struct.links(, ptr [^,]+, i64 0, i32 ' + member + r'\b)',
                              r'\1%struct.prefix\2', ir.read_text())
        assert count == 1, (name, count)
        ir.write_text(text)
    original = ir.read_bytes()
    for arm, tool in [('before', args.baseline), ('after', args.tool)]:
        prefix = out / (name + '-' + arm)
        btf = out / ('reference-no-gep.o' if name == 'no-aggregate-gep' else 'reference.o')
        run(name + '-' + arm, [tool.resolve(), '--input', ir, '--btf', btf,
                               '--table', str(prefix) + '.scalar', '--report', str(prefix) + '.sites',
                               '--pointer-table', str(prefix) + '.pointers', '--nullability', str(prefix) + '.nulls',
                               '--field-hints', str(prefix) + '.hints', '--postconditions', str(prefix) + '.post',
                               '--construction-calls', str(prefix) + '.construction', '--complete-image'])
    assert ir.read_bytes() == original
    before, after = (out / (name + '-' + arm) for arm in ('before', 'after'))
    unchanged = ('.scalar', '.sites', '.pointers', '.post', '.construction', '.hints.writers.tsv.arguments.tsv')
    for suffix in unchanged:
        assert Path(str(before) + suffix).read_bytes() == Path(str(after) + suffix).read_bytes(), (name, suffix)
    old_unknown, new_unknown = (records(Path(str(p) + '.hints.writers.tsv.unknown.tsv')) for p in (before, after))
    assert sum(r['count_domain'] == 'all_fields' for r in old_unknown) == sum(r['count_domain'] == 'all_fields' for r in new_unknown), name
    previous, scalar = (records(Path(str(p) + '.hints.writers.tsv')) for p in (before, after))
    old_pointer, pointer = (records(Path(str(p) + '.nulls')) for p in (before, after))
    hints = records(Path(str(after) + '.hints'))
    old_effects, effects = (records(Path(str(p) + '.hints.writers.tsv.effects.tsv')) for p in (before, after))
    old_candidates = [r for r in old_effects if r['effect'] == 'source_aggregate_write']
    candidates = [r for r in effects if r['effect'] == 'source_aggregate_layout_candidate']
    assert [{**r, 'effect': 'source_aggregate_layout_candidate'} for r in old_candidates] == candidates, name
    assert all(r['phase_obligation'] == '1' and r['read_promotion'] == '0' for r in candidates), name
    assert all(r['read_promotion'] == '0' for r in hints), name
    if candidates:
        assert all(r['writer_graph_closed'] == '0' for r in hints), name
    if field in ('n', 'count'):
        assert candidates, name
        old = [r for r in previous if r['function'] == 'writer' and r['field'] == field]
        new = [r for r in scalar if r['function'] == 'writer' and r['field'] == field]
        assert len(old) == 1 and old[0]['maximum'] == maximum and not new, (name, old, new)
    elif field in ('value', 'foreign'):
        assert candidates, name
        old = next(r for r in old_pointer if r['type'] == ('prefix' if field == 'foreign' else 'links') and r['field'] == field)
        new = [r for r in pointer if r['btf_id'] == old['btf_id'] and r['offset'] == old['offset']]
        assert old['writes'] == '1' and (not new or new[0]['writes'] == '0'), (name, old, new)
    elif name in ('already-bound', 'no-debug', 'no-aggregate-gep'):
        assert previous == scalar and old_pointer == pointer
        assert not candidates
    elif name == 'partial':
        assert not any(r['function'] == 'writer' and r['field'] == 'n' for r in scalar)
        assert any(r['reason'] == 'partial_or_unbound_scalar_field' for r in old_unknown)
        assert not any(r['reason'] == 'partial_or_unbound_scalar_field' for r in new_unknown)
    summary.append(dict(case=name, unchanged_tables=len(unchanged), read_promotion=0,
                        all_field_obligations_preserved=True))
(out / 'summary.json').write_text(json.dumps(summary, indent=2))
print(json.dumps(dict(cases=len(summary), unchanged_tables=sum(r['unchanged_tables'] for r in summary), read_promotions=0)))
