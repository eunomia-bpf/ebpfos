#!/usr/bin/env python3
"""Read WK's saved guest output; no builds, guest execution or kernel edits."""
import base64
import csv
import gzip
import importlib.util
import io
import json
from pathlib import Path
import re
import tarfile

ROOT = Path(__file__).resolve().parents[2]
SHUTDOWN = 'reboot: Power off not available: System halted instead'


def decode_serial(text):
    if 'WK_COMPLETE' not in text: raise ValueError('guest output incomplete')
    encoded = text.split('WK_RESULTS_BEGIN', 1)[1].split('WK_RESULTS_END', 1)[0]
    removed = encoded.count(SHUTDOWN)
    # Observed in guest 0: this exact printk interrupted a base64 line. Keep
    # the original serial and validate the complete recovered gzip checksum.
    encoded = encoded.replace(SHUTDOWN, '')
    data = base64.b64decode(''.join(encoded.split()), validate=True)
    gzip.decompress(data)
    return data, removed


def read_results(data):
    plain = gzip.decompress(data)
    with tarfile.open(fileobj=io.BytesIO(plain), mode='r:') as archive:
        contents = {m.name.removeprefix('./'): archive.extractfile(m).read()
                    for m in archive if m.isfile()}
    results = {}
    for name, body in contents.items():
        if not name.endswith('.json'): continue
        index = int(name.removesuffix('.json'))
        row = json.loads(body)
        row['diagnostic_gaps'] = [kind for kind in ['verifier', 'libbpf']
                                  if f'{index}.{kind}' not in contents]
        for kind in ['verifier', 'libbpf']:
            row[kind+'_log'] = contents.get(f'{index}.{kind}', b'').decode(errors='replace')
        results[index] = row
    return results


def merge_result(collected, index, measured):
    if index in collected and collected[index] != measured:
        raise ValueError('conflicting collected stock result: '+str(index))
    collected[index] = measured


def recover_run(run):
    """Conjoin all compiler rows with collected stock verdicts, never a prefix."""
    with gzip.open(run/'functions.tsv.gz', 'rt') as stream:
        inventory = list(csv.DictReader(stream, delimiter='\t'))
    with tarfile.open(ROOT/'results/m2-linear-sha-round-20261007.tar.gz') as archive:
        census = json.load(archive.extractfile('m2-linear-sha-round-20261007/census.json'))
    original = {r['function'] for r in census['call_graph'] if not r['declaration']}
    rows = {}
    for record in inventory:
        index = int(record['id'])
        with gzip.open(run/'rows'/f'{index}.json.gz', 'rt') as stream: row = json.load(stream)
        row.update(admitted=False, verification='not_compiled' if not row['compiled'] else 'load_pending')
        rows[index] = row
    candidates = {int(p.name.split('.', 1)[0]) for p in (run/'load-objects').glob('*.o.gz')}
    # A complete compilation checkpoint does not establish completed load
    # preparation. WK prints this line only after every preparation future.
    preparation = ROOT/'.build/wk-whole-kernel/leaf-resumed.log'
    lines = preparation.read_text().splitlines()
    header = f'resume {run.resolve()}; completed compiler rows {len(rows)}'
    checkpoint = f'compiled {sum(r["compiled"] for r in rows.values())}; stock-load candidates {len(candidates)}'
    if header not in lines or checkpoint not in lines:
        raise ValueError('no completed load-preparation checkpoint for this run')
    spec = importlib.util.spec_from_file_location('wk_saved_verdicts', ROOT/'experiments/wk-whole-kernel/run.py')
    wk = importlib.util.module_from_spec(spec); spec.loader.exec_module(wk)
    collected = {}; repairs = []; errors = []
    folders = [run/'kvm', *run.glob('interrupted-kvm-*')]
    serials = sorted(path for folder in folders for path in folder.glob('*.serial.gz'))
    for path in serials:
        try:
            with gzip.open(path, 'rt', errors='replace') as stream: text = stream.read()
            data, removed = decode_serial(text)
            results = read_results(data)
        except (ValueError, IndexError, OSError, EOFError, tarfile.TarError) as error:
            errors.append(dict(serial=str(path), error=str(error))); continue
        if removed: repairs.append(dict(serial=str(path), shutdown_messages_removed=removed))
        for index, measured in results.items():
            if index not in candidates: raise ValueError('stock result absent from prepared candidates: '+str(index))
            merge_result(collected, index, measured)
    for index, measured in collected.items():
        raw = measured.pop('verifier_log'); libbpf = measured.pop('libbpf_log')
        wk.apply_verdict(rows[index], measured, raw, libbpf)
        row = rows[index]
        if row['diagnostic_gaps'] and not row['admitted']:
            # Missing stdout does not turn a visible stock instruction
            # failure into a BTF failure, or invent an extern diagnostic.
            stock = bool(re.search(r'^Validating .* func#|^processed \d+ insns|^\d+: \([0-9a-f]+\)', raw, re.M))
            if stock:
                row.update(verification='verifier_failure', stock_verifier_attempted=True)
            else:
                row.update(verification='diagnostic_gap', verifier_class='missing_diagnostic',
                           verifier_message='missing '+','.join(row['diagnostic_gaps'])+' log')
    for index, row in rows.items():
        if row['compiled'] and index not in candidates:
            row.update(verification='load_preparation_failure', verifier_class='no_prepared_object',
                       verifier_message='compiler emitted a body; load preparation produced no object')
    source = [r for r in rows.values() if r['function'] in original]
    auxiliary = [r for r in rows.values() if r['function'] not in original]
    if {r['function'] for r in source} != original or len(source) != 20965:
        raise ValueError('original source checkpoint incomplete')
    collection = dict(candidates=len(candidates), collected=len(collected),
                      pending=sorted(candidates-set(collected)), repairs=repairs, errors=errors,
                      diagnostic_gaps=[dict(id=i,function=r['function'],missing=r['diagnostic_gaps'])
                                       for i in collected if (r := rows[i])['diagnostic_gaps']])
    summary = dict(denominator=20965, measured=len(source), diagnostic=False,
                   collection_complete=set(collected)==candidates,
                   closure_complete=None, recovered_collection=collection)
    if (run/'summary.json.gz').exists():
        with gzip.open(run/'summary.json.gz', 'rt') as stream: published = json.load(stream)
        summary.update(closure_complete=published['closure_complete'],
                       delta=published.get('delta'), previous=published.get('previous'))
        # Preserve diagnosed preparation failures from WK's final table; no
        # stock load occurred for these rows. Only collected load logs are
        # reclassified by the current parser.
        with gzip.open(run/'per-function.jsonl.gz', 'rt') as stream:
            for line in stream:
                saved = json.loads(line); index = int(saved['id'])
                if rows[index]['verification'] == 'load_preparation_failure' and not saved['admitted']:
                    for key in ['verification', 'verifier_class', 'verifier_message',
                                'verifier_instruction', 'stock_verifier_attempted']:
                        if key in saved: rows[index][key] = saved[key]
    return source, inventory, summary, auxiliary
