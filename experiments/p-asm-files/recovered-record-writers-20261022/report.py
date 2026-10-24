#!/usr/bin/env python3
"""Extract constructor source-view contracts and their complete coverage delta."""
from pathlib import Path
import collections
import csv
import json
import re
import sys

ROOT = Path(__file__).resolve().parents[3]
RAW = ROOT / 'results/p-recovered-record-writers-20261022'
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
add('whole_image', 'compiled_units', 15341, 15341, '20,965 original image functions; no new assembly body')
add('compiler_rule', detail='A void formal may retain one consistent complete zero-offset mutable source record view. Reuse the full writer-use proof and mandatory-object proof, then emit the existing checked byte extent at selected entries. Retain logical source ABI, every instruction, NULL-slot and self-link checks; no function names, replacements, LLVM nonnull fact or verifier changes.')
potential = json.loads((RAW / 'potential-events.json').read_text())
assert len(potential) == 29
for x in potential:
    add('potential_source_view', x['function'], after=x['extent'],
        detail=f"unit={x['id']} argument={x['argument']}; eligibility is not admission", evidence='potential-events.json')
for line in (RAW / 'final-census.tsv').read_text().splitlines():
    ident, name, changed = line.split('\t')
    add('eligible_source_view', name, after=changed, detail='unit=' + ident, evidence='final-census.tsv')
add('census', 'units_read', after=15341, detail='Read-only C++ scans; final stricter rule checked across all 29 potential units')
add('rejected_probe', 'union_scalar_writer', after=0, detail='No eligible image functions; candidate remains outside product', evidence='results/p-union-record-writers-20261022/census.log')
add('rejected_probe', 'rerun_existing_byte_writer_proof', after=0, detail='No new eligible image functions; candidate remains outside product', evidence='results/p-composed-byte-writers-20261022/census.log')
frontier_raw = ROOT / 'results/p-entry-frontier-20261022'
frontier_summary = json.loads((frontier_raw / 'measurement-summary.json').read_text())
assert frontier_summary['roots'] == frontier_summary['fresh_loads'] == 128
assert not any(frontier_summary[x] for x in ['body_gains', 'body_losses', 'closure_gains', 'closure_losses'])
add('baseline_diagnostic_refresh', after=128, detail='128 complete-source roots with no retained diagnostic; all 128 fresh loads reject, no body or closure correction', evidence='results/p-entry-frontier-20261022/measurement-summary.json')
for x in json.loads((frontier_raw / 'after/verdicts.json').read_text()):
    add('refreshed_root', x['function'], 'no retained diagnostic',
        x.get('load_verifier_message') or x.get('verifier_message') or x['verification'],
        evidence='results/p-entry-frontier-20261022/after/verdicts.json')
for stop, count in frontier_summary['stops'].items():
    add('refreshed_first_stop', stop, after=count)
paired = {arm: {x['function']: x for x in json.loads((RAW / arm / 'verdicts.json').read_text())}
          for arm in ['before', 'after']}
assert len(paired['before']) == len(paired['after']) == 68
for name in sorted(paired['before']):
    a, b = paired['before'][name], paired['after'][name]
    add('paired_root', name,
        a.get('load_verifier_message') or a.get('verifier_message') or a['verification'],
        b.get('load_verifier_message') or b.get('verifier_message') or b['verification'],
        detail='id=' + str(a['id']), evidence='before/verdicts.json;after/verdicts.json')
add('paired_relinks', after=68, detail='53 loadable objects per arm; 10 component-link and 5 linked-codegen refusals retained')
for arm, expected in [('before', 5), ('after', 2)]:
    count = len(list((RAW / arm / 'partial').glob('*.json')))
    assert count == expected
    add('fresh_kvm_loads', arm, after=count, detail='Other verdicts reused only for identical ELF and field authority', evidence='verify.log;verify-expanded.log')
    for stop, count in summary['metrics'][arm]['stops'].items():
        add('paired_first_stop', stop, after=count, detail=arm)
for kind, names in json.loads((RAW / 'evidence-delta.json').read_text()).items():
    add('evidence_delta_count', kind, after=len(names))
    for name in names:
        add(kind, name, evidence='evidence-delta.json')
for name, source, extent in [('init_once', 'fs/inode.c', 504), ('init_once.16116', 'fs/tracefs/inode.c', 536)]:
    assert paired['after'][name]['rc'] == 0
    add('gained_complete_closure', name, 'unsized void pointer', 'admitted',
        f'{source}; checked input extent={extent}; complete program load, independently verified body and execution', 'after/verdicts.json')
controls = (RAW / 'controls.log').read_text().splitlines()
assert 'RECOVERED_RECORD_WRITERS controls=27 instructions_unchanged=1 logical_source_unchanged=1 no_llvm_nonnull=1 idempotent=1' in controls
tests = [line.split(',') for line in controls if line.endswith(',pass')]
assert len(tests) == 27
for name, extent, verdict in tests:
    add('compiler_control', name, after=verdict, detail='extent=' + extent, evidence='controls.log')
add('compiler_controls', after=27, detail='Instruction identities and retained logical prototype unchanged; no LLVM nonnull; idempotent. Conflicting, missing, shifted, const and foreign-address-space views, optional objects, escapes, external writes, unknown calls and explicit profiles remain excluded. Existing closed read-only pointee graphs retain their independent access checks.')
identity = json.loads((RAW / 'code-identity.json').read_text())
assert len(identity) == 53 and all(x['source_text_equal'] for x in identity)
for x in identity:
    add('source_text_identity', str(x['id']), after=True, detail=json.dumps(x['changed_sections']), evidence='code-identity.json')
final = json.loads((RAW / 'final-qualification-identity.json').read_text())
assert len(final) == 53
for x in final:
    assert x['elf_identical'] and x['field_authority_identical']
    add('final_compiler_identity', str(x['id']), after=True, detail='Final address-space controls retain byte-identical tested ELFs and field authority', evidence='final-qualification-identity.json')
cases = 0
for x in json.loads((RAW / 'graph-constructors-summary.json').read_text()):
    if x['cases']:
        assert x['arm'] == 'after' and x['return_and_all_bytes_equal'] and x['internal_pointer_slots_normalized']
        cases += x['cases']
    add('native_bpf_comparison' if x['cases'] else 'fixture_load', x['function'], after=x['cases'],
        detail=json.dumps(x, sort_keys=True), evidence='graph-constructors-' + x['mode'] + '/' + x['function'] + '-' + x['arm'] + '.execution')
assert cases == 8192
add('native_bpf_cases', after=cases, detail='4,096 inputs for each gained constructor; original functions run in separate native Linux. Every 504/536 object byte agrees after declared internal pointer slots are normalized to allocation identity and offset.')
add('differential_scope', detail='All 256 dirty-byte fills plus four independently varied 64-bit regions. Finite tests; no invalid native input execution, guessed caps, pointer dereference oracle or replacement body.')
negative = json.loads((RAW / 'undersized-summary.json').read_text())
assert len(negative) == 4
for x in negative:
    assert x['load_only'] and x['rc'] == 6 and 'Caller passes invalid args' in x['diagnostic']
    add('undersized_load_only', x['function'], x['supplied_bytes'], x['required_bytes'],
        detail=x['mode'] + ': ' + x['diagnostic'], evidence='graph-undersized-' + x['mode'] + '/' + x['function'] + '-after.verifier')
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
add('open_problem', 'pointer_context', detail='Scalar dereferences, native typed inputs, field lifetimes, retry loops and execution-context/bootstrap storage remain open; a recovered byte extent grants none of those capabilities.')
add('open_problem', 'bpf_ebpfos_effect_locked_u64_irqsave', detail='Retains unresolved _raw_spin_lock_irqsave; no native coexistence mechanism or replacement added.')
add('coverage_kernel', 'Linux 7.1.8 #10', detail='Canonical image retains legacy MAX_SUBPROGS=2048 versus upstream 256; upstream-stock admission remains open', evidence='graph-constructors-canonical/serial.log')
add('execution_kernel', 'Linux 7.1.8 #6', detail='Actual BPF execution with a separate native Linux #10 oracle; execution image differs from source build', evidence='graph-constructors-l1/serial.log')
add('excluded_host_diagnostics', detail='Initial frontier selection/default and copied-script syntax errors occurred before KVM; a fixture guessed proc_inode instead of source tracefs_inode and stopped before execution. Initial compiler control expected closed pointee reads to refuse, but the existing proof retains their independent checks; corrected controls distinguish reads from writes.', evidence='results/p-entry-frontier-20261022/selection-missing-default.log;results/p-entry-frontier-20261022/verify-initial-syntax.log;prepare-execution-initial-record-name.log;controls-initial-pointee.log')
add('git_publication', after='blocked', detail='Existing empty .git/index.lock; never removed. One separate compiler commit/push queued; no shared staging.')
with (OUT / 'comparison.csv').open('w', newline='') as f:
    writer = csv.DictWriter(f, fieldnames=['kind', 'function', 'before', 'after', 'detail', 'evidence'], lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
assert (OUT / 'comparison.csv').stat().st_size <= 1_000_000
(OUT / 'analysis.md').write_text('Complete source record views now recover checked byte extents for `void *` constructors, preserving their logical prototypes and every instruction. **68 paired relinks and seven fresh KVM loads gain both `init_once` constructors: 3,236 complete closures and 3,403 admitted bodies (+2 each), with 15,341/20,965 compiled units**, no losses or baseline corrections. All 27 compiler controls, **8,192 separate native/eBPF KVM comparisons of every 504/536-byte object**, and four load-only undersized-buffer rejections pass; internal self-links compare by allocation identity/offset, and installed linker outputs match. A 128-root diagnostic refresh gains nothing; union-writer and existing byte-writer probes find no eligible functions. Typed contexts, retry loops, unresolved lock dependencies and boot remain open. Coverage uses Linux 7.1.8 #10’s legacy subprogram limit; execution uses #6 and a separate native oracle, so upstream-stock admission remains open. Raw: `results/p-recovered-record-writers-20261022/`, `results/p-entry-frontier-20261022/`, `results/p-union-record-writers-20261022/`, `results/p-composed-byte-writers-20261022/`. The existing git index lock blocks commit/push. [CSV](comparison.csv).\n')
print(len(rows), 'rows,', (OUT / 'comparison.csv').stat().st_size, 'bytes')
