#!/usr/bin/env python3
"""Extract compiled admission closure and abort evidence, including failed attempts."""
import argparse
import csv
import gzip
import io
import json
from pathlib import Path
import re
import statistics


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', type=Path, required=True)
    parser.add_argument('--regression', type=Path, required=True)
    parser.add_argument('--drain-regression', type=Path, required=True)
    parser.add_argument('--out', type=Path, default=Path(__file__).resolve().parent)
    args = parser.parse_args()
    run, regression, out = args.run, args.regression, args.out
    def read(root, name):
        return gzip.decompress((root/name).read_bytes()).decode()
    native = read(run, 'native/cases.csv.gz')
    compiled = read(run, 'compiled/cases.csv.gz')
    assert native == compiled
    verdict = next(csv.DictReader(io.StringIO(read(run, 'native/verdict.csv.gz'))))
    assert verdict == next(csv.DictReader(io.StringIO(read(run, 'compiled/verdict.csv.gz'))))
    assert verdict == dict(trials='8', snapshots='240', source_calls='48', denied_entries='520', stale_aborts='8', failures='0')
    assert len(list(csv.DictReader(io.StringIO(compiled)))) == 240
    assert read(regression, 'native/cases.csv.gz') == read(regression, 'compiled/cases.csv.gz')
    previous = next(csv.DictReader(io.StringIO(read(regression, 'compiled/verdict.csv.gz'))))
    assert previous == dict(trials='8', snapshots='117', source_calls='48', failures='0')
    drain = args.drain_regression
    assert read(drain, 'native/cases.csv.gz') == read(drain, 'compiled/cases.csv.gz')
    drain_verdict = next(csv.DictReader(io.StringIO(read(drain, 'compiled/verdict.csv.gz'))))
    assert drain_verdict == dict(cases='69', snapshots='352', source_calls='138', failures='0')
    rows, timings = [], []
    def add(root, phase, metric, subject, value, unit, raw):
        rows.append(dict(run=root.name, phase=phase, metric=metric, subject=subject, value=value, unit=unit, raw=str(root/raw)))
    for root, values in ((run, verdict), (regression, previous), (drain, drain_verdict)):
        for metric, value in values.items():
            add(root, 'differential', metric, 'records_and_linux_state', value, 'count', 'compiled/verdict.csv.gz')
        add(root, 'differential', 'differences', 'complete_snapshots', 0, 'count', 'compiled/cases.csv.gz')
        for path in sorted((root/'compiled').glob('*-verifier.log.gz')):
            text = gzip.decompress(path.read_bytes()).decode()
            match = re.search(r'processed (\d+) insns \(limit (\d+)\)', text)
            assert match
            for metric, value in zip(('processed_instructions', 'instruction_budget'), match.groups()):
                add(root, 'verifier', metric, path.name.removesuffix('-verifier.log.gz'), value, 'instructions', path.relative_to(root))
    export = next(csv.DictReader(io.StringIO(read(run, 'compiled/export.csv.gz'))))
    admission = next(csv.DictReader(io.StringIO(read(run, 'compiled/admission.csv.gz'))))
    assert admission['error'] == '0' and admission['programs'] == '2'
    for metric, value in admission.items():
        add(run, 'admission', metric, 'compiled_closure', value, '', 'compiled/admission.csv.gz')
    for metric, value in export.items():
        add(run, 'loaded_code', metric, 'minmax_running_min', value, 'count', 'compiled/export.csv.gz')
    for mode in ('native', 'compiled'):
        values = list(csv.DictReader(io.StringIO(read(run, mode+'/timings.csv.gz'))))
        assert len(values) == 8
        timings.extend(dict(mode=mode, **row) for row in values)
        for metric in ('close_ns', 'release_join_scan_ns', 'reopen_ns'):
            ns = [int(row[metric]) for row in values]
            for statistic, value in zip(('min', 'median', 'max'), (min(ns), statistics.median(ns), max(ns))):
                add(run, 'boundary_timing', statistic, mode+':'+metric, value, 'ns', mode+'/timings.csv.gz')
    prefix, final = run.name.rsplit('-', 1)
    for number in range(1, int(final)):
        prior = run.parent/(prefix+f'-{number:02d}')
        if not prior.exists():
            continue
        guests = sum((prior/mode/'control.rc.gz').exists() for mode in ('native', 'compiled'))
        add(prior, 'attempt', 'kvm_guests', 'executed_modes', guests, 'count', '')
        for mode in ('native', 'compiled'):
            if (prior/mode/'verdict.csv.gz').exists():
                values = next(csv.DictReader(io.StringIO(read(prior, mode+'/verdict.csv.gz'))))
                for metric, value in values.items():
                    add(prior, 'attempt', metric, mode, value, 'count', mode+'/verdict.csv.gz')
        if (prior/'failure.log.gz').exists():
            add(prior, 'attempt', 'failure', 'runner', read(prior, 'failure.log.gz').strip().splitlines()[-1], '', 'failure.log.gz')
        if (prior/'compiled/admission.csv.gz').exists():
            load = next(csv.DictReader(io.StringIO(read(prior, 'compiled/admission.csv.gz'))))
            add(prior, 'attempt', 'load_errno', 'compiled_closure', load['error'], '', 'compiled/admission.csv.gz')
            for path in sorted((prior/'compiled').glob('*-verifier.log.gz')):
                size = len(gzip.decompress(path.read_bytes()))
                add(prior, 'attempt', 'captured_log_bytes', path.name, size, 'bytes', path.relative_to(prior))
            if (prior/'boundary.o.gz').exists():
                equal = gzip.decompress((prior/'boundary.o.gz').read_bytes()) == gzip.decompress((run/'boundary.o.gz').read_bytes())
                add(prior, 'attempt', 'same_object_as_final', 'logging_retry', int(equal), 'boolean', 'boundary.o.gz')
    context = json.loads(read(run, 'context.json.gz'))
    add(run, 'context', 'image_sha256', 'l1', context['image_sha256'], 'sha256', 'context.json.gz')
    out.mkdir(exist_ok=True)
    for name, fields, data in [('admission.csv', ('run','phase','metric','subject','value','unit','raw'), rows),
                              ('admission-timings.csv', ('mode','trial','close_ns','release_join_scan_ns','reopen_ns'), timings)]:
        with (out/name).open('w', newline='') as file:
            writer = csv.DictWriter(file, fieldnames=fields, lineterminator='\n')
            writer.writeheader();writer.writerows(data)
    (out/'admission-cases.csv').write_text(compiled)
    for name in ('admission.csv', 'admission-timings.csv', 'admission-cases.csv'):
        assert (out/name).stat().st_size <= 1000000
    print('240 matching observations;', len(rows), 'key rows; original boundary regression passes')


if __name__ == '__main__':
    main()
