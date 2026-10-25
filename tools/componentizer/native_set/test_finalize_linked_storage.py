#!/usr/bin/env python3
"""Host checks over every real linked allocation; no original body executes."""
import argparse, gzip, json, struct, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"tests"))
from test_elf_types import sections, FIXED, VARIABLE


def decode(raw):
    _, _, _, header, start, length, names, _ = struct.unpack_from('<HBBIIIII', raw)
    strings = raw[header + names:]
    rows = {}; at = header + start
    def name(offset):
        return strings[offset:strings.index(0, offset)].decode()
    while at < header + start + length:
        spelling, info, target = struct.unpack_from('<III', raw, at)
        kind, count = (info >> 24) & 31, info & 65535
        size = 12 + FIXED[kind] * (count if kind in VARIABLE else 1)
        payload = raw[at + 12:at + size]
        if kind in (4, 5, 6, 13, 19):
            stride = FIXED[kind]
            payload = [(name(struct.unpack_from('<I', payload, i * stride)[0]),
                        payload[i * stride + 4:(i + 1) * stride].hex()) for i in range(count)]
        else:
            payload = payload.hex()
        rows[len(rows) + 1] = dict(name=name(spelling), info=info, kind=kind,
                                  count=count, target=target, payload=payload, at=at)
        at += size
    return rows


def main():
    p = argparse.ArgumentParser(__doc__)
    for key in ('tool', 'image', 'out'):
        p.add_argument('--' + key, type=Path, required=True)
    a = p.parse_args(); a.out.mkdir(parents=True, exist_ok=True)
    a.tool = a.tool.resolve(); a.image = a.image.resolve()
    before = sections(a.image.read_bytes())[1]['.BTF'][1]
    types = decode(before); cases = []; commands = []
    def run(label, argv, expected=0):
        argv = list(map(str, argv)); q = subprocess.run(argv, capture_output=True)
        commands.append(dict(case=label, argv=argv, rc=q.returncode))
        (a.out / (label + '.log.gz')).write_bytes(gzip.compress(q.stdout + q.stderr, mtime=0))
        (a.out / 'commands.json.gz').write_bytes(gzip.compress(json.dumps(commands).encode(), mtime=0))
        assert q.returncode == expected, (label, q.returncode, q.stderr.decode())
        return q
    final = a.out / 'final.btf'
    run('all-allocations', [a.tool, a.image, a.image, final])
    after = final.read_bytes(); new = decode(after)
    assert len(after) == len(before) and types.keys() == new.keys()
    preserved = 0
    for ident, original in types.items():
        if original['kind'] == 15:
            if original['name'] == '.data..percpu':
                assert {k:v for k,v in original.items() if k != 'at'} == {k:v for k,v in new[ident].items() if k != 'at'}
            continue
        assert {k:v for k,v in original.items() if k != 'at'} == {k:v for k,v in new[ident].items() if k != 'at'}
        preserved += 1
    cases.append(dict(case='all-allocations', rc=0, non_DATASEC_preserved=preserved, output_bytes=len(after)))
    repeat = a.out / 'repeat.btf'
    run('repeat', [a.tool, a.image, final, repeat]); assert repeat.read_bytes() == after
    cases.append(dict(case='repeat', rc=0, byte_identical=True))
    area = next(t for t in types.values() if t['kind'] == 15 and t['name'] == '.rodata')
    cpu = next(t for t in types.values() if t['kind'] == 15 and t['name'] == '.data..percpu')
    data = next(t for t in types.values() if t['kind'] == 15 and t['name'] == '.data')
    for case in ('size', 'section', 'overlap', 'percpu-extent', 'percpu-offset', 'percpu-member'):
        raw = bytearray(before)
        if case == 'size':
            value = struct.unpack_from('<I', raw, area['at'] + 20)[0]
            struct.pack_into('<I', raw, area['at'] + 20, value + 1)
        elif case == 'section':
            raw[area['at']:area['at'] + 4] = raw[data['at']:data['at'] + 4]
        elif case == 'overlap':
            raw[area['at'] + 24:area['at'] + 36] = raw[area['at'] + 12:area['at'] + 24]
        elif case == 'percpu-extent':
            struct.pack_into('<I', raw, cpu['at'] + 8, cpu['target'] + 8)
        elif case == 'percpu-offset':
            struct.pack_into('<I', raw, cpu['at'] + 16, 8)
        else:
            var_id = struct.unpack_from('<I', raw, cpu['at'] + 12)[0]
            layout = types[types[var_id]['target']]
            offset = struct.unpack_from('<I', raw, layout['at'] + 20)[0]
            struct.pack_into('<I', raw, layout['at'] + 20, offset + 64)
        source = a.out / (case + '.btf'); source.write_bytes(raw)
        output = a.out / (case + '-output.btf'); output.write_bytes(b'preserved-sentinel')
        run(case, [a.tool, a.image, source, output], 7)
        assert output.read_bytes() == b'preserved-sentinel'
        cases.append(dict(case=case, rc=7, published_partial=False))
    stripped = a.out / 'stripped'
    run('strip-input', ['llvm-strip-18', '--strip-all', a.image, '-o', stripped])
    output = a.out / 'stripped-output.btf'
    run('stripped', [a.tool, stripped, a.image, output], 7); assert not output.exists()
    cases.append(dict(case='stripped', rc=7, published_partial=False))
    (a.out / 'summary.json.gz').write_bytes(gzip.compress(json.dumps(cases).encode(), mtime=0))
    print(json.dumps(cases))


if __name__ == '__main__':
    main()
