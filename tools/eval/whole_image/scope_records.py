#!/usr/bin/env python3
"""Read compiler scope metadata without assigning admission or final tiers."""
import argparse
from collections import Counter
import csv
import gzip
import hashlib
import json
from pathlib import Path
import subprocess

from tiers import tier


def packed(path, value):
    path.write_bytes(gzip.compress(json.dumps(value).encode(), mtime=0))


def table(path, records):
    with path.open('w') as stream:
        writer = csv.DictWriter(stream, list(records[0]), lineterminator='\n')
        writer.writeheader(); writer.writerows(records)
    if path.stat().st_size > 1_000_000:
        raise ValueError('CSV exceeds repository limit: '+str(path))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['tool', 'source', 'frozen', 'raw', 'work', 'out']:
        parser.add_argument('--'+name, type=Path, required=True)
    parser.add_argument('--units', action='append', required=True, metavar='LABEL=DIRECTORY')
    args = parser.parse_args()
    if args.work.resolve().is_relative_to('/workspaces'):
        parser.error('scratch belongs on node disk')
    for folder in [args.raw, args.work, args.out]:
        folder.mkdir(parents=True, exist_ok=True)
    with gzip.open(args.source/'compilation-only.jsonl.gz', 'rt') as stream:
        inventory = {int(row['id']): row['function'] for line in stream if (row := json.loads(line))}
    with gzip.open(args.source/'source-names.gz', 'rt') as stream:
        originals = {line.split('\t', 1)[0] for line in stream if '\t' in line}
    frozen = json.loads(gzip.decompress(args.frozen.read_bytes()))
    summaries = []; frozen_rows = []; inputs = []; labels = set()
    for specification in args.units:
        label, separator, directory = specification.partition('=')
        if not separator or not label or label in labels:
            raise ValueError('unit label missing or repeated')
        labels.add(label)
        paths = sorted(Path(directory).resolve().glob('*.bc.gz'), key=lambda p: int(p.name.split('.')[0]))
        if not paths:
            raise ValueError('no saved units: '+directory)
        selected = {int(p.name.split('.')[0]): p for p in paths}
        manifest = args.work/(label+'.tsv')
        manifest.write_text(''.join(f'{i}\t{inventory[i]}\t{p}\n' for i, p in selected.items()))
        before = {i: hashlib.sha256(p.read_bytes()).hexdigest() for i, p in selected.items()}
        command = [str(args.tool.resolve()), '--records', str(manifest.resolve())]
        result = subprocess.run(command, capture_output=True)
        (args.raw/(label+'.jsonl.gz')).write_bytes(gzip.compress(result.stdout, mtime=0))
        (args.raw/(label+'.stderr.gz')).write_bytes(gzip.compress(result.stderr, mtime=0))
        packed(args.raw/(label+'-command.json.gz'), dict(argv=command, returncode=result.returncode))
        result.check_returncode()
        rows = [json.loads(line) for line in result.stdout.splitlines()]
        if [(int(r['id']), r['function']) for r in rows] != [(i, inventory[i]) for i in selected]:
            raise ValueError('metadata report changed the selected function inventory')
        if any(hashlib.sha256(p.read_bytes()).hexdigest() != before[i] for i, p in selected.items()):
            raise ValueError('input changed during metadata read')
        records = [dict(id=int(r['id']), function=r['function'],
            unit_kind='original' if r['function'] in originals else 'helper',
            scope_record_status=r['scope_record_status'], recorded_options=tier(r),
            final_tier_recorded=False, admission_measured=False, binding_measured=False) for r in rows]
        for offset in range(0, len(records), 4000):
            table(args.out/(label+f'-functions-{offset//4000:02d}.csv'), records[offset:offset+4000])
        for (kind, status, options), count in sorted(Counter(
                (r['unit_kind'], r['scope_record_status'], r['recorded_options']) for r in records).items()):
            summaries.append(dict(label=label, unit_kind=kind, scope_record_status=status,
                recorded_options=options, functions=count, input_bytes_unchanged=True,
                final_tier_recorded=False, admission_measured=False, binding_measured=False))
        by_name = {r['function']: r for r in records}
        for cohort, names in frozen.items():
            subset = [by_name[n] for n in names if n in by_name]
            frozen_rows.append(dict(label=label, cohort=cohort, names=len(names),
                read_units=len(subset), no_saved_unit=len(names)-len(subset),
                metadata_records=sum(r['scope_record_status']=='recorded' for r in subset),
                absent_records=sum(r['scope_record_status']=='absent' for r in subset),
                invalid_records=sum(r['scope_record_status']=='invalid' for r in subset),
                input_bytes_unchanged=True, final_tier_recorded=False,
                admission_measured=False, binding_measured=False))
        inputs.extend(dict(label=label, id=i, function=inventory[i], path=str(p), SHA256=before[i])
                      for i, p in selected.items())
        print(json.dumps(dict(label=label, units=len(rows), input_bytes_unchanged=True)), flush=True)
    table(args.out/'results.csv', summaries); table(args.out/'frozen.csv', frozen_rows)
    packed(args.raw/'inputs.json.gz', inputs)
    config = dict(source=str(args.source), frozen=str(args.frozen), units=args.units,
        tool=str(args.tool), tool_SHA256=hashlib.sha256(args.tool.read_bytes()).hexdigest(),
        raw=str(args.raw), input_units=len(inputs), kernel_body_compilations=0, KVM_runs=0,
        whole_image_gain_measured=False, final_tiers_recorded=False)
    (args.out/'config.json').write_text(json.dumps(config, indent=2)+'\n')


if __name__ == '__main__':
    main()
