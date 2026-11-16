"""Focused replay of the retained live crash, using the production live runner."""
import argparse
import csv
import gzip
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from tools.kvm_guest import guest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tree', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--workers', type=int, default=16)
    parser.add_argument('--controls-only', action='store_true',
                        help='run the same host/KVM branch controls before a full image export is available')
    args = parser.parse_args()
    tree, out = args.tree.resolve(), args.out.resolve()
    config = json.loads(Path(__file__).with_name('config.json').read_text())
    out.mkdir(parents=True, exist_ok=True)
    config['revision'] = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
    config['kernel_revision'] = subprocess.check_output(['git', '-C', ROOT/'kernel', 'rev-parse', 'HEAD'], text=True).strip()
    config['controls_only'] = args.controls_only
    (out/'config.json').write_text(json.dumps(config, indent=2)+'\n')
    with (out/'unit-controls.txt').open('w') as stream:
        subprocess.run([sys.executable, '-m', 'pytest', '-q', '-n', str(args.workers),
                        'tools/aot/test_link.py::test_aot_entries_retain_existing_jit_sites_without_padding',
                        'tools/eval/test_measure.py::Measurement::test_live_records_require_every_copy_restore_and_matching_outputs_and_images',
                        'tools/eval/test_measure.py::Measurement::test_unknown_placement_and_receipt_only_function_publication',
                        'tools/aot/test_rung.py::test_clock_requirement_follows_actual_workload',
                        'tools/aot/test_rung.py::test_file_scope_snapshots_surround_publication'],
                       cwd=ROOT, check=True, stdout=stream, stderr=subprocess.STDOUT)
    control = tree/'inputs/workloads/entry-branches'
    with (out/'host-controls.txt').open('w') as stream:
        subprocess.run([control], check=True, stdout=stream, stderr=subprocess.STDOUT)
    with tempfile.TemporaryDirectory(prefix='entry-branches-', dir='/var/tmp') as work:
        guest(Path(work), out/'branches', tree/'inputs/native.bzImage', {'entry-branches': control},
              '/entry-branches > /output/controls.txt\n', 'run', memory_mib=1024,
              timeout_seconds=180, retire_staging=True, staging_root=Path(work)/'staging')
    guest_code = gzip.decompress((out/'branches/run/launch.rc.gz').read_bytes()).decode().strip()
    if guest_code != '0':
        raise RuntimeError('KVM branch controls returned '+guest_code)
    if args.controls_only:
        print(json.dumps(dict(branch_controls='host and KVM passed',
                              live_replays='not run', raw=str(out))))
        return
    command = [sys.executable, ROOT/'experiments/measure/live_transaction.py', '--tree', tree,
               '--raw', out/'replay', '--workers', str(args.workers), '--no-isolate', '--progress',
               '--timeout', str(config['timeout_seconds']), '--samples', '3600',
               '--sample-delay', '1', '--sample-interval', '0.25',
               '--only', 'native:batch-004-c00', '--only', 'runtime:batch-004-c00']
    for transaction in config['transactions']:
        command += ['--from-work', tree/config['source_run']/transaction]
    with (out/'replay.log').open('w') as stream:
        subprocess.run(command, check=True, stdout=stream, stderr=subprocess.STDOUT)
    failures = (out/'replay/failed-batches.txt').read_text().strip()
    from experiments.measure.live_transaction import healthy
    rows = []
    oracle_label = Path(config['transactions'][0]).name.removeprefix('work-')
    oracle = gzip.decompress((out/'replay/native'/oracle_label/'run/during.txt.gz').read_bytes())
    for transaction in config['transactions']:
        plan = tree/config['source_run']/transaction/'image.tsv'
        label = plan.parent.name.removeprefix('work-')
        folder = out/'replay/runtime'/label
        # This proof asks whether the targets were actually replaced, so a
        # target the loader answered without publishing does not pass it.
        passed = healthy(folder, plan.read_text().splitlines(), require_publication=True)
        if passed:
            passed = gzip.decompress((folder/'run/during.txt.gz').read_bytes()) == oracle
        rows.append(dict(transaction=label, passed=int(passed), raw=str(out/'replay/runtime'/label)))
    with (out/'results.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=['transaction', 'passed', 'raw'], lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    if failures or not all(row['passed'] for row in rows):
        raise RuntimeError('live replay failed: '+failures)
    print(json.dumps(dict(branch_controls='host and KVM passed', live_replays='passed', raw=str(out))))


if __name__ == '__main__':
    main()
