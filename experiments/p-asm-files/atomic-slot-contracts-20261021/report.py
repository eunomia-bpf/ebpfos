#!/usr/bin/env python3
"""Extract the exchange-contract relink and KVM evidence without rerunning it."""
from collections import Counter
from pathlib import Path
import csv
import json
import re

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
RAW = ROOT / 'results/p-atomic-slot-contracts-20261021'


def read(path):
    return json.loads(path.read_text())


def stop(row):
    return row.get('load_verifier_class') or row.get('verifier_class') or row.get('verification') or 'no_named_root_verdict'


def main():
    summary = read(RAW / 'measurement-summary.json')
    metrics = summary['metrics']
    plan = read(RAW / 'plan.json')
    rows = []

    def add(kind, name, before='', after='', detail='', path=RAW):
        delta = after - before if type(before) is int and type(after) is int else ''
        rows.append([kind, name, before, after, delta, detail, str(path.relative_to(ROOT))])

    for key in ['closure_complete', 'named']:
        add('whole_image', key, metrics['before'][key], metrics['after'][key],
            '20965 original functions; configured-image coverage; matched receipts')
    for key in ['roots', 'candidates', 'program_loads', 'closed_program_loads']:
        add('matched_relink', key, metrics['before'][key], metrics['after'][key])
    counts = {}
    for arm in ['before', 'after']:
        state = read(RAW / (arm + '-image-state.json'))
        add('whole_image', 'compiled_' + arm, '', sum(bool(x.get('compiled')) for x in state))
        counts[arm] = Counter(stop(x) for x in state if not x.get('admitted'))
    for key in sorted(set(counts['before']) | set(counts['after']), key=str):
        add('whole_image_stop', str(key), counts['before'][key], counts['after'][key])
    add('closure_changes', 'gained', '', len(summary['gains']), '; '.join(summary['gains']))
    add('closure_changes', 'lost', '', len(summary['losses']), '; '.join(summary['losses']))
    for arm in ['before', 'after']:
        for row in read(RAW / arm / 'verdicts.json'):
            add('root_' + arm, row['function'], '', stop(row),
                row.get('load_verifier_message') or row.get('verifier_message', ''))
    exchanges = [line.split('\t') for line in (RAW / 'all-exchanges.tsv').read_text().splitlines()]
    assert (RAW / 'all-exchanges.log').read_text().strip() == 'units=15732'
    add('census', 'compiled_units', '', 15732, 'C++ LLVM IR opcode scan', RAW / 'all-exchanges.tsv')
    for key, count in sorted(Counter((x[2], x[3]) for x in exchanges).items()):
        add('census', 'pointer=' + key[0] + ';checked_numeric=' + key[1], '', count)
    comparisons = read(RAW / 'source-comparison.json')
    add('source', 'paired_compilations', '', len(comparisons), 'Same current whole-module prepared source; only types.so differs')
    for x in comparisons:
        add('paired_source', x['function'], x['before_stage'], x['stage'],
            'Final bitcode identical: ' + str(x['paired_unit_identical']))
    add('source', 'changed_units', '', len(plan['changed']), '; '.join(plan['changed']))
    add('source', 'final_pilot_identical', '', all(read(RAW / 'final-pilot-identity.json').values()),
        'Final unit and ELF match the KVM-admitted pilot byte for byte')
    add('source_graph', 'related_roots', '', plan['related'], 'Original M2 closure edges retained')
    for folder, keys in [('exchange-tests', ['accepted', 'excluded']),
                         ('existing-exchange-tests', ['lowered', 'excluded']),
                         ('object-tests', ['controls'])]:
        data = (json.loads((RAW / 'object-tests.log').read_text().strip())
                if folder == 'object-tests' else read(RAW / folder / 'summary.json'))
        add('host_controls', folder, '', sum(data[k] for k in keys), json.dumps(data, sort_keys=True), RAW / folder)
    for arm in ['before', 'after']:
        data = read(RAW / ('strict-' + arm) / 'verdicts.json')
        add('strict_l1', arm + '_root_loads', '', sum(x.get('rc') == 0 for x in data),
            'Separate KVM kernel; original root load, without fixture')
    for x in read(RAW / 'graph-summary.json'):
        add('differential', x['mode'] + '_' + x['arm'], '', x['cases'], json.dumps(x, sort_keys=True))
    add('differential', 'native_source', '', 'unmodified extracted canonical function',
        'llvm-diff passes; native oracle runs separately; all 32 bytes compared without pointer normalization', RAW / 'graphs')
    add('compiler', 'LLVM', '', '18.1.3', 'C++ LLVM passes and MC; libbpf C API; custom bpf-codegen links libLLVM-18', ROOT / 'results/p-prepared-pointer-cohort-20261021/compiler-version.txt')
    for mode in ['canonical', 'l1', 'native']:
        text = (RAW / ('graph-' + mode) / 'serial.log').read_text(errors='replace')
        identity = re.search(r'Linux \(none\).*?GNU/Linux', text).group(0)
        add('kernel', mode, '', identity)
    add('kernel_limitation', 'canonical', '', 'configured image; not upstream-stock admission',
        'BPF_MAX_SUBPROGS=2048 versus upstream 7.1.8=256; retained NULL/typed-byte-call gaps; TEST_RUN=-524, so canonical checks load only')
    add('diagnostic', 'remaining_pointer_stop_cohort', '', 549,
        'C++ source-use census; speculative copy and return probes made no product changes', ROOT / 'results/p-joined-address-inputs-20261021')
    with (OUT / 'comparison.csv').open('w', newline='') as stream:
        writer = csv.writer(stream, lineterminator='\n')
        writer.writerow(['kind', 'name', 'before', 'after', 'delta', 'detail', 'raw'])
        writer.writerows(rows)
    assert (OUT / 'comparison.csv').stat().st_size < 1_000_000
    print(json.dumps(dict(rows=len(rows), metrics=metrics), indent=2))


if __name__ == '__main__':
    main()
