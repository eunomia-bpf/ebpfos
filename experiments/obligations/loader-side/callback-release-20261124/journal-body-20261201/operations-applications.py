"""Export existing Native2544 applications, retaining its OOM and partial capture."""
import argparse
import csv
import gzip
import importlib.util
import json
from pathlib import Path
import re
import sys
import tarfile

ROOT = Path(__file__).resolve().parents[5]
BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    tree = Path('/workspaces/store/trees/edit-loop-native')
    config = BASE/'operations-export-config.json'
    run = json.loads(config.read_text())['arms'][0]['run']
    raw = tree/'raw/driver-upgrade'/run
    if args.dry_run:
        print(json.dumps(dict(run=run, archive_present=(raw/'guest-output.tar.gz').is_file(),
            out=str(args.out), new_guest=False, compilation=False)))
        return
    args.out.mkdir(parents=True, exist_ok=True)
    spec = importlib.util.spec_from_file_location('component_report',
        ROOT/'experiments/measure/paper-host-analyses-20261122/report.py')
    report = importlib.util.module_from_spec(spec); spec.loader.exec_module(report)
    exported = report.component_application_results(args.out, tree, config)
    builds = []
    with tarfile.open(raw/'guest-output.tar.gz', 'r|gz') as archive:
        for member in archive:
            if not re.fullmatch(r'./build-metrics-\d+\.json', member.name):
                continue
            data = archive.extractfile(member).read()
            (args.out/(member.name.removeprefix('./')+'.gz')).write_bytes(gzip.compress(data))
            metric = json.loads(data)
            builds.append(dict(file=member.name, returncode=metric['returncode'],
                elf_returncode=metric['elf_returncode'], validation_returncode=metric['validation_returncode']))
    builds.sort(key=lambda r:int(re.search(r'-(\d+)\.json', r['file'])[1]))
    with (args.out/'build-status.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, list(builds[0]), lineterminator='\n')
        writer.writeheader(); writer.writerows(builds)
    values = json.loads((BASE/'operations-values-2544/summary.json').read_text())
    summary = dict(exported, job=2544, builds=len(builds),
        build_errors=sum(r['returncode']!=0 for r in builds),
        elf_errors=sum(r['elf_returncode']!=0 for r in builds),
        validation_errors=sum(r['validation_returncode']!=0 for r in builds),
        oom_kills=values['oom_kills'], capture_phases=values['phases'],
        new_guest=False, compilation=dict(CC=0,LD=0,AR=0),
        scope='Untimed diagnostic: all original application observations and OOM retained; incomplete rollback values, not a new performance estimate')
    (args.out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps(summary))


if __name__ == '__main__':
    main()
