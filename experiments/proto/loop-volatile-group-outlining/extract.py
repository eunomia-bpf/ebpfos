#!/usr/bin/env python3
"""Small key CSV beside the analysis; compressed raw remains in results/."""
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
    rows = []
    for case in report['cases']:
        check = checks[case['case']]
        row = {key: case[key] for key in ['case', 'shape', 'grouped', 'global_linkage', 'rc', 'errno',
               'comparisons', 'emitted_slots', 'translated_slots', 'helper_slots', 'caller_slots', 'jit_bytes']}
        row.update(steps_per_iteration=16, source_count_mask=127, source_max_groups=7,
                   verdict='loaded' if case['rc'] == 0 else 'load_failed',
                   function_offsets=';'.join(map(str, case['function_offsets'])),
                   function_names=';'.join(case['function_names']),
                   named_global_safe=';'.join(case['named_global_safe']))
        for name in ['recurrence', 'step', 'group16']:
            fact = case['functions'].get(name, {})
            loaded = check.get('loaded_functions', {}).get(name, {})
            for key in ['emitted_offset', 'slots', 'calls', 'stores', 'volatile_ir_stores', 'step_ir_calls', 'group_ir_calls']:
                row[name + '_' + key] = fact.get(key, 0)
            row[name + '_phi_types'] = ';'.join(fact.get('phi_types', []))
            for key in ['offset', 'slots', 'calls', 'stores']:
                row[name + '_loaded_' + key] = loaded.get(key, '')
        row['loaded_function_sizes_match_emitted'] = check.get('loaded_function_sizes_match_emitted', '')
        row['loaded_call_slots'] = ';'.join(str(call['slot']) for call in check.get('loaded_calls', []))
        row['loaded_call_targets'] = ';'.join(str(call['target']) for call in check.get('loaded_calls', []))
        row['loaded_call_subprog_ids'] = ';'.join(str(call['subprog_id']) for call in check.get('loaded_calls', []))
        row['loaded_call_relative_offsets'] = ';'.join(str(call['relative_offset']) for call in check.get('loaded_calls', []))
        row['loaded_call_offset_targets_match'] = check.get('loaded_call_offset_targets_match', '')
        stats = re.search(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) '
                          r'total_states (\d+) peak_states (\d+) mark_read (\d+)', '\n'.join(case['verifier_statistics']))
        keys = ['processed_insns', 'processed_limit', 'max_states_per_insn', 'total_states', 'peak_states', 'mark_read']
        row.update(zip(keys, stats.groups() if stats else [''] * len(keys)))
        for key in ['matched_comparisons', 'matched_observed_values', 'zero_count_cases',
                    'count_above_63_cases', 'maximum_count', 'native_total_steps',
                    'source_step_call_total', 'source_group_call_total', 'source_max_helper_calls_per_trigger']:
            row[key] = check[key]
        for key in [f'remainder_{i}_cases' for i in range(16)] + [f'group_{i}_cases' for i in range(8)]:
            row[key] = check[key]
        row['verifier_log_bytes'] = len(gzip.decompress((args.out / (case['case'] + '-verifier.txt.gz')).read_bytes()))
        row['helper_linkage_pair_equal'] = report['helper_linkage_pairs_equal'][case['mode'] // 2]
        row['caller_linkage_pair_equal'] = report['caller_linkage_pairs_equal'][case['mode'] // 2]
        pair = (case['mode'] // 4) * 2 + case['mode'] % 2
        row['caller_style_pair_equal_before_relocation'] = report['caller_style_pairs_equal'][pair]
        rows.append(row)
    with args.csv.open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader(); writer.writerows(rows)
    print(f'{len(rows)} rows, {args.csv.stat().st_size} bytes: {args.csv}')


if __name__ == '__main__': main()
