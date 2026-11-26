"""Host diagnostic for the cohort summary status; no guest or timing evidence."""
import argparse
import csv
import gzip
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    if args.dry_run:
        print(json.dumps(dict(guest=False, build=False, cases=3, arms_per_case=10)))
        return
    spec = importlib.util.spec_from_file_location('application_cases',
        ROOT/'experiments/usecases/uc1-specialized/application_cases.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    results = []
    for failed in (None, 'pair-04-upstream', 'pair-00-image'):
        name = failed or 'all-success'
        run = 'fixture-' + name
        argv = ['application_cases.py', '--tree', str(args.out), '--image', 'native',
                '--run', run, '--switch-package', str(args.out/'unused-package'),
                '--switch-pairs', '5', 'switch-run']
        a = module.argument_parser().parse_args(argv[1:])
        attempted = []

        def child(command, **kwargs):
            arm = command[command.index('--run')+1]
            attempted.append(arm)
            rc = int(arm.endswith('/'+failed)) if failed else 0
            if not rc:
                raw = args.out/'raw/usecase-applications'/arm
                (raw/'run').mkdir(parents=True, exist_ok=True)
                with gzip.open(raw/'switch-metrics.json.gz', 'wt') as stream:
                    json.dump(dict(publication=None, metrics={}), stream)
                (raw/'build-metrics.json').write_text(json.dumps(dict(
                    wall_ns=1000000000, returncode=0, elf_returncode=0)))
                (raw/'contention.json').write_text('{}')
                for field in ('database-integrity.rc', 'before-publication.integrity-rc',
                              'published.integrity-rc', 'before-withdraw.integrity-rc',
                              'after-withdraw.integrity-rc'):
                    with gzip.open(raw/'run'/(field+'.gz'), 'wt') as stream:
                        stream.write('0\n')
            return subprocess.CompletedProcess(command, rc)

        status = 0
        with patch.object(module.sys, 'argv', argv), patch.object(module.subprocess, 'run', child):
            try:
                module.switch_pairs(a)
            except SystemExit as error:
                status = error.code
        raw = args.out/'raw/usecase-applications'/run
        windows = list(csv.DictReader((raw/'windows.csv').open()))
        pairs = list(csv.DictReader((raw/'pairs.csv').open()))
        assert len(attempted) == len(windows) == 10 and len(pairs) == 5
        assert status == int(failed is not None)
        assert sum(int(row['returncode']) != 0 for row in windows) == status
        results.append(dict(case=name, status=status, attempted=10, windows=10, pairs=5))
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out/'result.json').write_text(json.dumps(dict(
        diagnostic='host mock only; no guest, publication or performance claim',
        results=results), indent=2)+'\n')


if __name__ == '__main__':
    main()
