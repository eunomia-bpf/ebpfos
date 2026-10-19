#!/usr/bin/env python3
"""Keep repeat costs beside actual code counts, separately for each protocol."""
import argparse
import csv
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROFILES = ['primary', 'supplement', 'task', 'arrivals', 'percpu', 'kernfs',
    'syscall-more', 'timers', 'isolated-core', 'jitpack', 'serio',
    'serial-controls', 'witnesses', 'nofault', 'queries', 'identities', 'file-core', 'vma-serial', 'verifier-state', 'reg-not-init', 'signal-layout', 'tnum', 'file-ref', 'shmem', 'catalog', 'atime-input', 'kept-entries']
COUNTS = ['machine_instructions', 'machine_bytes', 'call_instructions',
    'native_boundary_edges', 'jit_loop_check_edges', 'root_checked_read_calls',
    'root_checked_write_calls', 'root_explicit_null_guards',
    'root_loop_state_mentions', 'root_loop_frame_bytes']


def read(path):
    return list(csv.DictReader(path.read_text().splitlines()))


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--root', type=Path, default=HERE)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--largest', type=int, default=3)
    args = parser.parse_args()
    repaired = {'serio', 'serial-controls', 'witnesses', 'nofault', 'queries', 'identities', 'file-core', 'vma-serial', 'verifier-state', 'reg-not-init', 'signal-layout', 'tnum', 'file-ref', 'shmem', 'catalog', 'atime-input', 'kept-entries'}
    affected = {r['function'] for r in read(args.root/'native-result-width/affected-components.csv')
                if int(r['native_results_normalized'])}
    values = []
    for profile in PROFILES:
        directory = args.root/('scale-'+profile)
        costs = [r for r in read(directory/'scale-functions.csv') if r['delta_ns']]
        costs.sort(key=lambda r: -float(r['delta_ns']))
        code = read(directory/'scale-code-counts.csv')
        repeats = read(directory/'scale-function-repeats.csv')
        for rank, cost in enumerate(costs[:args.largest], 1):
            name = cost['function']
            for repeat in (r for r in repeats if r['function'] == name):
                row = dict(profile=profile, profile_rank=rank, **repeat)
                row['includes_native_result_width_repair'] = int(profile in repaired)
                row['selected_graph_affected_by_width_repair'] = int(name in affected)
                row['code_table'] = 'scale-'+profile+'/scale-code-counts.csv'
                copies = [r for r in code if r['function'] == name and r['repeat'] == repeat['repeat']]
                for form in ['native', 'compiled']:
                    actual = [r for r in copies if r['form'] == form]
                    row[form+'_code_copies'] = len(actual)
                    for field in COUNTS:
                        counts = [int(r[field]) for r in actual if r[field]]
                        row[form+'_'+field+'_min'] = min(counts) if counts else ''
                        row[form+'_'+field+'_max'] = max(counts) if counts else ''
                values.append(row)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open('w') as stream:
        writer = csv.DictWriter(stream, list(values[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(values)
    print(f'{len(values)} repeat rows; {len(PROFILES)} separate protocols; no new execution')


if __name__ == '__main__':
    main()
