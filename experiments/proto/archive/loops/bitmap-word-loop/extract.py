#!/usr/bin/env python3
"""Report the six real stock loads and retained host construction failures."""
import argparse
import csv
import gzip
import json
import re
import struct
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / 'AGENTS.md').is_file())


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
            if name == b'_find_next_bit':
                code = sections[sym[3]]
                return blob[code[4]+sym[4]:code[4]+sym[4]+sym[5]]
    raise ValueError('Root symbol missing')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--raw', type=Path, required=True)
    raw = parser.parse_args().raw
    final = raw / 'retry' if (raw / 'retry').exists() else raw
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
        for i in range(6):
            (raw/f'{i}-btf.csv.gz').write_bytes(gzip.compress(subprocess.check_output([str(w/'btf'), str(w/f'{i}.o')])))
    btf_rows = []
    rows = []
    baseline = root_bytes(gzip.open(final/'0.o.gz', 'rb').read())
    for i in range(6):
        record = json.loads(read(final / 'loads' / f'{i}.json.gz'))
        log = read(final / 'loads' / f'{i}.verifier.gz')
        libbpf = read(final / 'loads' / f'{i}.libbpf.gz')
        assert not any(s in libbpf for s in ['Error loading .BTF', 'Retrying without BTF', 'BTF is optional, ignoring'])
        btf = list(csv.DictReader(read(raw / f'{i}-btf.csv.gz').splitlines()))
        for item in btf:
            item.update(object=i)
            btf_rows.append(item)
        root = next(r for r in btf if r['name'] == '__wk_btf_' + '_find_next_bit'.encode().hex())
        assert int(root['linkage']) == (i < 2)
        stats = re.findall(r'processed (\d+) insns.*?max_states_per_insn (\d+) total_states (\d+) peak_states (\d+) mark_read (\d+)', log)
        assert stats, f'No verifier statistics for {i}'
        processed, maximum, total, peak, mark_read = map(int, stats[-1])
        terminal = 'admitted' if record['rc'] == 0 else 'jump_complexity' if 'sequence of 8193 jumps' in log else 'instruction_limit' if 'BPF program is too large' in log else 'infinite_loop' if 'infinite loop detected' in log else 'other_rejection'
        diagnostic = '\n'.join(line for line in log.splitlines() if any(s in line for s in ['too complex', 'too large', 'infinite loop', 'invalid', 'not allowed', 'not safe']))[-1200:]
        code = root_bytes(gzip.open(final/f'{i}.o.gz', 'rb').read())
        stack = read(final/f'{i}-stack.log.gz')
        stack_bytes = int(re.search(r'Functions: \[_find_next_bit\]\s+Size: (0x[0-9a-f]+)', stack).group(1), 16)
        rows.append(dict(object=i, linkage='global' if i < 2 else 'static',
                         caller_nbits='0..512' if i in [1, 3, 4, 5] else 'unknown_u64',
                         caller_start='unknown_u64',
                         loop_change='indvars' if i == 4 else 'unfold8' if i == 5 else 'none', body_slots=len(code)//8,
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
    attempts=[]
    failed=raw/'5-unfold.log.gz'
    if failed.exists() and raw!=final:
        code=json.loads(read(failed).split('\n',1)[0])['rc']
        attempts.append(dict(attempt='initial',stage='5-unfold',rc=code,kvm_runs=0,raw=failed.as_posix()))
    attempts.append(dict(attempt='corrected',stage='six-stock-loads',rc=0,kvm_runs=1,raw=(final/'serial.log.gz').as_posix()))
    table('attempts.csv',attempts)
    wk=json.loads(read(final/'wk-row.json.gz'))
    table('wk.csv',[{key:wk[key] for key in ['id','function','instructions','compilation_cache_origin','own_body_verdict','verifier_message','load_verifier_message']}])
    command = json.loads(read(final/'qemu-command.json.gz'))
    serial = read(final/'serial.log.gz')
    version = re.search(r'Linux \(none\) 7\.1\.8[^\r\n]*', serial).group(0)
    table('guest.csv', [dict(image=command[command.index('-kernel')+1], version=version,
                            vcpus=command[command.index('-smp')+1], kvm='-enable-kvm' in command,
                            loads=6, executions=0, raw=(final/'serial.log.gz').as_posix())])
    inspect=w/'inspect'
    if not (raw/'shape.csv.gz').exists():
        import shlex
        flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader','analysis'],text=True))
        argv=list(map(str,['clang++-18','-O2',*flags,'-std=c++17',HERE / 'inspect.cpp','-o',inspect]))
        result=subprocess.run(argv,capture_output=True)
        (raw/'inspect-build.log.gz').write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=result.returncode)).encode()+b'\n'+result.stdout+result.stderr));result.check_returncode()
        (raw/'inspect.cpp.gz').write_bytes(gzip.compress((HERE / 'inspect.cpp').read_bytes()))
        records=[]
        for i in range(6):
            report=subprocess.check_output([str(inspect),str(w/f'{i}.bc')],text=True)
            item=list(csv.DictReader(report.splitlines()))[0];item.update(object=i);records.append(item)
        import io
        stream=io.StringIO();writer=csv.DictWriter(stream,fieldnames=list(records[0]),lineterminator='\n');writer.writeheader();writer.writerows(records)
        (raw/'shape.csv.gz').write_bytes(gzip.compress(stream.getvalue().encode()))
    table('shape.csv',list(csv.DictReader(read(raw/'shape.csv.gz').splitlines())))
    print(json.dumps(rows, indent=2))
    print('CSV bytes:', sum((HERE/n).stat().st_size for n in ['admission.csv', 'btf.csv', 'attempts.csv', 'guest.csv', 'wk.csv', 'shape.csv']))


if __name__ == '__main__':
    main()
