#!/usr/bin/env python3
"""Extract qualified read-only record contracts, coverage and execution scope."""
from pathlib import Path
import collections
import csv
import json
import re
import sys

ROOT = Path(__file__).resolve().parents[3]
RAW = ROOT / 'results/p-qualified-reader-objects-20261022'
OUT = Path(__file__).resolve().parent
rows = []


def add(kind, function='', before='', after='', detail='', evidence=''):
    rows.append(dict(kind=kind, function=function, before=before, after=after,
                     detail=detail, evidence=evidence))


summary = json.loads((RAW / 'measurement-summary.json').read_text())
for key in ['closure_complete', 'named']:
    add('whole_image', key, summary['metrics']['before'][key],
        summary['metrics']['after'][key], evidence='measurement-summary.json')
    add('baseline_refresh', key, summary['metrics']['retained'][key],
        summary['metrics']['before'][key])
add('whole_image', 'compiled_units', 15341, 15341, '20,965 original image functions')
add('compiler_rule', detail='Recover inferred read-only record contracts through const/typedef views and complete unions. Existing scalar-read/use and required-object proofs remain mandatory; source types, mutable-storage rules and instructions are unchanged. No per-function cases or verifier changes.')
direct = json.loads((RAW / 'census-events.json').read_text())
potential = json.loads((RAW / 'potential-events.json').read_text())
assert len(direct) == 281 and len(potential) == 1920
add('census', 'units_read', after=15341, detail='Read-only C++ LLVM IR scans')
add('census', 'standalone_eligible', after=len(direct), detail='281 units; source eligibility is not admission')
add('census', 'potential_interfaces', after=len(potential), detail='1,919 units; physical and retained source prototypes, including one generated helper')
for x in direct:
    add('standalone_eligible', x['function'], after=x['id'], evidence='census-events.json')
for x in potential:
    add('potential_source_interface', x['function'], after=x['id'], evidence='potential-events.json')
add('census_correction', '__bpf_dynptr_data_rw', detail='Standalone eligibility missed a read-only contract revealed by composed callees. Retained-source-prototype scan expands paired relinks from 325 to 983; no missing root is silently credited.')
paired = {arm: {x['function']: x for x in json.loads((RAW / arm / 'verdicts.json').read_text())}
          for arm in ['before', 'after']}
assert len(paired['before']) == len(paired['after']) == 983
for name in sorted(paired['before']):
    a, b = paired['before'][name], paired['after'][name]
    add('paired_root', name,
        a.get('load_verifier_message') or a.get('verifier_message') or a['verification'],
        b.get('load_verifier_message') or b.get('verifier_message') or b['verification'],
        detail='id=' + str(a['id']), evidence='before/verdicts.json;after/verdicts.json')
add('paired_relinks', after=983, detail='841 loadable objects per arm; 136 component-link and 6 linked-codegen refusals retained')
for arm, expected in [('before', 608), ('after', 142)]:
    count = len(list((RAW / arm / 'partial').glob('*.json')))
    assert count == expected
    add('fresh_kvm_loads', arm, after=count, detail='Remaining verdicts reused only for identical ELF and field authority', evidence='verify.log;verify-expanded.log')
    for stop, count in summary['metrics'][arm]['stops'].items():
        add('paired_first_stop', stop, after=count, detail=arm)
    add('complete_program_loads', arm, after=summary['metrics'][arm]['program_loads'],
        detail='578 loads versus 575 named-root first-stop admissions: three linkage-only loads lack named-root proof')
for kind, names in json.loads((RAW / 'evidence-delta.json').read_text()).items():
    add('evidence_delta_count', kind, after=len(names))
    for name in names:
        add(kind, name, evidence='evidence-delta.json')
reg = paired['after']['regs_exact']
assert reg['rc'] == -22 and reg['own_body_verdict'] == 'admitted' and reg['failed_subprogram'] == 'check_ids'
add('body_admission_only', 'regs_exact', 'own body rejected', 'own body admitted',
    'Whole ELF still rejected; closure and execution credit are zero. Next stop: ' + reg['load_verifier_message'], 'after/verdicts.json')
controls = (RAW / 'controls.log').read_text().splitlines()
assert 'SCALAR_OBJECT_READERS controls=34 instructions_unchanged=1 source_types_unchanged=1 no_llvm_nonnull=1 idempotent=1' in controls
control_rows = [line.split(',') for line in controls if line.endswith(',pass')]
assert len(control_rows) == 34
for name, changed, verdict in control_rows:
    add('compiler_control', name, after=verdict, detail='contract changed=' + changed, evidence='controls.log')
add('compiler_controls', after=34, detail='Source types and instruction identities unchanged; no LLVM nonnull assertion; idempotent. Mutable const, writes, pointer loads/escapes, annotations, conditional/unknown accesses and explicit contracts remain excluded.')
identity = json.loads((RAW / 'code-identity.json').read_text())
assert len(identity) == 841 and sum(x['source_text_equal'] for x in identity) == 839
assert {x['id'] for x in identity if not x['source_text_equal']} == {9013, 20651}
for x in identity:
    add('source_text_identity', str(x['id']), after=x['source_text_equal'],
        detail=json.dumps(x['changed_sections']), evidence='code-identity.json')
add('changed_source_text', '__bpf_dynptr_data_rw;radix_tree_tagged', after=2,
    detail='Aggregate .text differs after normal contract-driven linkage/code generation; regs_exact .text is identical. Synthetic entry sections are separate.')
comparisons = 0
for cohort in ['readonly', 'radix']:
    for x in json.loads((RAW / ('graph-' + cohort + '-summary.json')).read_text()):
        if x['cases']:
            assert x['return_and_all_bytes_equal'] and not x['internal_pointer_slots_normalized']
            comparisons += x['cases']
        add('native_bpf_comparison' if x['cases'] else 'fixture_load', x['function'],
            after=x['cases'], detail=json.dumps(x, sort_keys=True),
            evidence='graph-' + cohort + '-' + x['mode'] + '/' + x['function'] + '-' + x['arm'] + '.execution')
assert comparisons == 16384
add('native_bpf_cases', after=comparisons, detail='Two already-admitted controls, each 4,096 inputs per arm; original native Linux runs separately; returns and all 16 object bytes equal, without pointer normalization. No execution claim for regs_exact.')
add('differential_scope', 'timespec64_to_jiffies', detail='Varied signed/time64 seconds bit patterns and valid nanoseconds 0..999,999,999; finite controls, not an unbounded proof')
add('differential_scope', 'radix_tree_tagged', detail='All three source-valid tags 0..2 with varied 32-bit xa_flags, including single-bit cases; other root bytes zero. Finite controls, not an unbounded proof.')
for x in json.loads((RAW / 'installed-integration.json').read_text()):
    assert x['linked_bitcode_identical']
    add('installed_linker', x['fixture'], after=True, evidence='installed-integration.json')
sys.path.insert(0, str(ROOT / 'experiments/wk-whole-kernel'))
from native_dependencies import ebpf_callees
graph = {x['function']: x for x in csv.DictReader((ROOT / 'results/p-entry-contracts-20261020/functions.tsv').open(), delimiter='\t')}
for arm in ['before', 'after']:
    state = json.loads((RAW / (arm + '-image-state.json')).read_text())
    closed = {x['function'] for x in state if x['compiled']}
    while True:
        available = {n for n in closed if n in graph and set(ebpf_callees(graph[n])) <= closed}
        if available == closed:
            break
        closed = available
    frontier = collections.Counter()
    for x in state:
        if x['function'] not in closed or x['admitted']:
            continue
        message = x.get('load_verifier_message') or x.get('verifier_message') or 'no recorded diagnostic (' + x.get('verification', 'unknown') + ')'
        frontier[re.sub(r'\b\d+\b', 'N', re.sub(r'R\d+', 'R', message))] += 1
    for stop, count in frontier.most_common(20):
        add(arm + '_closed_source_frontier', stop, after=count)
add('open_problem', 'pointer_context', detail='Largest remaining scalar dereferences and typed-pointer classes require actual source/context provenance; const or union shape grants no dereference or write authority.')
add('open_problem', 'check_ids', detail='Mutable bpf_idmap full-record transport reaches a 4,808-byte field-span refusal. No invented writer contract, forced linkage or native replacement.')
add('coverage_kernel', 'Linux 7.1.8 #10', detail='Canonical coverage retains legacy MAX_SUBPROGS=2048 versus upstream 256; upstream-stock admission remains open', evidence='graph-readonly-canonical/serial.log')
add('execution_kernel', 'Linux 7.1.8 #6', detail='Actual BPF execution with a separate native Linux #10 oracle; execution image differs from source build', evidence='graph-radix-l1/serial.log')
add('excluded_host_setup', detail='Missing census include, missing snapshot test source and initial census launch before its build retained as host diagnostics; no KVM or gain credit', evidence='census-build-missing-include.log;control-build-missing-source.log;census-before-build.log')
for x in json.loads((RAW / 'publication-snapshot-repair.json').read_text()):
    add('publication_snapshot_repair', x['path'], after=x['verified_sha256'], detail='Earlier queued new-file step retains its exact verified bytes; later shared edits remain live and belong to this separate step.', evidence='publication-snapshot-repair.json')
for x in json.loads((RAW / 'publication-patch-check.json').read_text()):
    assert x['patch_check']
    add('publication_patch_check', x['path'], after=True, detail='Earlier new-file patch applies in a plain scratch directory; no shared index or worktree edit', evidence='publication-patch-check.json')
add('git_publication', after='blocked', detail='Existing empty .git/index.lock; never removed; one separate commit/push queued for this verified step')
with (OUT / 'comparison.csv').open('w', newline='') as f:
    writer = csv.DictWriter(f, fieldnames=['kind', 'function', 'before', 'after', 'detail', 'evidence'], lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
assert (OUT / 'comparison.csv').stat().st_size <= 1_000_000
(OUT / 'analysis.md').write_text('The compiler now recovers inferred read-only record interfaces through const/typedef views and complete unions, retaining source types, instructions and the existing scalar-access proof. **983 paired relinks and 750 fresh KVM loads gain one admitted body, `regs_exact`: 3,401 bodies, 3,234 complete closures (+0), and 15,341/20,965 compiled units**, with no losses or baseline corrections. Its closure remains rejected in `check_ids` at a 4,808-byte field span; `regs_exact` has no execution credit. The standalone census found 281 eligible functions; retained source prototypes exposed composition-dependent cases and expanded the relink cohort. All 34 compiler controls and **16,384 separate native/eBPF KVM comparisons of existing `timespec64_to_jiffies` and `radix_tree_tagged` controls** pass; installed linker outputs match. Scalar provenance, typed contexts and boot remain open. Coverage uses Linux 7.1.8 #10 with its legacy subprogram limit; execution uses #6 and a separate native oracle, so upstream-stock admission remains open. Raw: `results/p-qualified-reader-objects-20261022/`. The existing git index lock blocks commit/push. [CSV](comparison.csv).\n')
print(len(rows), 'rows,', (OUT / 'comparison.csv').stat().st_size, 'bytes')
