#!/usr/bin/env python3
"""Read retained ELF/BTF and scoped preparation results; no code is rewritten."""
import argparse
import csv
import gzip
import json
from pathlib import Path
import struct


def sections(path):
    data = path.read_bytes()
    assert data[:6] == b'\x7fELF\x02\x01'
    offset = struct.unpack_from('<Q', data, 40)[0]
    width, count, names = struct.unpack_from('<HHH', data, 58)
    table = [struct.unpack_from('<IIQQQQIIQQ', data, offset+i*width) for i in range(count)]
    strings = data[table[names][4]:table[names][4]+table[names][5]]
    return {strings[r[0]:].split(b'\0', 1)[0].decode(): (r[2], data[r[4]:r[4]+r[5]]) for r in table}


def types(data):
    magic, version, flags, header, offset, size, strings, string_size = struct.unpack_from('<HBBIIIII', data)
    assert magic == 0xeb9f and version == 1 and not flags
    cursor, end = header+offset, header+offset+size
    result = []
    while cursor < end:
        name, info, value = struct.unpack_from('<III', data, cursor)
        kind, count = (info >> 24) & 31, info & 65535
        payload = {1: 4, 2: 0, 3: 12, 4: 12*count, 5: 12*count, 6: 8*count,
                   7: 0, 8: 0, 9: 0, 10: 0, 11: 0, 12: 0, 13: 8*count,
                   14: 4, 15: 12*count, 16: 0, 17: 4, 18: 0, 19: 12*count}[kind]
        result.append((kind, data[cursor:cursor+12+payload]))
        cursor += 12+payload
    assert cursor == end
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ['image-run', 'rt-image', 'rebase-run', 'out']:
        p.add_argument('--'+name, type=Path, required=True)
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    original = types(sections(a.rt_image)['.BTF'][1])
    seed = types(gzip.decompress((a.image_run/'seed.btf.gz').read_bytes()))
    image = a.image_run/'vmlinux.gz'
    # Read the compressed retained ELF without creating a mutable canonical copy.
    import tempfile
    with tempfile.TemporaryDirectory(prefix='pp-image-report-') as scratch:
        native = Path(scratch)/'vmlinux'
        native.write_bytes(gzip.decompress(image.read_bytes()))
        final = types(sections(native)['.BTF'][1])
    assert seed[:len(original)] == original
    native_seed_path = a.image_run/'native-seed.btf.gz'
    native_seed = types(gzip.decompress(native_seed_path.read_bytes())) if native_seed_path.exists() else original
    assert native_seed[:len(original)] == original and seed[:len(native_seed)] == native_seed
    assert len(seed)-len(native_seed) == 6
    changed = [i for i in range(len(original)) if original[i] != final[i]]
    assert len(changed) == 4 and all(original[i][0] == final[i][0] == 15 for i in changed)
    image_rows = [dict(stage=stage, total_types=len(records), original_types=len(original),
                       original_non_datasec_records_changed=sum(original[i] != records[i] and original[i][0] != 15 for i in range(len(original))),
                       original_functions=sum(kind == 12 for kind, raw in original),
                       appended_functions=sum(kind == 12 for kind, raw in records[len(original):]))
                  for stage, records in [('seed', seed), ('linked image', final)]]
    old = json.loads(gzip.decompress((a.rebase_run/'baseline.json.gz').read_bytes()))
    fresh = {r['function']: r for r in json.loads(gzip.decompress((a.rebase_run/'current-functions.json.gz').read_bytes()))}
    census = []
    for row in old:
        current = fresh[row['function']]
        before = {k: v[1] for k, v in sections(Path(row['object'])).items() if v[0] & 4}
        after = {k: v[1] for k, v in sections(Path(current['object'])).items() if v[0] & 4}
        census.append(dict(function=row['function'], module=row['module'], executable_bytes_before=sum(map(len, before.values())),
                           executable_bytes_after=sum(map(len, after.values())), executable_sections_identical=before == after,
                           source_authority_identical=Path(row['fields']).read_bytes() == Path(current['fields']).read_bytes(),
                           native_btf_id_identical=row['site']['native_btf_id'] == current['site']['native_btf_id']))
    assert len(census) == 272 and all(r['executable_sections_identical'] and r['source_authority_identical'] and r['native_btf_id_identical'] for r in census)
    for name, records in [('image-types', image_rows), ('rebase', census)]:
        with (a.out/(name+'.csv')).open('w', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=list(records[0]), lineterminator='\n')
            writer.writeheader()
            writer.writerows(records)
        assert (a.out/(name+'.csv')).stat().st_size <= 1000000


if __name__ == '__main__':
    main()
