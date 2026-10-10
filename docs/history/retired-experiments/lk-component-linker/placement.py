#!/usr/bin/env python3
"""Choose measured shared-member placement, retaining duplication and timing limits."""
import argparse
import json
from pathlib import Path


def compare(copy, dynamic, member):
    timing = [json.loads((path / 'timing-summary.json').read_text()) for path in (copy, dynamic)]
    layout = [json.loads((path / 'summary.json').read_text()) for path in (copy, dynamic)]
    images = [(path / 'image.sha256').read_text().split()[0] for path in (copy, dynamic)]
    if images[0] != images[1]:
        raise ValueError('placement comparison requires the same image')
    if any(not row['stable_clock_recorded'] or row['truncated_samples'] for row in timing):
        raise ValueError('placement needs recorded stable clocks and complete timing samples')
    sources = [{row['source'] for row in run['clock_sources']} for run in timing]
    if sources[0] != sources[1]:
        raise ValueError('placement comparison requires the same clock source')
    owners = [{row['owner']: row for row in run['owners'] if row['target'] == member} for run in timing]
    if not owners[0] or owners[0].keys() != owners[1].keys():
        raise ValueError('placement comparison needs matching source call sites')
    costs = [{'owner': owner, 'copy_median_ns': owners[0][owner]['corrected_ns']['median'],
              'dynamic_median_ns': owners[1][owner]['corrected_ns']['median']}
             for owner in sorted(owners[0])]
    copy_faster = all(row['copy_median_ns'] < row['dynamic_median_ns'] for row in costs)
    dynamic_faster = all(row['dynamic_median_ns'] < row['copy_median_ns'] for row in costs)
    copies = [[row for row in run['source_jit_copies'] if row['member'] == member] for run in layout]
    return {'member': member, 'placement': 'per_entry_copy' if copy_faster else
            'dynamic_entry' if dynamic_faster else 'undecided', 'image_sha256': images[0],
            'clock_sources': sorted(sources[0]), 'costs': costs,
            'source_body_copies': {'per_entry_copy': len(copies[0]), 'dynamic_entry': len(copies[1])},
            'source_jit_bytes': {'per_entry_copy': sum(row['jited_bytes'] for row in copies[0]),
                                 'dynamic_entry': sum(row['jited_bytes'] for row in copies[1])},
            'scope': 'measured source member only',
            'copy_has_member_entry': any(row['entry'] == f'lk_{member}_entry' for row in copies[0]),
            'limit': timing[0]['limit'],
            'references_ns': {'s_in_program': [13.4, 14.1], 's_native_boundary': [141, 149]},
            'references_same_image_or_body': False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--copy', type=Path, required=True)
    parser.add_argument('--dynamic', type=Path, required=True)
    parser.add_argument('--member', required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    result = compare(args.copy, args.dynamic, args.member)
    args.out.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result))


if __name__ == '__main__':
    main()
