#!/usr/bin/env python3
"""Report the five real stock loads and retained host construction failures."""
import argparse
import csv
import gzip
import json
import re
import struct
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / 'tools/jobs/__init__.py').is_file())


def read(path):
    return gzip.open(path, 'rt').read()


def table(name, rows):
    with (HERE / name).open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    assert (HERE / name).stat().st_size <= 1_000_000


def root_bytes(blob):
    # ELF reading for the report only; no object/bytecode modification.
    assert blob[:6] == b'\x7fELF\x02\x01'
    offset = struct.unpack_from('<Q', blob, 40)[0]
    stride, count = struct.unpack_from('<HH', blob, 58)
    sections = [struct.unpack_from('<IIQQQQIIQQ', blob, offset + i * stride) for i in range(count)]
    for section in sections:
        if section[1] != 2:
            continue
        strings = sections[section[6]]
        names = blob[strings[4]:strings[4]+strings[5]]
        for n in range(section[5] // section[9]):
            sym = struct.unpack_from('<IBBHQQ', blob, section[4] + n * section[9])
            name = names[sym[0]:].split(b'\0', 1)[0]
            if name == b'__zone_watermark_ok':
                code = sections[sym[3]]
                return blob[code[4]+sym[4]:code[4]+sym[4]+sym[5]]
    raise ValueError('Root symbol missing')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--raw', type=Path, required=True)
    raw = parser.parse_args().raw
    final = raw / 'final-corrected' if (raw / 'final-corrected').exists() else raw
    w = final / 'work'
    if not (raw / '0-btf.csv.gz').exists():
        argv = ['clang++-18', '-O2', '-I', ROOT/'kernel/tools/lib', '-I', ROOT/'kernel/tools/include',
                HERE / 'btf.cpp', '/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a',
                '-lelf', '-lz', '-lzstd', '-o', w/'btf']
        argv = list(map(str, argv))
        build = subprocess.run(argv, capture_output=True)
        (raw/'btf-build.log.gz').write_bytes(gzip.compress(json.dumps(dict(argv=argv, rc=build.returncode)).encode()+b'\n'+build.stdout+build.stderr))
        build.check_returncode()
        (raw/'btf.cpp.gz').write_bytes(gzip.compress((HERE / 'btf.cpp').read_bytes()))
        for i in range(5):
            (raw/f'{i}-btf.csv.gz').write_bytes(gzip.compress(subprocess.check_output([str(w/'btf'), str(w/f'{i}.o')])))
    btf_rows = []
    rows = []
    baseline = root_bytes(gzip.open(final/'0.o.gz', 'rb').read())
    for i in range(5):
        record = json.loads(read(final / 'loads' / f'{i}.json.gz'))
        log = read(final / 'loads' / f'{i}.verifier.gz')
        libbpf = read(final / 'loads' / f'{i}.libbpf.gz')
        assert not any(s in libbpf for s in ['Error loading .BTF', 'Retrying without BTF', 'BTF is optional, ignoring'])
        btf = list(csv.DictReader(read(raw / f'{i}-btf.csv.gz').splitlines()))
        for item in btf:
            item.update(object=i)
            btf_rows.append(item)
        root = next(r for r in btf if r['name'] == '__wk_btf_' + '__zone_watermark_ok'.encode().hex())
        assert int(root['linkage']) == (i < 2)
        stats = re.findall(r'processed (\d+) insns.*?max_states_per_insn (\d+) total_states (\d+) peak_states (\d+) mark_read (\d+)', log)
        assert stats, f'No verifier statistics for {i}'
        processed, maximum, total, peak, mark_read = map(int, stats[-1])
        terminal = 'admitted' if record['rc'] == 0 else 'jump_complexity' if 'sequence of 8193 jumps' in log else 'instruction_limit' if 'BPF program is too large' in log else 'other_rejection'
        diagnostic = '\n'.join(line for line in log.splitlines() if any(s in line for s in ['too complex', 'too large', 'infinite loop', 'invalid', 'not allowed', 'not safe']))[-1200:]
        code = root_bytes(gzip.open(final/f'{i}.o.gz', 'rb').read())
        stack = read(final/f'{i}-stack.log.gz')
        stack_bytes = int(re.search(r'Functions: \[__zone_watermark_ok\]\s+Size: (0x[0-9a-f]+)', stack).group(1), 16)
        rows.append(dict(object=i, linkage='global' if i < 2 else 'static',
                         caller_order='0..10' if i in [1, 3, 4] else 'unknown_u32',
                         inner_unroll=int(i == 4), body_slots=len(code)//8,
                         body_bytes_equal_baseline=int(code == baseline), stack_bytes=stack_bytes,
                         **record, instruction_count_kind='translated' if record['rc'] == 0 else 'emitted',
                         root_independent_check=int('Validating ' + root['name'] + '()' in log),
                         processed=processed, max_states_per_insn=maximum,
                         total_states=total, peak_states=peak, mark_read=mark_read,
                         verdict=terminal, diagnostic=diagnostic,
                         raw=(final/'loads'/f'{i}.verifier.gz').as_posix()))
    assert all(r['body_bytes_equal_baseline'] == 1 for r in rows[:4])
    table('admission.csv', rows)
    table('btf.csv', btf_rows)
    attempts = []
    for label, folder, stage in [('initial', raw, '2-shape'), ('retry', raw/'retry', 'shape-build'),
                                 ('final', raw/'final', '2-shape'), ('final-corrected', final, 'shape-build')]:
        path = folder / (stage + '.log.gz')
        if path.exists():
            text = read(path)
            invocation = json.loads(text.split('\n', 1)[0])
            attempts.append(dict(attempt=label, stage=stage, rc=invocation['rc'],
                                 kvm_runs=int(label == 'final-corrected'), raw=path.as_posix()))
    if (raw/'extract-first.py.gz').exists():
        attempts.append(dict(attempt='extract-first', stage='guest-version-parser', rc=1,
                             kvm_runs=0, raw=(raw/'extract-first.py.gz').as_posix()))
    table('attempts.csv', attempts)
    command = json.loads(read(final/'qemu-command.json.gz'))
    serial = read(final/'serial.log.gz')
    version = re.search(r'Linux \(none\) 7\.1\.8[^\r\n]*', serial).group(0)
    table('guest.csv', [dict(image=command[command.index('-kernel')+1], version=version,
                            vcpus=command[command.index('-smp')+1], kvm='-enable-kvm' in command,
                            loads=5, executions=0, raw=(final/'serial.log.gz').as_posix())])
    print(json.dumps(rows, indent=2))
    print('CSV bytes:', sum((HERE/n).stat().st_size for n in ['admission.csv', 'btf.csv', 'attempts.csv', 'guest.csv']))


if __name__ == '__main__':
    main()
