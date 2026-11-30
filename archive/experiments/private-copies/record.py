"""Write the isolation-tree before/after record of the private-copy change.

usage: python3 archive/experiments/private-copies/record.py --scratch DIR --tree TREE
Reads the scratch results (code_bytes.py JSON, compare_bodies summaries,
performance extracts, causes.py summaries, the export receipt) and writes
small tables next to this script: tree.csv, after-cause-counts.csv,
compare-bodies.csv, performance.csv and export-failures.csv.
"""
import argparse
import csv
import glob
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--scratch', type=Path, required=True)
    parser.add_argument('--tree', type=Path, required=True)
    args = parser.parse_args()
    s = args.scratch
    rows = [json.loads((s/name).read_text()) for name in ('tree-before.json', 'tree-after.json')]
    keys = sorted({key for row in rows for key in row})
    with open(HERE/'tree.csv', 'w') as stream:
        writer = csv.DictWriter(stream, keys, lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    (HERE/'after-cause-counts.csv').write_text((s/'after-summary/cause-counts.csv').read_text())
    with open(HERE/'compare-bodies.csv', 'w') as stream:
        stream.write('image,aot_functions,aot_entries,functions_differing,entries_differing,'
                     'missing_instructions,extra_instructions,uneven_orc_copies,uneven_ex_table_copies\n')
        for label in ('before', 'after'):
            summary = json.loads((s/f'compare-{label}/summary.json').read_text())
            uneven = summary['copies_with_uneven_records']
            stream.write(','.join(str(value) for value in (
                label, summary['aot_functions'], summary['aot_entries'], summary['functions_differing'],
                summary['entries_differing'], sum(summary['entries_missing_by_instruction'].values()),
                sum(summary['entries_extra_by_instruction'].values()), uneven.get('.orc_unwind_ip', 0),
                uneven.get('__ex_table', 0)))+'\n')
    with open(HERE/'performance.csv', 'w') as stream:
        stream.write('image,workload,metric,median_compiled_native,minimum,maximum,compiled_slower_pairs\n')
        for label in ('before', 'after'):
            for row in csv.DictReader(open(s/f'perf-{label}/summary/current-paired.csv')):
                stream.write(','.join([label, row['workload'], row['metric'], row['median_compiled_native'],
                                       row['minimum'], row['maximum'], row['candidate_slower_pairs']])+'\n')
    copies = {}
    for row in csv.DictReader(open(s/'all/copies.tsv'), delimiter='\t'):
        copies[row['unit']] = copies.get(row['unit'], 0)+1
    units = {row['function']: row['name'] for row in json.loads((args.tree/'src/index.json').read_text())}
    before = {}
    for path in glob.glob(str(HERE.parents[2]/'experiments/measure/rungs/04-isolation/2026-11-10-00*.csv')):
        for row in csv.DictReader(open(path)):
            if row['record'] == 'function':
                before[row['function']] = row['tier']
    receipt = json.loads((args.tree/'inputs/export/receipt.json').read_text())
    with open(HERE/'export-failures.csv', 'w') as stream:
        stream.write('function,reason,tier_before,copies_before\n')
        for failure in sorted(receipt['failures'], key=lambda item: item['function']):
            stream.write(','.join([failure['function'], failure['reason'].splitlines()[0].replace(',', ';')[:100],
                                   before.get(failure['function'], ''),
                                   str(copies.get(units.get(failure['function']), 0))])+'\n')


if __name__ == '__main__':
    main()
