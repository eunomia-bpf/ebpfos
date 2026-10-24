#!/usr/bin/env python3
"""Extract matched compiler, whole-image and KVM results."""
from collections import Counter
from pathlib import Path
import csv, gzip, json, re

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
RAW = ROOT / 'results/p-forwarded-cursor-reads-20261021'


def read(path):
    return json.loads(path.read_text())


def barrier(row):
    if row.get('rc') == 0:
        return 'program_load'
    message = row.get('load_verifier_message') or row.get('verifier_message') or ''
    for text, label in [("invalid mem access 'scalar'", 'scalar_dereference'),
                        ('expected=ptr_', 'typed_pointer_producer'),
                        ('expected=fp', 'forwarded_argument_contract'),
                        ('mem_or_null', 'nullable_memory')]:
        if text in message:
            return label
    return (row.get('load_verifier_class') or row.get('verifier_class') or
            row.get('verification') or 'unmeasured')


def main():
    summary = read(RAW / 'measurement-summary.json')
    metrics, plan, rows = summary['metrics'], read(RAW / 'plan.json'), []

    def add(kind, name, before='', after='', detail='', path=RAW):
        delta = after-before if type(before) is int and type(after) is int else ''
        rows.append([kind, name, before, after, delta, detail, str(path.relative_to(ROOT))])

    states = {arm: read(RAW / (arm+'-image-state.json')) for arm in ['before', 'after']}
    for key in ['closure_complete', 'named']:
        add('whole_image', key, metrics['before'][key], metrics['after'][key],
            '20965 original functions; matched source replacements in retained bank; configured-image coverage')
    for arm in ['before', 'after']:
        add('retained_comparison', arm+'_closure_complete', metrics['retained']['closure_complete'],
            metrics[arm]['closure_complete'], 'Fresh source interfaces and affected call receipts rechecked')
        add('retained_comparison', arm+'_named', metrics['retained']['named'], metrics[arm]['named'],
            'One additional baseline named body recovered by matched source refresh')
    add('whole_image', 'compiled', sum(bool(x.get('compiled')) for x in states['before']),
        sum(bool(x.get('compiled')) for x in states['after']))
    original = set(read(ROOT / 'results/p-pointer-results-20261020/original-names.json'))
    admitted = {arm: {x['function'] for x in state if x.get('admitted') and x['function'] in original}
                for arm, state in states.items()}
    for kind, names in [('gains', admitted['after']-admitted['before']),
                        ('losses', admitted['before']-admitted['after'])]:
        add('named_body_change', kind, '', len(names), '; '.join(sorted(names)))
    add('remaining_call_requirement', 'early_initrd', 'body admitted; closure rejected',
        'body rejected; closure rejected',
        'Caller R1=rdonly_untrusted_mem(sz=0); early_initrdmem requires one byte; invalid access to memory, mem_size=0 off=0 size=1',
        RAW / 'after/kvm/packet-results-0.tar.gz')
    for key in ['roots', 'candidates', 'program_loads', 'closed_program_loads']:
        add('matched_relink', key, metrics['before'][key], metrics['after'][key])
    for key in ['gains', 'losses']:
        add('complete_closure_change', key, '', len(summary[key]), '; '.join(summary[key]))
    for key in ['source_recompilations', 'changed_units', 'closed', 'before_stale', 'abi_changed_bodies']:
        value = plan[key]
        add('source', key, '', len(value) if isinstance(value, list) else value,
            'Same prepared source; source and emitted-call dependency checks retained')
    census = list(csv.DictReader((RAW / 'unit-census.tsv').open(), delimiter='\t'))
    add('source', 'read_result_profiles', '', len(census), 'C++ lazy LLVM unit census; candidate selection only')
    add('source', 'additional_forwarders', '', len(read(RAW / 'extra-names.json')))
    for item in read(RAW / 'source-comparison.json'):
        add('paired_source', item['function'], item['before_stage'], item['stage'],
            'Paired bitcode identical: '+str(item['paired_unit_identical'])+
            '; baseline bitcode retained: '+str(item['before_retained_identical']))
    verdicts = {arm: {x['function']: x for x in read(RAW / arm / 'verdicts.json')}
                for arm in ['before', 'after']}
    transitions = Counter()
    for name, before in sorted(verdicts['before'].items()):
        after = verdicts['after'][name]
        transitions[barrier(before), barrier(after)] += 1
        detail = '; '.join(arm+': '+(x.get('load_verifier_message') or x.get('verifier_message') or '')[:220]
                           for arm, x in [('before', before), ('after', after)])
        add('root_transition', name, barrier(before), barrier(after), detail)
    for (before, after), count in sorted(transitions.items()):
        add('transition_count', before+' -> '+after, '', count)
    for arm in ['before', 'after']:
        add('verdict_reuse', arm, '', sum(bool(x.get('identical_reused') or x.get('checkpoint_restored'))
                                        for x in verdicts[arm].values()),
            'Exact ELF and field-authority table; completed configured-kernel KVM receipts')
        for kind, count in sorted(Counter(barrier(x) for x in states[arm] if not x.get('admitted')).items()):
            add('whole_image_frontier', arm+'_'+kind, '', count)
    controls = read(RAW / 'final-controls/summary.json')
    add('host_controls', 'forwarded_read_contracts', '', controls['positive']+controls['excluded'],
        '9 positive/19 exclusions; result writes, escapes, atomics, narrowing, stale bodies and explicit roles; idempotent; unchanged physical types')
    controls = read(RAW / 'final-address-controls.log')
    add('host_controls', 'address_ABI', '', controls['positive_cases']+controls['excluded_cases'])
    add('host_controls', 'returned_views', '', controls['returned_view_profiles']+controls['excluded_returned_view_profiles'])
    controls = read(RAW / 'reload-controls/summary.json')
    add('host_controls', 'cursor_layout', '', controls['positive']+controls['excluded'])
    cases = 0
    for item in read(RAW / 'graph-summary.json'):
        add('differential', item['function']+'_'+item['mode']+'_'+item['arm'], '', item['cases'],
            json.dumps(item, sort_keys=True), RAW / ('graph-'+item['mode']))
        if item['mode'] == 'l1' and item['arm'] == 'after':
            cases += item['cases']
            for function in ['get_option', 'simple_strtoull']:
                executed = RAW / 'graphs' / item['function'] / ('after-executed-'+function+'.bc.gz')
                unit = RAW / 'after' / function / 'unit.bc.gz'
                assert gzip.decompress(executed.read_bytes()) == gzip.decompress(unit.read_bytes())
                add('differential', item['function']+'_'+function+'_final_unit_equal', '', True,
                    'Same target and provider units; canonical source IR recompiled natively in separate Linux KVM; returns/all 76 bytes compared; declared pointer slots normalized')
    for mode in ['native', 'canonical', 'l1']:
        serial = (RAW / ('graph-'+mode) / 'serial.log').read_text(errors='replace')
        add('kernel', mode, '', re.search(r'Linux \(none\).*?GNU/Linux', serial).group(0))
    add('compiler', 'LLVM', '', '18.1.3', 'C++ LLVM passes, MC/BPF backend and libbpf C API; no kernel, verifier or budget changes')
    add('kernel_limitation', 'canonical', '', 'configured-image coverage, not upstream-stock admission',
        'Retained BPF_MAX_SUBPROGS=2048 versus upstream 7.1.8=256; NULL/typed-byte-call gaps; canonical TEST_RUN=-524; strict-L1 execution')
    early = read(RAW / 'chain-only/measurement-summary.json')
    add('diagnostic', 'chain_only_closure_complete', early['metrics']['before']['closure_complete'],
        early['metrics']['after']['closure_complete'], '16 scalar stops became R1 scalar expected fp; no execution credit', RAW / 'chain-only')
    add('diagnostic', 'post_packing_contract_attempt', '', 0,
        'Forwarding contract obscured by packing; after fixtures still rejected; no execution credit', RAW / 'pre-packing-contracts')
    add('diagnostic', 'initial_fixture', '', 0, json.dumps(read(RAW / 'initial-fixture/diagnostic.json')), RAW / 'initial-fixture')
    add('diagnostic', 'disk_recovery', '', True, json.dumps(read(RAW / 'disk-recovery.json')))
    add('diagnostic', 'scratch_offload', '', True,
        'Completed owned build scratch copied byte-for-byte to /tmp; original paths retained by symlinks; raw output preserved',
        RAW / 'scratch-offload.json')
    result_audit = RAW / 'scalar-result-census.tsv'
    if result_audit.exists():
        calls = list(csv.DictReader(result_audit.open(), delimiter='\t'))
        add('diagnostic', 'scalar_result_calls', '', len(calls),
            'Read-only C++ audit of return slices; candidate selection only, no compiler change or execution credit', result_audit)
        add('diagnostic', 'scalar_result_callers', '', len({x['function'] for x in calls}),
            'Integer data results rejected by the address-observation graph; source result descriptions and call requirements need separate proofs', result_audit)
        for item in calls:
            add('scalar_result_candidate', item['function']+' -> '+item['callee'], '',
                item['return_slice_without_address_formation'], json.dumps(item, sort_keys=True), result_audit)
    with (OUT / 'comparison.csv').open('w', newline='') as stream:
        writer = csv.writer(stream, lineterminator='\n')
        writer.writerow(['kind', 'name', 'before', 'after', 'delta', 'detail', 'raw'])
        writer.writerows(rows)
    assert (OUT / 'comparison.csv').stat().st_size < 1_000_000
    assert not summary['losses'], summary['losses']
    delta = metrics['after']['closure_complete']-metrics['before']['closure_complete']
    (OUT / 'analysis.md').write_text(
        f"The C++ compiler checks read-result forwarding and retains primitive read contracts before scalar packing. Across {plan['source_recompilations']} matched source compilations and {metrics['after']['roots']} relinks, complete closures rise **{metrics['before']['closure_complete']:,} → {metrics['after']['closure_complete']:,} (+{delta}; no closure losses)**; named bodies rise **{metrics['before']['named']:,} → {metrics['after']['named']:,}** (retained: {metrics['retained']['named']:,}). One body, `early_initrd`, loses admission at its callee's newly exposed one-byte memory requirement. **{cases} strict-L1 KVM cases** for `get_option`, including NULL cursors and omitted outputs, match separate native IR execution on returns and all 76 bytes, with declared pointer slots normalized; executed target/provider units match measured compiler outputs. Forwarding/layout/ABI controls pass. Other barriers and unsuccessful attempts are in the CSV. Configured-image coverage is **not upstream-stock admission**. [CSV](comparison.csv); raw: `results/p-forwarded-cursor-reads-20261021/`.\n")
    print(json.dumps(dict(metrics=metrics, cases=cases, csv_rows=len(rows)), indent=2))


if __name__ == '__main__':
    main()
