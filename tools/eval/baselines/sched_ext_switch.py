"""Measure upstream sched_ext attach/detach intervals with saved inputs."""
from tools import toolchain
import argparse
import csv
import gzip
import io
import json
from pathlib import Path
import sys
import statistics
import subprocess

from tools.kvm_guest import guest
from tools.eval.whole_image.scratch_space import allocated, CAP_BYTES, RESERVE_BYTES

ROOT = Path(__file__).resolve().parents[3]


def packed(path, value):
    path.write_bytes(gzip.compress(value if isinstance(value, bytes) else json.dumps(value).encode()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['config', 'work', 'out', 'report']:
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    config = json.loads(args.config.read_text())
    raw, work, report = args.out.resolve(), args.work.resolve(), args.report.resolve()
    for path in [raw, work, report]: path.mkdir(parents=True, exist_ok=True)
    with (raw / 'launch.claim').open('xb'): pass
    if allocated() >= CAP_BYTES - RESERVE_BYTES: raise RuntimeError('WK scratch reserve reached')
    source = ROOT / config['source']
    image = work / 'bzImage'
    image.write_bytes(gzip.decompress((source / 'bzImage.gz').read_bytes()))
    loader = work / 'scx_simple'
    loader.write_bytes(gzip.decompress((source / 'scx_simple.gz').read_bytes()))
    loader.chmod(0o755)
    controller = work / 'switch'
    argv = [sys.executable, Path(toolchain.__file__).with_name('__main__.py'), 'baseline-sched-ext-switch', '--output', str(controller)]
    compiled = subprocess.run(argv, capture_output=True)
    packed(raw / 'compile.json.gz', dict(argv=argv, returncode=compiled.returncode))
    packed(raw / 'compile.log.gz', compiled.stdout + compiled.stderr)
    compiled.check_returncode()
    packed(raw / 'switch.gz', controller.read_bytes())
    all_rows = []
    for copy in range(config['copies']):
        output = raw / f'copy-{copy + 1}'
        output.mkdir()
        launch = f'/switch {config["cycles"]} > /output/results.csv\necho $? > /output/launch.rc\n'
        packed(output / 'launch.sh.gz', launch.encode())
        guest(work / f'copy-{copy + 1}', output, image, {'switch': controller, 'scx_simple': loader},
              launch, 'sched-switch', memory_mib=4096, timeout_seconds=180, retire_staging=True)
        rc = int(gzip.decompress((output / 'sched-switch/launch.rc.gz').read_bytes()))
        if rc: raise RuntimeError(f'copy {copy + 1} failed: {rc}; raw retained')
        records = list(csv.DictReader(io.StringIO(gzip.decompress((output / 'sched-switch/results.csv.gz').read_bytes()).decode())))
        if len(records) != config['cycles'] * 7: raise RuntimeError('incomplete observations')
        for row in records:
            all_rows.append(dict(copy=copy + 1, **row, source=str((output / 'sched-switch/results.csv.gz').relative_to(ROOT))))
        with (report / 'results.csv').open('w') as stream:
            writer = csv.DictWriter(stream, fieldnames=list(all_rows[0]), lineterminator='\n')
            writer.writeheader(); writer.writerows(all_rows)
    with (report / 'summary.csv').open('w') as stream:
        writer = csv.writer(stream, lineterminator='\n')
        writer.writerow(['copy', 'metric', 'samples', 'median_ms', 'minimum_ms', 'maximum_ms'])
        for copy in range(1, config['copies'] + 1):
            for metric in ['attach_observed', 'signal_syscall', 'detach_observed', 'loader_exit']:
                values = [int(row['value']) / 1e6 for row in all_rows if row['copy'] == copy and row['metric'] == metric]
                writer.writerow([copy, metric, len(values), statistics.median(values), min(values), max(values)])
    packed(raw / 'exit.json.gz', dict(returncode=0, successful_copies=config['copies']))
