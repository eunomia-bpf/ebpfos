#!/usr/bin/env python3
"""Extract key measured counts and verdicts beside the prototype analysis."""
import argparse
import csv
import gzip
import json
import re
from pathlib import Path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--csv', type=Path, required=True)
    args = parser.parse_args()
    report = json.loads(gzip.decompress((args.out / 'results.json.gz').read_bytes()))
    audit = json.loads(gzip.decompress((args.out / 'audit.json.gz').read_bytes()))
    checks = {row['case']: row for row in audit['cases']}
    retries = json.loads(gzip.decompress((args.out / 'stats-results.json.gz').read_bytes()))
    retries = {row['mode']: row for row in retries['cases']}
    rows = []
    for case in report['cases']:
        row = {key: case[key] for key in ['case', 'shape', 'style', 'global_linkage', 'rc', 'errno',
               'comparisons', 'emitted_slots', 'translated_slots', 'callee_slots', 'jit_bytes',
               'observed_calls', 'optimized_ir_calls', 'named_global_safe']}
        row['optimized_callee_arguments'] = case['optimized_callee_arguments']
        row['callee_phi_integer_types'] = ';'.join(case['callee_phi_integer_types'])
        row['verdict'] = 'loaded' if case['rc'] == 0 else 'load_failed'
        text = '\n'.join(case['verifier_statistics'])
        stats = re.search(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) '
                          r'total_states (\d+) peak_states (\d+) mark_read (\d+)', text)
        keys = ['processed_insns', 'processed_limit', 'max_states_per_insn', 'total_states',
                'peak_states', 'mark_read']
        row.update(zip(keys, stats.groups() if stats else [''] * len(keys)))
        for key in ['matched_comparisons', 'odd_count_cases', 'even_nonzero_count_cases',
                    'zero_count_cases', 'loaded_callee_matches_emitted']:
            row[key] = checks[case['case']].get(key, '')
        row['recurrence_multipliers'] = ';'.join(case['recurrence_multipliers'])
        row['recurrence_addends'] = ';'.join(case['recurrence_addends'])
        log = gzip.decompress((args.out / (case['case'] + '-verifier.txt.gz')).read_bytes())
        row['initial_diagnostic'] = case.get('diagnostic', '')
        row['verifier_log_bytes'] = len(log)
        row['verifier_log_capacity'] = 8 * 1024 * 1024
        row['verifier_log_saturated'] = len(log) == row['verifier_log_capacity'] - 1
        retry = retries.get(case['mode'])
        for key in ['rc', 'errno', 'diagnostic', 'verifier_log_bytes']:
            row['stats_retry_' + key] = retry[key] if retry else ''
        retry_stats = None
        if retry:
            retry_stats = re.search(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) '
                                    r'total_states (\d+) peak_states (\d+) mark_read (\d+)',
                                    '\n'.join(retry['verifier_statistics']))
        row.update(zip(['stats_retry_' + key for key in keys],
                       retry_stats.groups() if retry_stats else [''] * len(keys)))
        row['stats_retry_statistics_match_initial'] = (
            all(str(row[key]) == str(row['stats_retry_' + key]) for key in keys) if retry else '')
        retry_log = (gzip.decompress((args.out / f"stats-{case['mode']}-verifier.txt.gz").read_bytes()).decode()
                     if retry else '')
        terminal = re.search(r'The sequence of (\d+) jumps is too complex\.', retry_log)
        timing = re.search(r'verification time (\d+) usec', retry_log)
        row['stats_retry_jump_sequence'] = terminal[1] if terminal else ''
        row['stats_retry_terminal_diagnostic'] = terminal[0] if terminal else ''
        row['stats_retry_verification_usec'] = timing[1] if timing else ''
        if row['verifier_log_saturated']:
            row['named_global_safe'] = ''  # Earlier named checks can be outside the retained tail.
        row['final_verdict'] = ('loaded' if (retry['rc'] if retry else case['rc']) == 0 else 'load_failed')
        if case['rc']:
            # No translated program or JIT was obtained for the initial failures.
            row['translated_slots'] = row['jit_bytes'] = ''
        rows.append(row)
    with args.csv.open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    print(f'{len(rows)} rows, {args.csv.stat().st_size} bytes: {args.csv}')


if __name__ == '__main__':
    main()
