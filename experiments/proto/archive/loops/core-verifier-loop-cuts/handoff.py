#!/usr/bin/env python3
"""Read existing compiler and runtime measurements without starting a guest."""
import argparse
import csv
import gzip
import io
import json
import statistics
import tarfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / 'AGENTS.md').is_file())
PROTO = HERE.parent


def rows(path):
    with path.open() as stream:
        return list(csv.DictReader(stream))


def member(archive, suffix):
    matches = [m for m in archive.getmembers()
               if m.name == suffix or m.name.endswith('/' + suffix)]
    if len(matches) != 1:
        raise ValueError((suffix, len(matches)))
    return gzip.decompress(archive.extractfile(matches[0]).read())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--wk-archive', type=Path, default=ROOT / 'results/wk-history/wk-20261012T212637Z.tar.gz')
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    with tarfile.open(args.wk_archive) as archive:
        summary = json.loads(member(archive, 'summary.json.gz'))
        flags = {r['function']: r for r in map(json.loads, member(archive, 'per-function.jsonl.gz').splitlines())}
    blockers = {r['callee']: r for r in summary['busybox']['blocking_callees']}
    output = []
    # Use the existing selection; retain its historical compiled-caller counts.
    for retained in rows(HERE / 'core-readback.csv'):
        if retained['function'] == 'hrtimer_bases_first':
            continue  # Different execution image and no separate native guest.
        directory = PROTO / Path(retained['evidence']).parent
        measured = next(r for r in rows(directory / 'measurements.csv')
                        if r['quantum'] == retained['form'].split()[0])
        assert measured['load_rc'] == '0' and measured['limit'] == '1000000'
        assert measured['independently_verified_step'] == '1'
        assert measured['errors'] == '0' and measured['cases'] == retained['comparisons']
        cases = [r for r in rows(directory / 'cases.csv') if r['quantum'] == measured['quantum']]
        assert len(cases) == int(measured['cases'])
        assert all(int(value) == 0 for r in cases for key, value in r.items() if key.endswith('_errors'))
        current = blockers[retained['function']]
        output.append(dict(kind='core',area=retained['area'],function=retained['function'],
                           historical_compiled_callers=retained['compiled_callers'],
                           historical_rank_run=retained['wk_run'],
                           wk_busybox_paths=current['functions'],wk_body_admitted=int(flags[retained['function']]['admitted']),
                           form=retained['form'],processed=measured['processed'],limit=measured['limit'],
                           comparisons=measured['cases'],errors=0,entries='',phase='',median_ns='',
                           min_load_median_ns='',max_load_median_ns='',
                           evidence=retained['evidence'],raw=retained['raw'],
                           raw_retained=int(Path(ROOT / (retained['raw'] + '.tar.gz')).exists() or Path(ROOT / retained['raw']).exists())))
    assert len(output) == 16
    comparisons = sum(int(r['comparisons']) for r in output)
    runtime = PROTO / 'entry-drain-scaling'
    raw = ROOT / 'results/proto-entry-drain-scaling-20261012-07.tar.gz'
    with tarfile.open(raw) as archive:
        native = member(archive, 'native/cases.csv.gz')
        compiled = member(archive, 'compiled/cases.csv.gz')
        assert native == compiled
        observations = list(csv.DictReader(io.StringIO(compiled.decode())))
        assert len(observations) == 13635 and all(r['errors'] == '0' for r in observations)
        for mode in ('native', 'compiled', 'null'):
            assert member(archive, mode + '/control.rc.gz').strip() == b'0'
        samples = list(csv.DictReader(io.StringIO(member(archive, 'compiled/timings.csv.gz').decode())))
        indexed = {}
        for r in samples:
            key = tuple(int(r[k]) for k in ('copy', 'entries', 'held', 'trial'))
            indexed.setdefault(key, {})[r['phase']] = int(r['elapsed_ns'])
        for result in rows(runtime / 'measurements.csv'):
            if result['mode'] != 'compiled':
                continue
            medians = []
            for copy in range(3):
                values = []
                for (loaded, count, held, trial), phases in indexed.items():
                    if (loaded, count, held) != (copy, int(result['entries']), int(result['held'])):
                        continue
                    phase = result['phase']
                    values.append(sum(phases[p] for p in ('close', 'drained_scan' if held else 'idle_scan', 'reopen'))
                                  if phase == 'close_scan_reopen' else phases[phase])
                assert len(values) == 101
                medians.append(statistics.median(values))
            assert statistics.median(medians) == float(result['median_of_load_medians_ns'])
            assert min(medians) == float(result['min_load_median_ns'])
            assert max(medians) == float(result['max_load_median_ns'])
            output.append(dict(kind='runtime',area='runtime',function='close / inspect / reopen',
                               historical_compiled_callers='',historical_rank_run='',wk_busybox_paths='',wk_body_admitted='',
                               form='held records completed' if result['held'] == '1' else 'idle records',
                               processed='',limit='1000000',comparisons=result['samples'],errors=0,
                               entries=result['entries'],phase=result['phase'],median_ns=result['median_of_load_medians_ns'],
                               min_load_median_ns=result['min_load_median_ns'],max_load_median_ns=result['max_load_median_ns'],
                               evidence='entry-drain-scaling/README.md',raw=result['raw'],raw_retained=1))
        for admission in rows(runtime / 'admission.csv'):
            log = member(archive, 'compiled/verifier-' + admission['copy'] + '.log.gz').decode()
            assert 'processed 53431 insns (limit 1000000)' in log
            for function in ('execution_begin_bound','execution_close','execution_reopen','execution_change',
                             'execution_snapshot','drain_begin','drain_consider','drain_finish'):
                assert "('ebpfos_" + function + "') is safe" in log
        assert 'expected to be non-NULL' in member(archive, 'null/verifier-0.log.gz').decode()
    destination = args.out / 'handoff.csv'
    with destination.open('w') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(output[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(output)
    clusters = {r['cause']: r['functions'] for r in summary['clusters']
                if r['cause'].startswith(('loop_bound:', 'verifier_limit:'))}
    record = dict(wk_archive=str(args.wk_archive),wk_clusters=clusters,
                  core_forms=16,core_comparisons=comparisons,runtime_observations=len(observations),
                  runtime_timing_rows=24,new_compilations=0,new_KVM_runs=0,
                  already_admitted_hrtimer_bases_first=flags['hrtimer_bases_first']['admitted'])
    (args.out / 'readback.json.gz').write_bytes(gzip.compress(json.dumps(record, sort_keys=True).encode(), mtime=0))
    (args.out / 'handoff.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes(), mtime=0))
    print(json.dumps(record, sort_keys=True))


if __name__ == '__main__':
    main()
