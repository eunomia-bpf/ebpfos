#!/usr/bin/env python3
"""Extract current-body call spans, ordinary costs and observer distortion."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import subprocess
import sys

from budget_report import median, percentile, rows, text, write

HERE = Path(__file__).resolve().parent


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--raw', type=Path, required=True)
    a = p.parse_args()
    output = subprocess.check_output([sys.executable, str(HERE/'state_report.py'), '--raw', str(a.raw), '--prefix', 'current-state'])
    summary = json.loads(output)
    jobs, memory, switches, controls = [], [], [], []
    images, counters = set(), defaultdict(int)
    for path in sorted(a.raw.rglob('*-command.json.gz')):
        arm = path.name.removesuffix('-command.json.gz')
        root = path.parent/arm
        s = json.loads(text(root/'summary.json.gz'))
        assert s['functions'] == 1 and s['errors'] == 0
        if not s['native']:
            assert "prog '__wk_load_component': BPF program load failed: -EACCES" in text(root/'controller.log.gz')
        images.add(json.loads(text(path))['image_sha256'])
        observation, repetition = path.parent.parent.name, path.parent.name
        key = dict(observation=observation, repetition=repetition, arm=arm)
        for r in rows(root/'workloads.csv.gz'):
            jobs.append(dict(**key, **r))
            if r['workload'] == 'memory-mappings':
                data = rows(root/('extra-'+r['sequence']+'-memory.csv.gz'))
                assert len(data) == 1 and data[0]['fork_cow_checks'] == '1'
                memory.append(dict(**key, version=r['version'], **data[0]))
        change = rows(root/'switch.csv.gz')
        for r in change:
            if r['step'].startswith('loaded-switch-'):
                kind = 'initial-native-publication' if r['from'] == '0' else 'compiled-retarget' if r['from'] != r['to'] else 'unchanged-selection'
                switches.append(dict(**key, kind=kind, **r))
        checks = rows(root/'checks.csv.gz')
        for r in checks:
            if r['check'] == 'faulty-real-replacement-rejected':
                assert r['passed'] == '1'
                counters['cold_faulty_admissions'] += 1
        controls.append(dict(**key, installed_entries=0 if s['native'] else 1, observer_selected_entries=int(s['observed']),
                             controller_errors=s['errors'], entry_byte_checks=len(rows(root/'entry-bytes.csv.gz')),
                             fixed_jobs=len(rows(root/'workloads.csv.gz'))))
    assert len(images) == 1, images
    ratios = []
    for observation, repetition, workload in sorted({(r['observation'], r['repetition'], r['workload']) for r in jobs}):
        selected = [r for r in jobs if (r['observation'], r['repetition'], r['workload']) == (observation, repetition, workload)]
        base = [int(r['duration_ns']) for r in selected if r['version'] == '0']
        assert base
        for version in ['1', '2']:
            values = [int(r['duration_ns']) for r in selected if r['version'] == version]
            assert values
            ratios.append(dict(observation=observation, repetition=repetition, workload=workload, version=version,
                               native_samples=len(base), compiled_samples=len(values), native_median_ns=median(base),
                               compiled_median_ns=median(values), compiled_over_native=median(values)/median(base)))
    distortion = []
    for repetition, workload, version in sorted({(r['repetition'], r['workload'], r['version']) for r in jobs}):
        selected = [r for r in jobs if (r['repetition'], r['workload'], r['version']) == (repetition, workload, version)]
        ordinary = [int(r['duration_ns']) for r in selected if r['observation'] == 'ordinary']
        observed = [int(r['duration_ns']) for r in selected if r['observation'] == 'observed']
        assert ordinary and observed
        distortion.append(dict(repetition=repetition, workload=workload, version=version, ordinary_samples=len(ordinary),
                               observed_samples=len(observed), ordinary_median_ns=median(ordinary), observed_median_ns=median(observed),
                               observed_over_ordinary=median(observed)/median(ordinary)))
    publications = []
    for observation, repetition, kind in sorted({(r['observation'], r['repetition'], r['kind']) for r in switches}):
        values = [int(r['duration_ns']) for r in switches if (r['observation'], r['repetition'], r['kind']) == (observation, repetition, kind)]
        publications.append(dict(observation=observation, repetition=repetition, kind=kind, requests=len(values),
                                 median_ns=median(values), p99_ns=percentile(values, .99), maximum_ns=max(values)))
    write(HERE/'overhead/current-state-ratios.csv', ratios)
    write(HERE/'overhead/current-state-observer-cost.csv', distortion)
    write(HERE/'switching/current-state-summary.csv', publications)
    write(HERE/'safety/current-state-controls.csv', controls)
    summary.update(dict(image_sha256=next(iter(images)), controls=controls, ratios=ratios, observer_distortion=distortion,
                        publications=publications, timed_memory_pairs=sum(int(r['rounds']) for r in memory),
                        timed_mprotect_calls=sum(int(r['mprotect_calls']) for r in memory), fork_cow_checks=len(memory), **counters))
    print(json.dumps(summary, indent=2))


if __name__ == '__main__':
    main()
