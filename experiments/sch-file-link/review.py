#!/usr/bin/env python3
"""Report source-file progress from compiler receipts and actual RT bindings."""
import argparse
import csv
import gzip
import json
import re
from collections import Counter
from pathlib import Path
from prepare import source_files


def read_json(path):
    data = path.read_bytes()
    return json.loads(gzip.decompress(data) if path.suffix == '.gz' else data)


def write_csv(path, rows):
    with path.open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for key in ['members', 'inventory', 'checkpoint', 'linked', 'run', 'out']:
        p.add_argument('--' + key, type=Path, required=True)
    p.add_argument('--kvm', type=Path, help='completed compiled RT guest output directory')
    p.add_argument('--preparation-run', type=Path, action='append', help='additional per-file preparations in a combined switch')
    p.add_argument('--compact-entry-bytes', action='store_true', help='extract counts by arm/version; retain individual bytes in raw output')
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    with a.members.open() as f, a.inventory.open() as i:
        files = source_files(csv.DictReader(f), csv.DictReader(i, delimiter='\t'))
    with a.linked.open() as f:
        linked = {r['function'] for r in csv.DictReader(f)
                  if r.get('linked', r.get('linked_in_place')) in ['1', 'True']}
    prior = set(linked)
    loads = {}
    if a.kvm:
        with gzip.open(a.kvm / 'linked.csv.gz', 'rt') as f:
            linked = {r['function'] for r in csv.DictReader(f)}
        with gzip.open(a.kvm / 'functions.csv.gz', 'rt') as f:
            loads = {r['function']: r for r in csv.DictReader(f)}
        arms, blocks, patches = [], [], []
        oracle = None
        for arm in ['native', 'compiled', 'failure']:
            folder = a.kvm.parent / arm
            summary = read_json(folder / 'summary.json.gz')
            assert summary['errors'] == summary['cold_failures'] == 0
            if arm != 'native':
                assert summary['linked_in_place'] == summary['rolled_back'] == len(linked)
            arms.append(dict(arm=arm, **summary))
            text = gzip.decompress((folder / 'workload.log.gz').read_bytes()).decode()
            windows = list(re.finditer(r'RT_WORK_BLOCK_BEGIN (\d+) (\d+)\n(.*?)RT_WORK_BLOCK_END \1 \2 (\d+)\n', text, re.S))
            assert windows and all(m[4] == '0' for m in windows)
            if oracle is None:
                oracle = windows[0][3]
            assert all(m[3] == oracle for m in windows)
            blocks.append(dict(arm=arm, complete_blocks=len(windows),
                               final_cohort_blocks=sum(int(m[2]) == len(linked) for m in windows),
                               matches_native=True, partial_tail_bytes=len(text[windows[-1].end():])))
            with gzip.open(folder / 'entry-bytes.csv.gz', 'rt') as f:
                for row in csv.DictReader(f):
                    assert row['matched'] == '1'
                    patches.append(dict(arm=arm, **row))
        write_csv(a.out / 'arms.csv', arms)
        write_csv(a.out / 'workload.csv', blocks)
        if a.compact_entry_bytes:
            counts = Counter((r['arm'], r['version']) for r in patches)
            write_csv(a.out / 'entry-bytes.csv', [dict(arm=arm, version=version,
                observations=count, mismatches=0) for (arm, version), count in sorted(counts.items())])
        else:
            write_csv(a.out / 'entry-bytes.csv', patches)
    compiled = {r['function']: r for r in read_json(a.checkpoint)['roots']}
    originals, prepared = [], []
    for run in a.preparation_run or [a.run]:
        originals.extend(read_json(run / 'source-members.json.gz'))
        prepared.extend(dict(r, raw=run) for r in read_json(run / 'prepared/functions.json.gz'))
    preparation = {r['function']: r for r in prepared}
    indices = {r['function']: r['id'] for r in originals}
    missing = {r['function'] for r in originals if r.get('input_source') == 'missing same-run typed input'}
    records = []
    for name, file in sorted(files.items()):
        root = compiled[name]
        row = preparation.get(name, {})
        reason = row.get('reason', '')
        if name in missing:
            row = dict(status='input unavailable', stage='input')
            reason = 'missing same-run typed input'
        directory = row.get('raw', a.run) / 'prepared' / str(indices.get(name, ''))
        if row.get('stage') == 'emit' and (directory / 'component/closure-selection.json.gz').is_file():
            closure = read_json(directory / 'component/closure-selection.json.gz')
            reasons = [f"{d.get('callee', '')}:{d['reason']}:{d.get('status', '')}"
                       for r in closure.get('refused', []) for d in r.get('dependencies', [])]
            if reasons:
                reason = '; '.join(sorted(set(reasons)))
        if row.get('reason') == 'no native entry emitted':
            sites = directory / 'component/entry-sites.json.gz'
            if sites.is_file():
                refused = read_json(sites).get('refused', [])
                refusal = next((r['status'] for r in refused if r['function'] == name), None)
                if refusal:
                    reason = 'native-entry: ' + refusal
        if row.get('stage') in ['source-fields', 'image-link', 'native-boundary']:
            log = directory / (row['stage'] + '.log.gz')
            if log.is_file():
                reason = gzip.decompress(log.read_bytes()).decode(errors='replace').strip().splitlines()[-1]
        load = loads.get(name, {})
        if load and name not in linked and name not in prior:
            log = a.kvm / (name + '-first.verifier.gz')
            if log.is_file():
                reason = ' | '.join(gzip.decompress(log.read_bytes()).decode(errors='replace').strip().splitlines()[-3:])
        records.append(dict(source_file=file, function=name, compiled=root['compiled'],
                            linked_in_place=name in linked, preparation=row.get('status', 'not rerun'),
                            load_first=load.get('load_first', ''), load_second=load.get('load_second', ''),
                            newly_linked=name in linked - prior,
                            stage=row.get('stage', ''), reason=reason or root['compiler_message']))
    write_csv(a.out / 'functions.csv', records)
    first = ['kernel/sched/core.c', 'kernel/sched/fair.c', 'kernel/sched/rt.c', 'kernel/sched/deadline.c']
    ordered = first + sorted(set(files.values()) - set(first))
    write_csv(a.out / 'files.csv', [dict(source_file=file,
        linked_in_place=sum(r['linked_in_place'] for r in records if r['source_file'] == file),
        total=sum(r['source_file'] == file for r in records),
        compiled=sum(r['compiled'] for r in records if r['source_file'] == file)) for file in ordered])
    counts = Counter((r['stage'], r['reason']) for r in records if r['function'] in preparation)
    write_csv(a.out / 'preparation-causes.csv', [dict(stage=stage, reason=reason, functions=count)
        for (stage, reason), count in sorted(counts.items(), key=lambda x: (-x[1], x[0]))])
    print(json.dumps(dict(originals=len(records), linked=sum(r['linked_in_place'] for r in records),
                          prepared=len(prepared), emitted=sum(r['status'] == 'emitted' for r in prepared))))


if __name__ == '__main__':
    main()
