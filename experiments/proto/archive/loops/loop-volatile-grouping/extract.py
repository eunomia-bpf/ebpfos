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
    rows = []
    for case in report['cases']:
        row = {key: case[key] for key in ['case', 'shape', 'style', 'steps_per_iteration', 'source_counter_type', 'source_count_mask', 'source_max_groups', 'global_linkage', 'rc', 'errno',
               'comparisons', 'emitted_slots', 'translated_slots', 'callee_slots', 'jit_bytes',
               'observed_calls', 'optimized_ir_calls', 'named_global_safe']}
        row['optimized_callee_arguments'] = case['optimized_callee_arguments']
        row['callee_phi_integer_types'] = ';'.join(case['callee_phi_integer_types'])
        row['callee_icmp_forms'] = ';'.join(case['callee_icmp_forms'])
        ir = gzip.decompress((args.out / (case['case'] + '-optimized-ir.gz')).read_bytes()).decode()
        body = re.search(r'^define[^\n]*@recurrence\([^\n]*\).*?^}', ir, re.M | re.S)[0]
        row['optimized_callee_selects'] = len(re.findall(r'= select i1', body))
        row['optimized_callee_branches'] = len(re.findall(r'^  br ', body, re.M))
        row['optimized_volatile_stores'] = len(re.findall(r'^  store volatile i64 ', body, re.M))
        row['matched_observed_values'] = checks[case['case']].get('matched_observed_values', '')
        row['data_relocation_slots'] = ';'.join(map(str, checks[case['case']].get('data_relocation_slots', [])))
        row['loaded_changed_slots'] = ';'.join(map(str, checks[case['case']].get('loaded_changed_slots', [])))
        row['loaded_matches_except_data_relocations'] = checks[case['case']].get('loaded_matches_except_data_relocations', '')
        row['verdict'] = 'loaded' if case['rc'] == 0 else 'load_failed'
        text = '\n'.join(case['verifier_statistics'])
        stats = re.search(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) '
                          r'total_states (\d+) peak_states (\d+) mark_read (\d+)', text)
        keys = ['processed_insns', 'processed_limit', 'max_states_per_insn', 'total_states',
                'peak_states', 'mark_read']
        row.update(zip(keys, stats.groups() if stats else [''] * len(keys)))
        for key in ['matched_comparisons', 'odd_count_cases', 'even_nonzero_count_cases',
                    'zero_count_cases', 'loaded_callee_matches_emitted',
                    'remainder_0_cases', 'remainder_1_cases', 'remainder_2_cases', 'remainder_3_cases',
                    'remainder_4_cases', 'remainder_5_cases', 'remainder_6_cases', 'remainder_7_cases',
                    'remainder_8_cases', 'remainder_9_cases', 'remainder_10_cases', 'remainder_11_cases',
                    'remainder_12_cases', 'remainder_13_cases', 'remainder_14_cases', 'remainder_15_cases',
                    'remainder_16_cases', 'remainder_17_cases', 'remainder_18_cases', 'remainder_19_cases',
                    'remainder_20_cases', 'remainder_21_cases', 'remainder_22_cases', 'remainder_23_cases',
                    'remainder_24_cases', 'remainder_25_cases', 'remainder_26_cases', 'remainder_27_cases',
                    'remainder_28_cases', 'remainder_29_cases', 'remainder_30_cases', 'remainder_31_cases',
                    'nonzero_group_cases', 'count_above_63_cases', 'maximum_count',
                    'group_0_cases', 'group_1_cases', 'group_2_cases', 'group_3_cases',
                    'group_4_cases', 'group_5_cases', 'group_6_cases', 'group_7_cases']:
            row[key] = checks[case['case']].get(key, '')
        row['recurrence_multipliers'] = ';'.join(case['recurrence_multipliers'])
        row['recurrence_addends'] = ';'.join(case['recurrence_addends'])
        disassembly = gzip.decompress((args.out / (case['case'] + '-disassembly.gz')).read_bytes()).decode()
        callee = disassembly.split('Disassembly of section .text:', 1)[1].split('Disassembly of section raw_tp', 1)[0]
        updates = re.findall(r'^\s*\d+:\s+.*\b([wr]\d+ \+= -?0x1)$', callee, re.M)
        masks = re.findall(r'^\s*\d+:\s+.*\b([wr]\d+ &= 0xff)$', callee, re.M)
        equality_tests = re.findall(r'if ([wr]\d+ (?:==|!=) (?:[wr]\d+|0x[0-9a-f]+)) goto ([+-]0x[0-9a-f]+)', callee)
        row['emitted_64bit_stores'] = len(re.findall(r'\*\(u64 \*\)', callee))
        row['emitted_progress_update'] = ';'.join(updates)
        row['emitted_callee_backward_jumps'] = len(re.findall(r'\bgoto -0x[0-9a-f]+', callee))
        row['emitted_low_byte_test_mask'] = ';'.join(masks)
        row['emitted_callee_equality_tests'] = ';'.join(test + ' goto ' + offset for test, offset in equality_tests)
        row['verifier_log_bytes'] = len(gzip.decompress((args.out / (case['case'] + '-verifier.txt.gz')).read_bytes()))
        pair = (case['mode'] // 4) * 2 + case['mode'] % 2
        row['group_callee_pair_equal'] = report['style_callee_pairs_equal'][pair]
        row['group_caller_pair_equal_before_relocation'] = report['style_caller_pairs_equal_before_relocation'][pair]


        rows.append(row)
    with args.csv.open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    print(f'{len(rows)} rows, {args.csv.stat().st_size} bytes: {args.csv}')


if __name__ == '__main__':
    main()
