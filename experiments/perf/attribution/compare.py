"""Compare observed symbol and caller sample shares against Native.

Reads two ``run.py`` outputs (``--native`` and ``--aot``) of the same workload
and writes the paired table: each symbol's share of busy samples in both
images, the difference in percentage points, and the perfork cost each image
measured. It runs nothing: both halves are already measured.

usage: compare.py --native DIR --aot DIR --out DIR
       compare.py --profile DIR --out DIR [--callers]
"""
import argparse
import csv
import json
import gzip
import sys
from collections import Counter
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from tools.common import write_csv_stream


def load(folder):
    folder = Path(folder)
    counts = {row['symbol']: int(row['samples'])
              for row in csv.DictReader((folder/'rips.csv').open())}
    idle = {'native_safe_halt', 'default_idle', 'arch_cpu_idle', 'do_idle',
            'default_idle_call', 'acpi_safe_halt'}
    busy = Counter({name: n for name, n in counts.items() if name not in idle})
    total = sum(busy.values())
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
    """Keep unresolved coverage separate and compare only observed shares.

    QMP samples each CPU equally, including halted CPUs. Scheduler runtime
    spans need not match the sampling window and weight CPUs differently.
    Multiplying these shares by their sum cannot estimate per-call core time.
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
            fraction = n/arm['all_samples'] if arm['all_samples'] else None
            row[label+'_all_cpu_sample_fraction'] = fraction
        n, a = (row[label+'_all_cpu_sample_fraction'] for label in ('native','aot'))
        row['all_cpu_sample_fraction_difference'] = a-n if n is not None and a is not None else None
        rows.append(row)
    return sorted(rows, key=lambda row:-abs(row['all_cpu_sample_fraction_difference'] or 0))


def profile_report(folder, output, callers=False, host_exposure=False):
    """Report one captured image without inventing a comparison arm."""
    arm = load(folder)
    rows = [dict(symbol=name, samples=n,
                 all_cpu_sample_fraction=n/arm['all_samples'] if arm['all_samples'] else None,
                 busy_sample_fraction=n/arm['total'] if arm['total'] else None)
            for name, n in arm['busy'].most_common()]
    output.mkdir(parents=True, exist_ok=True)
    with (output/'profile.csv').open('w', newline='') as stream:
        write_csv_stream(stream, rows, ['symbol', 'samples', 'all_cpu_sample_fraction',
                                       'busy_sample_fraction'])
    if callers:
        with (folder/'callers.csv').open() as stream:
            observed = [dict(symbol=row['symbol'], caller=row['caller'], samples=int(row['samples']),
                all_cpu_sample_fraction=int(row['samples'])/arm['all_samples'] if arm['all_samples'] else None)
                for row in csv.DictReader(stream)]
        with (output/'callers.csv').open('w', newline='') as stream:
            write_csv_stream(stream, observed, ['symbol', 'caller', 'samples', 'all_cpu_sample_fraction'])
    summary = dict(folder=str(folder), all_samples=arm['all_samples'], busy_samples=arm['total'],
        instrumented_elapsed=arm['elapsed'],
        scope='Single captured image; sample shares are not per-call costs or a Native ratio', top=rows[:15])
    for name in ('sampler', 'caller-status', 'contention'):
        path = folder/(name+'.json')
        summary[name] = json.loads(path.read_text()) if path.exists() else None
    (output/'summary.json').write_text(json.dumps(summary, indent=2)+'\n')
    if host_exposure:
        from runtime.measure.host_contention import cohort_table
        cohort_table([folder], output/'host-exposure.csv')
    print(json.dumps(summary))


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--native', type=Path)
    parser.add_argument('--aot', type=Path)
    parser.add_argument('--profile', type=Path, help='report one captured image without a paired comparison')
    parser.add_argument('--host-exposure', action='store_true',
                        help='single-profile report: export captured host/job/process observations through the shared reducer')
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--callers', action='store_true', help='compare observed ORC callers separately')
    args = parser.parse_args()
    if args.profile is not None:
        return profile_report(args.profile, args.out, args.callers, args.host_exposure)
    if args.native is None or args.aot is None:
        parser.error('provide --profile or both --native and --aot')
    args.out.mkdir(parents=True, exist_ok=True)
    native, aot = load(args.native), load(args.aot)
    names = set(native['busy']) | set(aot['busy'])
    rows = []
    for name in names:
        n = 100.0*native['busy'].get(name, 0)/native['total'] if native['total'] else None
        a = 100.0*aot['busy'].get(name, 0)/aot['total'] if aot['total'] else None
        rows.append(dict(symbol=name, native_percent=round(n, 2) if n is not None else None,
                         aot_percent=round(a, 2) if a is not None else None,
                         difference=round(a-n, 2) if a is not None and n is not None else None,
                         native_samples=native['busy'].get(name, 0), aot_samples=aot['busy'].get(name, 0)))
    rows.sort(key=lambda row: -abs(row['difference'] or 0))
    with (args.out/'paired.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=['symbol','native_percent','aot_percent',
                                                   'difference','native_samples','aot_samples'])
        writer.writeheader()
        writer.writerows(rows)
    # Absence from this finite histogram does not establish absence from the
    # kernel or isolate the replacement's extra cost. Retain the historical
    # field names for existing readers, with their observation scope stated.
    jit = [row for row in rows if row['aot_samples'] and not row['native_samples']]
    summary = dict(native=dict(busy_samples=native['total'], elapsed=native['elapsed']),
                   aot=dict(busy_samples=aot['total'], elapsed=aot['elapsed']),
                   compiled_only_symbols=len(jit),
                   compiled_only_percent=round(100*sum(row['aot_samples'] for row in jit)/aot['total'], 2) if aot['total'] else None,
                   native_only_percent=round(100*sum(row['native_samples'] for row in rows
                                                 if row['native_samples'] and not row['aot_samples'])/native['total'], 2) if native['total'] else None,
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
            'Equal-per-CPU QMP sample shares include halted CPUs and are not scheduler-runtime weights. '
            'No per-call time estimate or wall-gap decomposition follows; host wait, unobserved spans, '
            'user/idle and unresolved callers are not redistributed.')
        summary['caller_all_cpu_samples'] = dict(native=native['all_samples'],aot=aot['all_samples'])
        summary['scheduler_spans'] = dict(native=native['scheduler_spans'],aot=aot['scheduler_spans'])
    (args.out/'summary.json').write_text(json.dumps(summary, indent=2)+'\n')
    print(json.dumps({key: summary[key] for key in
                      ('compiled_only_symbols', 'compiled_only_percent', 'native_only_percent')}))
    print(native['elapsed'])
    print(aot['elapsed'])


if __name__ == '__main__':
    raise SystemExit(main())
