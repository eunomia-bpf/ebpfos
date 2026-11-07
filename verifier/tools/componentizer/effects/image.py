"""Produce one source-effects CSV for the selected IR/BTF and analyzer build.

The CSV is an inventory with explicit unknown effects, not admission evidence.
Per-export compatibility still uses source_effects.cpp's control-flow report.
"""
import argparse
import collections
import contextlib
import csv
import fcntl
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

FORMAT = 1
COLUMNS = ['kind', 'function', 'instruction', 'btf_id', 'type', 'field', 'offset', 'bytes',
           'minimum', 'maximum', 'value_kind', 'property', 'callee', 'operation',
           'source', 'read_promotion', 'detail']


def tsv(path):
    with Path(path).open() as stream:
        yield from csv.DictReader(stream, delimiter='\t')


def assemble(stage, destination):
    with destination.open('w') as stream:
        writer = csv.DictWriter(stream, fieldnames=COLUMNS, lineterminator='\n')
        writer.writeheader()
        def emit(kind, row, source, **details):
            result = {k: v for k, v in row.items() if k in COLUMNS}
            result.update(kind=kind, source=source, read_promotion='0')
            result.update(details)
            writer.writerow(result)
        with (stage / 'protocols.csv').open() as source:
            for row in csv.DictReader(source):
                emit(row['kind'], row, row['source'])
        for row in tsv(stage / 'fields.hints.writers.tsv'):
            exact = row['exact_value'] == '1'
            assert not exact or row['maximum']
            emit('initializer' if row['instruction'] == 'initializer' else 'field_write', row, 'source_scalar_writer',
                 minimum=row['maximum'] if exact else ('0' if row['maximum'] else ''),
                 value_kind='exact_unsigned_word' if exact else 'unsigned_upper_bound' if row['maximum'] else 'unknown_new_word',
                 detail=row['evidence'] + '; final value only; intermediate/alias/phase obligations retained')
        for row in tsv(stage / 'fields.hints.writers.tsv.pointers.tsv'):
            emit('initializer' if row['instruction'] == 'initializer' else 'field_write', row, 'source_pointer_writer',
                 value_kind=row['value_obligation'],
                 detail='conditional=' + row['conditional'] + '; pointee/origin/lifetime/publication need proof')
        for row in tsv(stage / 'fields.hints.writers.tsv.reads.tsv'):
            emit('field_read', row, 'source_field_binding',
                 detail='unresolved_instance=' + row['unresolved_storage'] + '; no read capability or failed-PC attribution')
        for row in tsv(stage / 'fields.hints.writers.tsv.effects.tsv'):
            emit('memory_effect', row, 'source_memory_effect', operation=row['effect'],
                 detail='whole_field=' + row['whole_field'] + '; phase_obligation=' + row['phase_obligation'])
        for row in tsv(stage / 'fields.hints.writers.tsv.unknown.tsv'):
            emit('unknown', row, 'source_writer_obligation', operation=row['reason'],
                 detail='count_domain=' + row['count_domain'])
        for row in tsv(stage / 'fields.hints'):
            assert row['read_promotion'] == '0'
            emit('field_hint', row, 'linux_annotation_or_inference',
                 detail='writes=' + row['writes'] + '; unknown=' + row['unknown_writers'] +
                 '; writer_graph_closed=' + row['writer_graph_closed'] + '; ' + row['obligation'])


def summarize(image, output, frontier=None):
    counts, functions, protocols, hints, reads = collections.Counter(), set(), collections.Counter(), set(), []
    with image.open() if isinstance(image, Path) else contextlib.nullcontext(image) as stream:
        for row in csv.DictReader(stream):
            counts[row['kind']] += 1
            if row['kind'] == 'function':
                functions.add(row['function'])
            if row['kind'] in ('lock', 'rcu', 'refcount', 'lock_annotation'):
                protocols[(row['kind'], row['source'])] += 1
            if row['kind'] == 'field_hint':
                hints.add((row['btf_id'], row['offset']))
            if frontier and row['kind'] == 'field_read':
                reads.append((row['function'], (row['btf_id'], row['offset'])))
            assert row['read_promotion'] == '0'
    summary = [dict(kind='scope', item='source_functions', count=len(functions))]
    summary += [dict(kind='inventory', item=k, count=v) for k, v in sorted(counts.items())]
    summary += [dict(kind='protocol_observations', item=k + ':' + s, count=v) for (k, s), v in sorted(protocols.items())]
    if frontier:
        with Path(frontier).open() as stream:
            stops = {r['function']: r['stop_class'] for r in csv.DictReader(stream)}
        related = {name for name, key in reads if key in hints and name in stops}
        for category, count in sorted(collections.Counter(stops.values()).items()):
            summary.append(dict(kind='retained_stop_class', item=category, count=count,
                                associated_functions=sum(stops[n] == category for n in related),
                                verified_gain=0, linked_gain=0,
                                detail='source association only; no accepted hints or admission rerun'))
    summary.append(dict(kind='delivered', item='accepted_field_read_facts', count=0))
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open('w') as stream:
        writer = csv.DictWriter(stream, fieldnames=['kind', 'item', 'count', 'associated_functions',
                                                  'verified_gain', 'linked_gain', 'detail'], lineterminator='\n')
        writer.writeheader()
        writer.writerows(summary)
    return dict(functions=len(functions), rows=sum(counts.values()), unknown=counts['unknown'])


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('input', 'btf', 'field-reader', 'protocol-reader', 'output'):
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--summary', type=Path)
    parser.add_argument('--frontier', type=Path, help='retained verifier-stop CSV, for source associations only')
    parser.add_argument('--retain-work', type=Path, help='retain analyzer tables for migration checks')
    args = parser.parse_args(argv)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='source-effects-') as temporary:
        stage = Path(temporary)
        commands = [
            [str(args.protocol_reader.resolve()), '--input', str(args.input.resolve()),
             '--inventory', '--output', str(stage / 'protocols.csv')],
            [str(args.field_reader.resolve()), '--input', str(args.input.resolve()), '--btf', str(args.btf.resolve()),
             '--table', str(stage / 'fields.scalar'), '--report', str(stage / 'fields.sites'),
             '--pointer-table', str(stage / 'fields.pointers'), '--nullability', str(stage / 'fields.nulls'),
             '--field-hints', str(stage / 'fields.hints'), '--complete-image']]
        for command in commands:
            subprocess.run(command, check=True)
        assemble(stage, args.output)
        if args.retain_work:
            args.retain_work.mkdir(parents=True, exist_ok=True)
            for path in stage.iterdir():
                shutil.copyfile(path, args.retain_work / path.name)
    with args.output.open() as stream:
        counts = summarize(stream, args.summary, args.frontier) if args.summary else {}
    print(json.dumps(dict(image_csv=str(args.output.resolve()), **counts)))
