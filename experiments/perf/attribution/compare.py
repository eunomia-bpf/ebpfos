"""Attribute the compiled image's extra time to symbols, against Native.

Reads two ``run.py`` outputs (``--native`` and ``--aot``) of the same workload
and writes the paired table: each symbol's share of busy samples in both
images, the difference in percentage points, and the perfork cost each image
measured. It runs nothing: both halves are already measured.

usage: compare.py --native DIR --aot DIR --out DIR
"""
import argparse
import csv
import json
import gzip
from collections import Counter
from pathlib import Path


def load(folder):
    folder = Path(folder)
    counts = {row['symbol']: int(row['samples'])
              for row in csv.DictReader((folder/'rips.csv').open())}
    idle = {'native_safe_halt', 'default_idle', 'arch_cpu_idle', 'do_idle',
            'default_idle_call', 'acpi_safe_halt'}
    busy = Counter({name: n for name, n in counts.items() if name not in idle})
    total = sum(busy.values()) or 1
    elapsed = (folder/'elapsed.txt').read_text().strip()
    timing = folder/'run/elapsed.gz'
    values = gzip.decompress(timing.read_bytes()).decode().split() if timing.exists() else None
    iterations, seconds = ((int(values[0]),float(values[2])-float(values[1])) if values else (None,None))
    exposure = folder/'contention.json'
    contention = json.loads(exposure.read_text()) if exposure.exists() else {}
    deltas = contention.get('host_vcpu_scheduler_deltas', [])
    return dict(busy=busy, total=total, all_samples=sum(counts.values()),
                elapsed=elapsed, folder=str(folder), iterations=iterations, seconds=seconds,
                host_vcpu_runtime_ns=sum(row['runtime_ns'] for row in deltas) if deltas else None,
                scheduler_spans=[row['sampled_span_seconds'] for row in deltas])


def caller_rows(native, aot):
    """Keep unresolved coverage separate; estimates cover host vCPU run samples.

    Core execution can overlap between CPUs and excludes host runqueue wait.
    These shares never partition or correct the wall-clock AOT/Native gap.
    """
    def load_callers(arm):
        return {(r['symbol'],r['caller']):int(r['samples']) for r in
                csv.DictReader((Path(arm['folder'])/'callers.csv').open())}
    arms = [load_callers(arm) for arm in (native,aot)]
    rows = []
    for symbol, caller in sorted(set(arms[0]) | set(arms[1])):
        row = dict(symbol=symbol, caller=caller)
        for label, arm, counts in zip(('native','aot'),(native,aot),arms):
            n = counts.get((symbol,caller),0)
            row[label+'_samples'] = n
            fraction = n/arm['all_samples'] if arm['all_samples'] else 0
            row[label+'_all_cpu_sample_fraction'] = fraction
            row[label+'_covered_host_core_us_per_unit_estimate'] = (
                fraction*arm['host_vcpu_runtime_ns']/1000/arm['iterations']
                if arm['host_vcpu_runtime_ns'] is not None and arm['iterations'] else None)
        n, a = (row[label+'_covered_host_core_us_per_unit_estimate'] for label in ('native','aot'))
        row['core_us_difference_estimate'] = a-n if n is not None and a is not None else None
        rows.append(row)
    return sorted(rows, key=lambda row:-abs(row['core_us_difference_estimate'] or 0))


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--native', type=Path, required=True)
    parser.add_argument('--aot', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--callers', action='store_true', help='compare observed ORC callers separately')
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    native, aot = load(args.native), load(args.aot)
    names = set(native['busy']) | set(aot['busy'])
    rows = []
    for name in names:
        n = 100.0*native['busy'].get(name, 0)/native['total']
        a = 100.0*aot['busy'].get(name, 0)/aot['total']
        rows.append(dict(symbol=name, native_percent=round(n, 2), aot_percent=round(a, 2),
                         difference=round(a-n, 2),
                         native_samples=native['busy'].get(name, 0), aot_samples=aot['busy'].get(name, 0)))
    rows.sort(key=lambda row: -abs(row['difference']))
    with (args.out/'paired.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    # Absence from this finite histogram does not establish absence from the
    # kernel or isolate the replacement's extra cost. Retain the historical
    # field names for existing readers, with their observation scope stated.
    jit = [row for row in rows if row['aot_samples'] and not row['native_samples']]
    summary = dict(native=dict(busy_samples=native['total'], elapsed=native['elapsed']),
                   aot=dict(busy_samples=aot['total'], elapsed=aot['elapsed']),
                   compiled_only_symbols=len(jit),
                   compiled_only_percent=round(sum(row['aot_percent'] for row in jit), 2),
                   native_only_percent=round(sum(row['native_percent'] for row in rows
                                                 if row['native_samples'] and not row['aot_samples']), 2),
                   top=[row for row in rows[:12]])
    summary['unmatched_symbol_scope'] = 'Observed in one histogram only; not absent from the other kernel or an isolated replacement overhead'
    if args.callers:
        callers = caller_rows(native,aot)
        with (args.out/'callers.csv').open('w',newline='') as stream:
            writer = csv.DictWriter(stream,fieldnames=list(callers[0]) if callers else ['symbol','caller'])
            writer.writeheader();writer.writerows(callers)
        summary['caller_statuses'] = {label:json.loads((Path(arm['folder'])/'caller-status.json').read_text())
                                     for label,arm in (('native',native),('aot',aot))}
        summary['caller_limits'] = ('Only resolved ordinary ORC CALL frames; raw names retained. '
            'Covered host-vCPU runtime share estimates are summed core execution, not a wall-gap decomposition; '
            'host wait, unobserved spans, user/idle and unresolved callers are not redistributed.')
        summary['scheduler_spans'] = dict(native=native['scheduler_spans'],aot=aot['scheduler_spans'])
    (args.out/'summary.json').write_text(json.dumps(summary, indent=2)+'\n')
    print(json.dumps({key: summary[key] for key in
                      ('compiled_only_symbols', 'compiled_only_percent', 'native_only_percent')}))
    print(native['elapsed'])
    print(aot['elapsed'])


if __name__ == '__main__':
    raise SystemExit(main())
