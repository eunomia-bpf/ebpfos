#!/usr/bin/env python3
"""Audit numeric KOperation calls against source and actual image BTF.

Unchanged instruction bytes can name a different function in another image.
This read-only diagnostic compares names and complete reachable interfaces;
it does not rewrite instructions or prove source/execution equivalence.
"""
import argparse
import csv
import gzip
import json
from pathlib import Path

from scope_btf_compare import types, compare
from scope_codegen import sections
from scope_object_report import code_sections


def read(path):
    data = path.read_bytes()
    return gzip.decompress(data) if path.suffix == '.gz' else data


def image(path):
    data = read(path)
    return types(data if data[:2] == b'\x9f\xeb' else sections(data)['.BTF'])


def reachable(rows, root):
    kept = {0, root}
    while True:
        count = len(kept)
        for index in list(kept): kept.update(rows[index][1])
        for index, (label, edges) in enumerate(rows):
            if label[0] == 17 and edges[0] in kept: kept.add(index)
        if len(kept) == count: break
    mapping = {index: n for n, index in enumerate(sorted(kept))}
    return [(rows[i][0], tuple(mapping[e] for e in rows[i][1])) for i in sorted(kept)]


def function(rows, index):
    if index >= len(rows) or rows[index][0][0] != 12: return ''
    return bytes.fromhex(rows[index][0][1]).decode()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ['config', 'raw', 'report']: p.add_argument('--'+name, type=Path, required=True)
    a = p.parse_args(); config = json.loads(a.config.read_text())
    source = Path(config['source']); expected = image(Path(config['source_BTF']))
    images = {label: image(Path(path)) for label, path in config['images'].items()}
    rows, cache, summaries = [], {}, []
    for entry in config['objects']:
        label, name, index = entry['image'], entry['function'], entry['source_id']
        original = code_sections(read(source/'load-objects'/(str(index)+'.o.gz')))
        actual = code_sections(read(Path(entry['object'])))
        count = mismatches = 0
        for section, code in actual.items():
            before = original.get(section, b'')
            for offset in range(0, len(code), 8):
                call = code[offset:offset+8]
                if call[:2] != b'\x85\x40': continue
                count += 1; old_call = before[offset:offset+8]
                aligned = len(before) == len(code) and old_call[:2] == b'\x85\x40'
                old = int.from_bytes(old_call[4:8], 'little') if aligned else 0
                new = int.from_bytes(call[4:8], 'little')
                old_name, new_name = function(expected, old), function(images[label], new)
                key = label, old, new
                if key not in cache:
                    same = bool(aligned and old_name and old_name == new_name)
                    graph = compare(reachable(expected, old), reachable(images[label], new)) if same else {}
                    cache[key] = same and graph.get('exact_bijection', False)
                equal = cache[key]; mismatches += not equal
                rows.append(dict(image=label, variant=entry['variant'], function=name,
                    source_id=index, section=section, instruction=offset//8,
                    source_id_at_call=old if aligned else '', source_function=old_name,
                    actual_id_at_call=new, actual_function=new_name,
                    source_call_position_aligned=aligned, same_function_and_interface=equal))
        summaries.append(dict(image=label, variant=entry['variant'], function=name,
            source_id=index, KOperation_calls=count, mismatched_calls=mismatches))
    a.raw.mkdir(parents=True, exist_ok=True); a.report.mkdir(parents=True, exist_ok=True)
    (a.raw/'call-bindings.json').write_text(json.dumps(rows, indent=2)+'\n')
    (a.raw/'object-bindings.json').write_text(json.dumps(summaries, indent=2)+'\n')
    for leaf, records in [('E-call-bindings.csv', rows), ('E-object-bindings.csv', summaries)]:
        if not records: continue
        with (a.report/leaf).open('w') as stream:
            writer = csv.DictWriter(stream, list(records[0]), lineterminator='\n')
            writer.writeheader(); writer.writerows(records)
    print(json.dumps(dict(objects=len(summaries), KOperation_calls=len(rows),
        mismatched_calls=sum(r['mismatched_calls'] for r in summaries),
        mismatched_functions=sorted({r['function'] for r in summaries if r['mismatched_calls']}))))


if __name__ == '__main__':
    main()
