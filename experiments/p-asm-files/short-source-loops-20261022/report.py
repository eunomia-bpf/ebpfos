#!/usr/bin/env python3
"""Extract the short finite-loop batch, preserving all later refusals."""
from pathlib import Path
import csv
import json

ROOT = Path(__file__).resolve().parents[3]
RAW = ROOT/'results/p-scalar-entry-graphs-20261022'
OUT = Path(__file__).resolve().parent
summary = json.loads((RAW/'measurement-summary.json').read_text())
rows = []
def add(kind, function='', before='', after='', detail='', evidence=''):
    rows.append(dict(kind=kind, function=function, before=before, after=after,
                     detail=detail, evidence=evidence))
metrics = summary['metrics']
for name in ['closure_complete', 'named']:
    add('whole_image', name, metrics['before'][name], metrics['after'][name], evidence='measurement-summary.json')
add('whole_image', 'compiled', 15341, 15341, '20,965 original image functions')
add('selection_cutoff', 'proved_backedges', 8192, 1,
    'LLVM ScalarEvolution still proves the bound; original exits and effects remain')
for name in summary['gains']:
    add('complete_closure_gain', name, 0, 1)
for name in summary['losses']:
    add('complete_closure_loss', name, 1, 0)
paired = {arm: {x['function']: x for x in json.loads((RAW/arm/'verdicts.json').read_text())}
          for arm in ['before', 'after']}
for name in sorted(paired['before']):
    a, b = paired['before'][name], paired['after'][name]
    def verdict(x):
        return 'rc='+str(x['rc']) if 'rc' in x else x.get('verification', '')
    add('paired_root', name, verdict(a), verdict(b),
        b.get('load_verifier_message') or b.get('verifier_message') or '', 'after/verdicts.json')
for arm in ['before', 'after']:
    for stop, count in metrics[arm]['stops'].items():
        add('first_stop_count', stop, after=count, detail=arm)
    add('fresh_kvm_loads', arm, after=len(list((RAW/arm/'partial').glob('*.json'))))
for line in (RAW/'loop-census.tsv').read_text().splitlines():
    name, header, maximum, supported = line.split('\t')
    add('source_loop_census', name, after=maximum,
        detail='header='+header+'; supported exit='+supported, evidence='loop-census.tsv')
for row in json.loads((RAW/'closed-rank.json').read_text()):
    add('closed_frontier', row['message'], after=row['count'])
for row in json.loads((RAW/'read-replay-summary.json').read_text()):
    add('existing_read_pass_replay', row['function'], after=row['read_chain_loads'],
        detail='Read-only diagnostic; no pointer capability or write authority supplied')
for row in json.loads((RAW/'controls/summary.json').read_text()):
    add('compiler_control', row['function'], after=row['represented'], detail=row['arm'],
        evidence='controls/summary.json')
for row in json.loads((RAW/'installed-integration.json').read_text()):
    add('installed_compiler', row['function'], after=row['linked_bitcode_identical'],
        detail='Installed and frozen linked fixture bitcode is identical')
comparisons = json.loads((RAW/'graph-summary.json').read_text())
cases = 0
for row in comparisons:
    add('fixture_load' if row.get('load_only') else 'native_bpf_comparison',
        row['function'], after=row['cases'], detail=json.dumps(row, sort_keys=True),
        evidence='graph-'+row['mode'])
    if not row.get('load_only'):
        assert row['return_and_all_bytes_equal']
        cases += row['cases']
for name, histogram in json.loads((RAW/'return-histogram.json').read_text()).items():
    for result, count in histogram.items():
        add('matched_return_histogram', name, count, count,
            'return='+result+'; native versus BPF', 'graph-l1')
for label in ['pnp-execution-evidence', 'fixture-btf-refusal', 'fixture-unnamed-argument-refusal', 'fixture-stale-function-names', 'fixture-packaging-refusal']:
    path = RAW/label/'graph-canonical/verdicts.json'
    if path.exists():
        for name, rc in json.loads(path.read_text()).items():
            add('retained_diagnostic_attempt', name, after=rc, detail=label,
                evidence=str(path.relative_to(RAW)))
add('identity', 'compiler', after='LLVM 18.1.3')
add('fixture_setup', after='BPF_PROG_TYPE_SYSCALL; GPL; named BTF parameters',
    detail='Normal caller ABI lowering and an unused-context entry wrapper; kernel bodies unchanged')
add('identity', 'coverage_image', after='Linux 7.1.8 #10',
    detail='Legacy MAX_SUBPROGS=2048; no verifier changes; upstream-stock admission remains open')
add('identity', 'execution_image', after='Linux 7.1.8 #6', detail='Separate native oracle runs on canonical #10')
with (OUT/'comparison.csv').open('w') as stream:
    writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
    writer.writeheader(); writer.writerows(rows)
assert (OUT/'comparison.csv').stat().st_size <= 1_000_000
before, after = metrics['before'], metrics['after']
assert before['closure_complete'] == metrics['retained']['closure_complete']
assert cases == 8192
(OUT/'analysis.md').write_text(
    f"Removed the 8,192-backedge selection cutoff from LLVM source-bound loop lowering; finite short loops now use the existing iterator representation with their original exits. Twelve paired relinks (13 fresh KVM loads) gain `arg_track_eq` and `btf_name_valid_identifier`: **{before['closure_complete']:,}→{after['closure_complete']:,} complete closures**, {after['named']:,} admitted bodies, and 15,341/20,965 compiled functions, with no losses. Twelve compiler controls and {cases:,} separate native/eBPF KVM comparisons of those unchanged Linux functions pass. Other roots retain their actual pointer, loop and ABI refusals in the [CSV](comparison.csv). Coverage uses Linux 7.1.8 #10 with its legacy subprogram limit; upstream-stock admission remains open. Raw: `results/p-scalar-entry-graphs-20261022/`.\n")
print(len(rows), 'rows;', (OUT/'comparison.csv').stat().st_size, 'bytes')
