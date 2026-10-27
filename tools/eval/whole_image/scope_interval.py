#!/usr/bin/env python3
"""Read finished scope intervals without changing workers, verdicts or tiers.

Own-body results and complete-load results have separate before availability.
Missing root loads may have named global proofs, but no complete-load outcome.
With completed_baseline enabled, the finished census supplies body admissions;
preparation refusals and missing successful loads stay distinct from rejections.
The report is a finite observation, never a whole-image gain ranking.
"""
import argparse
from collections import Counter
import copy
import csv
import gzip
import hashlib
import json
import io
import os
from pathlib import Path
import sys
from zipfile import ZipFile

CODE = Path(__file__).resolve().parent
sys.path.insert(0, str(CODE.parents[2]))
from subprograms import collect_evidence, configure_names


def packed(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(gzip.compress(json.dumps(value).encode(), mtime=0))


def read(path):
    with gzip.open(path, 'rt') as stream:
        return json.load(stream)


def rows(path):
    with gzip.open(path, 'rt') as stream:
        return [json.loads(line) for line in stream]


def table(path, records):
    if not records:
        path.write_text('observations\n')
        return
    with path.open('w') as stream:
        writer = csv.DictWriter(stream, list(records[0]), lineterminator='\n')
        writer.writeheader(); writer.writerows(records)


def load_baseline(paths):
    result = {}; duplicates = 0
    # Cache transport metadata can differ for the same completed source load.
    keys = ['id', 'function', 'rc', 'own_body_verdict', 'admitted', 'load_verification']
    for path in paths:
        for row in rows(Path(path)):
            index = int(row['id'])
            if index in result:
                if any(result[index].get(key) != row.get(key) for key in keys):
                    raise ValueError('different baseline outcomes: '+str(index))
                duplicates += 1
            else:
                result[index] = row
    return result, duplicates


def load_completed_baseline(source, compiled):
    """Read the finished census, including bodies proved in other loads."""
    summary = read(source/'summary.json.gz')
    if summary.get('diagnostic') or not summary.get('denominator') or summary.get('measured') != summary['denominator']:
        raise ValueError('completed baseline requires a finished census')
    result = {}
    keys = ['id', 'function', 'compiled', 'admitted', 'verification', 'rc',
            'load_verifier_message', 'verifier_message', 'own_body_evidence']
    for leaf in ['per-function.jsonl.gz', 'auxiliary-functions.jsonl.gz']:
        with gzip.open(source/leaf, 'rt') as stream:
            for line in stream:
                row = json.loads(line); index = int(row['id'])
                if index in result:
                    raise ValueError('duplicate completed baseline function')
                result[index] = {key: row[key] for key in keys if key in row}
    if result.keys() != compiled.keys() or any(
            row['function'] != compiled[index]['function'] or
            row['compiled'] != compiled[index]['compiled'] for index, row in result.items()):
        raise ValueError('completed baseline differs from compiled inventory')
    return result


def before_state(index, compiled, loaded, refusals, proofs, completed=None):
    if not compiled[index]['compiled']:
        return dict(own_known=True, load_known=True, own=False, complete=False,
                    state='not_compiled', rc=None, message=compiled[index].get('error', ''))
    if completed is not None:
        row = completed[index]
        if 'rc' in row:
            state = 'loaded'
            if row['admitted'] and loaded.get(index, {}).get('own_body_verdict') != 'admitted' and \
                    (row.get('own_body_evidence') or {}).get('load_id', index) != index:
                state = 'loaded_with_other_body_proof'
        elif row['admitted']:
            state = 'other_load_body_check'
        elif index in refusals:
            state = 'dependency_not_compiled'
        else:
            state = 'completed_'+row['verification']
        message = (','.join(refusals[index]['callees']) if state == 'dependency_not_compiled'
                   else row.get('load_verifier_message', row.get('verifier_message', '')))
        return dict(own_known=True, load_known=True, own=bool(row['admitted']),
                    complete=row.get('rc') == 0, state=state, rc=row.get('rc'),
                    message=message)
    if index in loaded:
        row = loaded[index]
        return dict(own_known=True, load_known=True, own=row.get('own_body_verdict') == 'admitted',
                    complete=row.get('rc') == 0, state='loaded', rc=row.get('rc'),
                    message=row.get('load_verifier_message', row.get('verifier_message', '')))
    if index in refusals:
        return dict(own_known=True, load_known=True, own=False, complete=False,
                    state='dependency_not_compiled', rc=None,
                    message=','.join(refusals[index]['callees']))
    proof = proofs[index]
    if proof.get('own_body_verdict') in ['admitted', 'rejected']:
        return dict(own_known=True, load_known=False, own=proof['own_body_verdict'] == 'admitted',
                    complete=None, state='other_load_body_check', rc=None,
                    message=proof.get('verifier_message', ''))
    return dict(own_known=False, load_known=False, own=None, complete=None,
                state='pending', rc=None, message='')


def readback(config, changed, raw):
    """Read exact saved cache triplets and their original complete KVM archives."""
    import run as runner
    from cache import verdict_key
    from retention import load_records
    from verdict_protocol import VerdictProtocols
    cache = Path(config.get('cache', 'results/wk-cache'))
    output = []; wanted = {}; archive_details = []
    for option, case in config['options'].items():
        directory = Path(case['raw']); identity = read(directory/'identity.json.gz')
        protocol = runner.load_protocol(directory, memory_mb=4096)
        if identity.get('native_module_SHA256'):
            protocol['native_module_sha256'] = identity['native_module_SHA256']
        protocols = VerdictProtocols(directory, protocol)
        for saved in [r for r in changed if r['option'] == option]:
            index = saved['id']
            obj = gzip.decompress((directory/'load-objects'/f'{index}.o.gz').read_bytes())
            key = verdict_key(obj, identity['image']['image.bzImage'], identity['image']['vmlinux.btf'],
                              identity['compiler']['loader'], protocols.for_object(obj, index))
            path = cache/'records'/key[:2]/(key+'.zip')
            data = path.read_bytes()
            with ZipFile(io.BytesIO(data)) as archive:
                receipt = json.loads(archive.read('record.json'))
                payload = {name: archive.read(name) for name in ['json', 'verifier', 'libbpf']}
            row = dict(id=index, function=saved['function'], compiled=True)
            runner.apply_verdict(row, json.loads(payload['json']), payload['verifier'].decode(errors='replace'),
                                 payload['libbpf'].decode(errors='replace'))
            if row['rc'] != saved['rc'] or row['own_body_verdict'] != saved['own_body_verdict']:
                raise ValueError('direct raw outcome differs: '+option+' '+str(index))
            origin = receipt['origin']; archive_path = Path(origin['run'])/'kvm'/origin['archive']
            wanted.setdefault(archive_path, {})[int(origin['load_id'])] = payload
            destination = raw/'raw-readback'/option/(str(index)+'.zip')
            destination.parent.mkdir(parents=True, exist_ok=True); destination.write_bytes(data)
            output.append(dict(option=option, id=index, function=saved['function'], raw_rc=row['rc'],
                raw_own_body_verdict=row['own_body_verdict'], saved_rc=saved['rc'],
                saved_own_body_verdict=saved['own_body_verdict'], outcomes_equal=True,
                saved_load_class=saved['load_class'], current_load_class=row.get('load_verifier_class'),
                new_KVM_runs=0, archive=str(archive_path), copied_zip_SHA256=hashlib.sha256(data).hexdigest()))
    for path, targets in wanted.items():
        found = set()
        for index, payload in load_records(path):
            if index in targets:
                if payload != targets[index]:
                    raise ValueError('cache differs from original archive: '+str(path)+' '+str(index))
                found.add(index)
        if found != targets.keys():
            raise ValueError('original archive lacks selected records: '+str(path))
        command = path.with_name(path.name.removesuffix('-output.tar.gz')+'-command.json.gz')
        actual = read(command); argv = actual['argv']
        if '-enable-kvm' not in argv or argv[argv.index('-smp')+1] != '4' or argv[argv.index('-m')+1] != '4096':
            raise ValueError('original guest settings differ: '+str(path))
        destination = raw/'kvm'/(str(len(archive_details))+'-'+path.name)
        destination.parent.mkdir(exist_ok=True)
        if not destination.exists():
            os.link(path, destination)
        archive_details.append(dict(path=str(path), command_path=str(command), command=actual,
            selected_ids=sorted(targets), complete_archive_decoded=True,
            SHA256=hashlib.sha256(path.read_bytes()).hexdigest()))
    packed(raw/'raw-readback.json.gz', output); packed(raw/'original-archives.json.gz', archive_details)
    return output, len(archive_details)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['config', 'raw', 'report']:
        parser.add_argument('--'+name, type=Path, required=True)
    parser.add_argument('--readback', action='store_true', help='Decode changed records and their original KVM archives')
    args = parser.parse_args()
    config = json.loads(args.config.read_text())
    source = Path(config['source'])
    raw, report = args.raw, args.report
    raw.mkdir(parents=True, exist_ok=True); report.mkdir(parents=True, exist_ok=True)
    with gzip.open(source/'function-debug-names.tsv.gz', 'rt') as stream:
        configure_names(list(csv.reader(stream, delimiter='\t')))
    compiled = {int(row['id']): row for row in rows(source/'compilation-only.jsonl.gz')}
    completed = load_completed_baseline(source, compiled) if config.get('completed_baseline') else None
    loaded, duplicate = load_baseline(config['baseline_inputs'])
    refusals = {int(row['id']): row for row in read(source/'load-dependency-refusals.json.gz')['rows']}
    if loaded.keys() & refusals.keys():
        raise ValueError('baseline load and preparation refusal overlap')
    proofs = {index: dict(id=index, function=row['function'], compiled=row['compiled'], admitted=False)
              for index, row in compiled.items()}
    for index, row in loaded.items():
        proofs[index] = copy.deepcopy(row)
    collect_evidence(list(proofs.values()))
    frozen = read(Path(config['frozen']))
    with gzip.open(source/'source-names.gz', 'rt') as stream:
        originals = {line.split('\t', 1)[0] for line in stream if '\t' in line}
    records = []; summaries = []; batches = []; inputs = []
    baseline_paths = [Path(p) for p in config['baseline_inputs']]
    if completed is not None:
        baseline_paths += [source/leaf for leaf in
                           ['summary.json.gz', 'per-function.jsonl.gz', 'auxiliary-functions.jsonl.gz']]
    for path in baseline_paths:
        inputs.append(dict(path=str(path), SHA256=hashlib.sha256(path.read_bytes()).hexdigest()))
    for option, case in config['options'].items():
        directory = Path(case['raw']); start, end = case['first'], case['last']
        previous = set(); selected = set(); measurements = []
        for number in range(1, end+1):
            batch = f'{option}-follow-{number:04d}'
            folder = directory/'ready-verification'/batch
            if number < start:
                previous.update(int(row['id']) for row in rows(folder/'selection.jsonl.gz'))
                continue
            outcome = rows(folder/'functions.jsonl.gz'); selection = rows(folder/'selection.jsonl.gz')
            if [(r['id'], r['function']) for r in selection] != [(r['id'], r['function']) for r in outcome]:
                raise ValueError('unfinished or changed selection: '+batch)
            indices = {int(row['id']) for row in outcome}
            if len(indices) != len(outcome) or indices & (previous | selected):
                raise ValueError('overlapping interval: '+batch)
            selected.update(indices)
            summary = read(folder/'summary.json.gz')
            if summary['programs'] != len(outcome):
                raise ValueError('summary count differs: '+batch)
            batches.append(dict(option=option, batch=batch, **summary))
            packed(raw/'batches'/batch/'rows.json.gz', outcome)
            for leaf in ['functions.jsonl.gz', 'selection.jsonl.gz', 'summary.json.gz']:
                path = folder/leaf
                inputs.append(dict(path=str(path), SHA256=hashlib.sha256(path.read_bytes()).hexdigest()))
            for row in outcome:
                index = int(row['id']); before = before_state(index, compiled, loaded, refusals, proofs, completed)
                if row['function'] != compiled[index]['function']:
                    raise ValueError('function name changed')
                record = dict(option=option, batch=batch, id=index, function=row['function'],
                    unit_kind='original' if row['function'] in originals else 'helper',
                    before_compiled=compiled[index]['compiled'], before_state=before['state'],
                    before_own_known=before['own_known'], before_load_known=before['load_known'],
                    before_own_admitted=before['own'], own_admitted=row.get('own_body_verdict') == 'admitted',
                    before_complete_load=before['complete'], complete_load=row.get('rc') == 0,
                    before_rc=before['rc'], rc=row.get('rc'), own_body_verdict=row.get('own_body_verdict'),
                    load_class=row.get('load_verifier_class'), before_message=before['message'],
                    message=row.get('load_verifier_message', ''), tier='unrecorded', whole_image=False)
                records.append(record); measurements.append(record)
        summary = dict(option=option, batches=end-start+1, programs=len(measurements),
            original_functions=sum(r['unit_kind'] == 'original' for r in measurements),
            helpers=sum(r['unit_kind'] == 'helper' for r in measurements),
            own_body_admitted=sum(r['own_admitted'] for r in measurements),
            complete_loads=sum(r['complete_load'] for r in measurements),
            reused=sum(b['verification']['reused'] for b in batches if b['option'] == option),
            fresh_verdicts=sum(b['verification']['fresh_verdicts'] for b in batches if b['option'] == option),
            newly_compiled_roots=sum(not r['before_compiled'] for r in measurements),
            own_before_known=sum(r['before_own_known'] for r in measurements),
            own_before_pending=sum(not r['before_own_known'] for r in measurements),
            load_before_known=sum(r['before_load_known'] for r in measurements),
            load_before_pending=sum(not r['before_load_known'] for r in measurements))
        for prefix, known, old, new in [('own', 'before_own_known', 'before_own_admitted', 'own_admitted'),
                                       ('complete_load', 'before_load_known', 'before_complete_load', 'complete_load')]:
            summary[prefix+'_gains'] = sum(r[known] and r[new] and not r[old] for r in measurements)
            summary[prefix+'_losses'] = sum(r[known] and r[old] and not r[new] for r in measurements)
        summary.update(rc0_without_root_proof=sum(r['complete_load'] and not r['own_admitted'] for r in measurements),
                       whole_image_gain_measured=False)
        summaries.append(summary)
    changes = [r for r in records if (r['before_own_known'] and r['before_own_admitted'] != r['own_admitted']) or
               (r['before_load_known'] and r['before_complete_load'] != r['complete_load'])]
    frozen_rows = []
    for option in config['options']:
        for label, names in frozen.items():
            subset = [r for r in records if r['option'] == option and r['function'] in names]
            frozen_rows.append(dict(option=option, list=label, names=len(names), observed=len(subset),
                own_gains=sum(r['before_own_known'] and r['own_admitted'] and not r['before_own_admitted'] for r in subset),
                own_losses=sum(r['before_own_known'] and r['before_own_admitted'] and not r['own_admitted'] for r in subset),
                complete_load_gains=sum(r['before_load_known'] and r['complete_load'] and not r['before_complete_load'] for r in subset),
                complete_load_losses=sum(r['before_load_known'] and r['before_complete_load'] and not r['complete_load'] for r in subset),
                binding_replay=False))
    stops = []
    for option in config['options']:
        counts = Counter(r['load_class'] or 'unclassified' for r in records if r['option'] == option and not r['complete_load'])
        stops.extend(dict(option=option, rank=n, failure_class=label, functions=count, whole_image=False)
                     for n, (label, count) in enumerate(counts.most_common(), 1))
    for name, value in [('results', summaries), ('functions', records), ('changes', changes),
                        ('frozen', frozen_rows), ('failures', stops)]:
        table(report/(name+'.csv'), value)
        packed(raw/(name+'.json.gz'), value)
    packed(raw/'batches.json.gz', batches); packed(raw/'inputs.json.gz', inputs)
    packed(raw/'baseline-proofs.json.gz', list(proofs.values()))
    checked, archives = readback(config, changes, raw) if args.readback else ([], 0)
    if args.readback:
        table(report/'raw-readback.csv', [{k: v for k, v in row.items() if k not in ['archive', 'copied_zip_SHA256']}
                                         for row in checked])
    (report/'config.json').write_text(json.dumps(dict(config, raw=str(raw), baseline_loads=len(loaded),
        duplicate_baseline_records=duplicate, compiler_calls=0, new_KVM_runs=0,
        raw_triplet_readbacks=len(checked), original_guest_archives=archives,
        whole_image_gain_measured=False, final_tiers_recorded=False), indent=2)+'\n')
    print(json.dumps(summaries), flush=True)


if __name__ == '__main__':
    main()
