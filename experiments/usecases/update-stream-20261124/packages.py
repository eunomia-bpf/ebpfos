"""Package the 14 update-stream candidates for live publication (USECASE, 2026-11-25).

Item 21: apply and roll back, at run time, each of the update stream's
`new_runtime_candidate` commits on the Native image with the three services
running. VERIFY's stages already hold each stage's bound entries
(`stage-NN/component-version/entries.json`); this tool turns those entries into
the package folder shape the switch runner's `--switch-package` takes
(`files.json` + the tables it names), through the same
`runtime.link.image.prepare` every other arm uses.

A stage with no bound entry is not an error here: it is a recorded outcome
(stage-01's 45 components all failed at link with
`component unit source type mismatch: _raw_spin_lock`, so it has an empty
`entries.json` - the candidate exists in source but has nothing to load).

usage: packages.py --tree T --out DIR [--stage 12 ...]
"""
import argparse
import csv
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

STREAM = 'raw/update-stream-c642-20261124'


def real_fix_records(inputs, pairs):
    """Read the producer's post-fix entry maps, keeping absent roots explicit."""
    groups = {}
    for row in csv.DictReader(pairs.open()):
        groups.setdefault(row['commit'], []).append(row)
    records = []
    for commit, requested in groups.items():
        result = inputs/commit/'current-admission/result.json'
        captured = json.loads(result.read_text()) if result.is_file() else {}
        maps, observations = [], []
        for observation in captured.get('observations', []):
            if observation.get('version') != 'new':
                continue
            observations.append(observation)
            if observation.get('stage') == 'packaged' and observation.get('guest_label'):
                maps.append(result.parent/observation['guest_label']/'prepared/entries.json')
        entries, missing_maps = [], []
        for path in maps:
            if path.is_file():
                entries.extend(json.loads(path.read_text()))
            else:
                missing_maps.append(str(path))
        targets = {entry['target'] for entry in entries}
        records.append(dict(commit=commit,
            pairs=[dict(pair=row['pair'], function=row['function']) for row in requested],
            producer_result=str(result), producer_result_present=result.is_file(),
            source_kernel=captured.get('projection', {}).get('kernel'),
            entry_maps=list(map(str, maps)), missing_entry_maps=missing_maps,
            functions_without_entries=[row['function'] for row in requested
                                       if row['function'] not in targets],
            missing_objects=[entry['object'] for entry in entries
                             if not Path(entry['object']).is_file()],
            entries=len(entries), observations=observations))
    return records


def prepare_real_fixes(inputs, pairs, out, *, dry_run=False):
    """Repackage retained fixed versions; never recover, compile or publish."""
    records = real_fix_records(inputs, pairs)
    if dry_run:
        return dict(research_questions=['RQ2'], requested_pairs=sum(len(r['pairs']) for r in records),
                    records=records, C_frontends=0, image_CC=0, image_LD=0, image_AR=0,
                    guest=False, scope='Retained producer maps only; historical source kernels and missing inputs remain explicit')
    from runtime.link.image import prepare
    from tools.common import thread_map

    def one(record):
        target = out/record['commit']/'package'
        entries = []
        try:
            for path in record['entry_maps']:
                entries.extend(json.loads(Path(path).read_text()))
            if entries:
                prepare(entries, target, pack_objects=False)
            return dict(record, package=str(target) if entries else None,
                        preparation='packaged' if entries else 'no retained post-fix entry',
                        normal_load='unobserved in this run', publication='unobserved',
                        baseline_compatibility='historical source kernels retained; current binding/layout correspondence not established')
        except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError) as error:
            return dict(record, package=None, preparation='package preparation failed',
                        error=str(error), normal_load='unobserved', publication='unobserved')

    out.mkdir(parents=True, exist_ok=True)
    with thread_map(one, records, jobs=os.cpu_count() or 1) as values:
        built = list(values)
    result = dict(research_questions=['RQ2'], records=built,
                  requested_pairs=sum(len(r['pairs']) for r in records),
                  C_frontends=0, image_CC=0, image_LD=0, image_AR=0, guest=False,
                  scope='Host packaging of existing post-fix objects, not admission, execution or a current-baseline safety verdict')
    (out/'real-fix-packages.json').write_text(json.dumps(result, indent=2)+'\n')
    return result



def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--tree', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--stage', action='append', default=[])
    parser.add_argument('--dry-run', action='store_true')
    parser.add_argument('--holder-files', type=Path,
                        help='write the existing version-holder payload map from already packaged real fixes; no packaging or compilation')
    parser.add_argument('--real-fix-inputs', type=Path,
                        help='retained real-fix producer outputs; package recorded post-fix entry maps without compiling')
    parser.add_argument('--real-fix-pairs', type=Path,
                        default=ROOT/'experiments/usecases/uc2-agent-self-change/real-bugs/pairs.csv')
    args = parser.parse_args()
    if args.holder_files is not None:
        from experiments.perf.realtime.run import loop_binding
        records = json.loads((args.out/'real-fix-packages.json').read_text())['records']
        package = next(row['package'] for row in records if row.get('package'))
        binding = loop_binding(dict(loop_package=package, tree=str(args.tree),
                                    retain_loop_version=True))
        files = {name: str(path) for name, path in binding['files'].items()
                 if not name.startswith('rt-version/')}
        if not args.dry_run:
            args.holder_files.parent.mkdir(parents=True, exist_ok=True)
            args.holder_files.write_text(json.dumps(files, indent=2)+'\n')
        print(json.dumps(dict(holder_files=str(args.holder_files), files=len(files),
                              C_frontends=0, image_CC=0, image_LD=0, image_AR=0,
                              guest=False, dry_run=args.dry_run)))
        return
    if args.real_fix_inputs is not None:
        result = prepare_real_fixes(args.real_fix_inputs.resolve(), args.real_fix_pairs.resolve(),
                                   args.out.resolve(), dry_run=args.dry_run)
        print(json.dumps(dict(requested_pairs=result['requested_pairs'],
            commits=len(result['records']),
            entry_maps=sum(len(r['entry_maps']) for r in result['records']),
            entries=sum(r['entries'] for r in result['records']),
            result=str(args.out.resolve()/'real-fix-packages.json'), dry_run=args.dry_run,
            C_frontends=0, image_CC=0, image_LD=0, image_AR=0, guest=False)))
        return

    results = {r['order']: r for r in
               csv.DictReader((args.tree/STREAM/'results.csv').open())}
    if args.stage:
        wanted = [int(s) for s in args.stage]
    else:
        wanted = [int(o) for o, r in results.items()
                  if r['status'] in ('projected', 'patch_did_not_apply')]
    record = []
    for order in sorted(wanted):
        stage = f'stage-{order:02d}'
        result = results[str(order)]
        entries_path = args.tree/STREAM/stage/'component-version/entries.json'
        entries = json.loads(entries_path.read_text()) if entries_path.is_file() else []
        record.append(dict(order=order, stage=stage, commit=result['commit'],
                           status=result['status'], entries=len(entries),
                           prefix_complete=result['candidate_is_complete_prefix']))
    if args.dry_run:
        print(json.dumps(record, indent=1))
        return

    from runtime.link.image import prepare
    built = []
    for item in record:
        stage = item['stage']
        entries = json.loads((args.tree/STREAM/stage/'component-version/entries.json').read_text())
        target = args.out/stage/'package'
        if entries:
            prepare(entries, target, pack_objects=False)
        item['package'] = str(target) if entries else None
        item['files'] = sum(1 for _ in (target/'files.json').open()) if entries else 0
        built.append(item)
    (args.out/'packages.json').write_text(json.dumps(built, indent=1) + '\n')
    for b in built:
        print(b['stage'], b['commit'][:10], 'entries', b['entries'],
              'package', 'yes' if b['package'] else 'none')


if __name__ == '__main__':
    main()
