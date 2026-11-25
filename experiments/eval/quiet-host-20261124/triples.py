"""Join the item 26 triple arms with the host covariates each arm recorded.

Read-only. It does not choose a "quiet" threshold and does not drop an arm:
every cycle is listed with its three arms' host load1 and cumulative vCPU
runqueue wait, and a cycle is flagged only as a hint when one arm's peak load
exceeds twice another's inside the same cycle. The ratios themselves stay the
runner's own (applications.py checkpoint / compilation.py results.csv).

Usage:
  python3 experiments/eval/quiet-host-20261124/triples.py \
      --raw /workspaces/store/trees/edit-loop-native/raw/attribution/20261124-will-quiet-triples-nginx \
      --out experiments/eval/quiet-host-20261124/nginx-hosts.csv
"""
import argparse
import csv
import json
import sys
from pathlib import Path

ARMS = ('stock', 'native', 'aot')


def arm_host(cycle_dir, image):
    path = cycle_dir / image / 'contention.json'
    if not path.exists():
        return None
    data = json.loads(path.read_text())
    return dict(host_load1_max=data.get('host_load1_max'),
                host_window_seconds=data.get('host_window_seconds'),
                vcpu_wait_ms=data.get('host_vcpu_runqueue_wait_ms'))


def rows(raw):
    for cycle_dir in sorted(raw.glob('cycle*')):
        try:
            cycle = int(cycle_dir.name.split('cycle')[1])
        except (IndexError, ValueError):
            continue
        for image in ARMS:
            host = arm_host(cycle_dir, image)
            if host is None:
                yield dict(cycle=cycle, image=image, present=False)
                continue
            yield dict(cycle=cycle, image=image, present=True,
                       system_release=release(cycle_dir, image), **host)


def release(cycle_dir, image):
    path = cycle_dir / image / image / 'system' / 'release.gz'
    if not path.exists():
        return None
    import gzip
    return gzip.decompress(path.read_bytes()).decode().strip()


# A quiet arm in these cohorts runs roughly 2.4-2.6 s of cumulative vCPU
# runqueue wait across its four vCPUs; a neighbour guest pushed it past 600 s.
# The threshold is only a reading aid: every arm keeps its own value.
WAIT_CEILING_MS = 60000


def annotate(all_rows):
    """Per cycle: load spread and wait-based hints. No arm is dropped.

    Peak load1 alone misses a starved guest whose sibling arms were idle at
    sampling time (Redis cycle 1: load matched, one arm waited 612 s), so the
    cumulative vCPU wait is checked too.
    """
    cycles = {}
    for row in all_rows:
        cycles.setdefault(row['cycle'], []).append(row)
    for cycle, group in cycles.items():
        loads = [r['host_load1_max'] for r in group if r.get('present') and r['host_load1_max']]
        waits = [r['vcpu_wait_ms'] for r in group if r.get('present') and r['vcpu_wait_ms']]
        hints = []
        if len(loads) < len(ARMS):
            hints.append(f'{len(loads)}/{len(ARMS)} arms recorded')
        elif max(loads) > 2 * min(loads):
            hints.append('one arm above twice another arm load1')
        if waits and max(waits) > WAIT_CEILING_MS:
            hints.append(f'vCPU wait above {WAIT_CEILING_MS // 1000}s in at least one arm')
        hint = '; '.join(hints)
        for row in group:
            row['cycle_hint'] = hint
    return all_rows


def compilation_ratios(raw):
    """Per-cycle wall-time ratios for the libbpf triple (compilation.py output).

    compilation.py writes one row per arm to results.csv; a ratio above 1 means
    that arm took longer. Missing arms and failed arms stay in the rows.
    """
    import csv as _csv
    path = raw / 'results.csv'
    if not path.exists():
        return []
    arms = {}
    for row in _csv.DictReader(path.open(newline='')):
        try:
            cycle = int(row['cycle'])
            wall = int(row['wall_ns'])
        except (KeyError, TypeError, ValueError):
            continue
        arms.setdefault(cycle, {})[row['image']] = dict(wall_ns=wall, returncode=row.get('returncode'))
    out = []
    for cycle in sorted(arms):
        group = arms[cycle]
        if not all(a in group for a in ARMS):
            out.append(dict(cycle=cycle, complete=False, present=','.join(sorted(group))))
            continue
        s, n, a = (group[x]['wall_ns'] for x in ARMS)
        out.append(dict(cycle=cycle, complete=True, stock_ns=s, native_ns=n, aot_ns=a,
                        native_over_stock=n / s, aot_over_stock=a / s, aot_over_native=a / n,
                        returncodes=','.join(str(group[x]['returncode']) for x in ARMS)))
    return out


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--raw', type=Path, required=True)
    parser.add_argument('--out', type=Path)
    parser.add_argument('--compilation', action='store_true',
        help='reduce a compilation.py triple run to per-cycle wall-time ratios')
    args = parser.parse_args(argv)
    if args.compilation:
        result = compilation_ratios(args.raw)
        (args.out or args.raw / 'ratios.json').write_text(json.dumps(result, indent=2) + '\n')
        print(json.dumps(dict(cycles=len(result),
                              complete=sum(1 for r in result if r['complete']))))
        return 0
    all_rows = annotate(list(rows(args.raw)))
    fields = ['cycle', 'image', 'present', 'system_release', 'host_load1_max',
              'host_window_seconds', 'vcpu_wait_ms', 'cycle_hint']
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        with args.out.open('w', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=fields, extrasaction='ignore')
            writer.writeheader()
            writer.writerows(all_rows)
    print(json.dumps(dict(cycles=len({r['cycle'] for r in all_rows}),
                          arms_recorded=sum(1 for r in all_rows if r.get('present')),
                          out=str(args.out) if args.out else None)))


if __name__ == '__main__':
    sys.exit(main())