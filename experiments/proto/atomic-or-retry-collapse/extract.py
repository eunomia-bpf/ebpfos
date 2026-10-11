#!/usr/bin/env python3
"""Separate stock proof, failed invocation attempts and L1 execution evidence."""
import argparse
import csv
import gzip
import json
import re
import struct
from pathlib import Path

HERE = Path(__file__).resolve().parent


def read(path):
    return gzip.open(path, 'rt').read()


def table(name, rows):
    with (HERE / name).open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    assert (HERE / name).stat().st_size <= 1_000_000


def root_bytes(blob, root):
    # Read ELF only; never rewrite bytecode.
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
            if names[sym[0]:].split(b'\0', 1)[0].decode() == root:
                code = sections[sym[3]]
                return blob[code[4]+sym[4]:code[4]+sym[4]+sym[5]]
    raise ValueError(root)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--raw', type=Path, required=True)
    raw = parser.parse_args().raw
    variants = json.loads(read(raw / 'variants.json.gz'))
    admissions, btf_rows, shapes = [], [], []
    for v in variants:
        i, name = v['object'], v['function']
        record = json.loads(read(raw / 'loads' / f'{i}.json.gz'))
        log = read(raw / 'loads' / f'{i}.verifier.gz')
        libbpf = read(raw / 'loads' / f'{i}.libbpf.gz')
        assert not any(s in libbpf for s in ['Error loading .BTF', 'Retrying without BTF', 'BTF is optional, ignoring'])
        btf = list(csv.DictReader(read(raw / f'{i}-btf.csv.gz').splitlines()))
        for item in btf:
            btf_rows.append(dict(object=i, **item))
        root = next(r for r in btf if r['name'] == '__wk_btf_' + name.encode().hex())
        assert int(root['linkage']) == (v['linkage'] == 'global')
        stats = re.findall(r'processed (\d+) insns.*?max_states_per_insn (\d+) total_states (\d+) peak_states (\d+) mark_read (\d+)', log)
        assert stats
        processed, maximum, total, peak, mark_read = map(int, stats[-1])
        verdict = 'admitted' if record['rc'] == 0 else 'jump_complexity' if 'sequence of 8193 jumps' in log else 'infinite_loop' if 'infinite loop detected' in log else 'other'
        assert (verdict == 'admitted') == (v['shape'] == 'collapse')
        code = root_bytes(gzip.open(raw / f'{i}.o.gz', 'rb').read(), name)
        stack = read(raw / f'{i}-stack.log.gz')
        stack_bytes = int(re.search(r'Functions: \[' + name + r'\]\s+Size: (0x[0-9a-f]+)', stack).group(1), 16)
        admissions.append(dict(**v, body_slots=len(code)//8, stack_bytes=stack_bytes, **record,
                               processed=processed, max_states_per_insn=maximum, total_states=total,
                               peak_states=peak, mark_read=mark_read, verdict=verdict,
                               root_independent_check=int('Validating '+root['name']+'()' in log),
                               root_safe_for_prototype=int("('"+root['name']+"') is safe for any args" in log),
                               raw=(raw / 'loads' / f'{i}.verifier.gz').as_posix()))
    for name in ['irq_work_claim', 'ring_buffer_record_off']:
        for shape in ['original', 'collapse']:
            report = read(raw / (name+'-'+shape+'-change.log.gz')).split('\n', 1)[1]
            row = list(csv.DictReader(report.splitlines()))[0]
            shapes.append(row)
    table('admission.csv', admissions)
    table('btf.csv', btf_rows)
    table('shape.csv', shapes)
    cases, parallel, attempts, guests, summaries = [], [], [], [], []
    load_prefix = 'load-' if (raw / 'load-serial.log.gz').exists() else 'load--'
    attempts.append(dict(attempt='stock-admission', object='0..7', helper_rc=0, completed_cases=0,
                         test_run_errno='', recorded_program_loads=8, bpf_invocations=0,
                         raw=(raw/(load_prefix+'serial.log.gz')).as_posix()))
    sources = [('', 'initial-btf-lookup'), ('corrected-exec', 'canonical-repeat-option'),
               ('final-exec', 'canonical-zero-options'), ('l1-exec', 'L1-execution')]
    if not (raw/'l1-exec').exists():
        sources = [('', 'fresh-execution')]
    for folder, label in sources:
        run = raw / folder
        for i in [3, 7]:
            name = variants[i]['function']
            rc = int(read(run / 'executions' / f'{i}.rc.gz').strip())
            text = read(run / 'executions' / f'{i}.csv.gz')
            stderr = read(run / 'executions' / f'{i}.libbpf.gz')
            data = [line for line in text.splitlines() if not line.startswith('PX_CONCURRENT,')]
            rows = [{k: int(v) for k, v in row.items()} for row in csv.DictReader(data)]
            concurrent = []
            for line in text.splitlines():
                if not line.startswith('PX_CONCURRENT,'):
                    continue
                names = ['round', 'initial', 'native_true', 'bpf_true', 'native_word', 'bpf_word',
                         'changed_outside_word', 'call_errors', 'cpu_mask', 'bad']
                concurrent.append(dict(zip(names, map(int, line.split(',')[1:]))))
            errno = re.findall(r'test_run errno=(\d+)', stderr)
            attempts.append(dict(attempt=label, object=i, helper_rc=rc, completed_cases=len(rows),
                                 test_run_errno=errno[-1] if errno else '', recorded_program_loads=1,
                                 bpf_invocations=len(rows)+len(concurrent)*256,
                                 raw=(run/'executions'/f'{i}.rc.gz').as_posix()))
            if rc != 0:
                assert len(rows) == len(concurrent) == 0
                continue
            assert len(rows) == 4096 and {r['case'] for r in rows} == set(range(4096))
            assert len(concurrent) == 32 and {r['round'] for r in concurrent} == set(range(32))
            mask = 35 if i == 3 else 1048576
            for r in rows:
                assert r['bad'] == r['changed_outside_word'] == 0
                assert r['native_word'] == r['bpf_word'] == r['initial'] | mask
                assert r['native_return'] == r['bpf_return'] == (int(not (r['initial'] & 1)) if i == 3 else 0)
                cases.append(dict(function=name, object=i, **r))
            for r in concurrent:
                assert r['bad'] == r['call_errors'] == r['changed_outside_word'] == 0 and r['cpu_mask'] == 15
                assert r['native_true'] == r['bpf_true'] == (1 if i == 3 else 0)
                assert r['native_word'] == r['bpf_word'] == r['initial'] | mask
                parallel.append(dict(function=name, object=i, **r))
            summaries.append(dict(function=name, sequential_cases=len(rows), concurrency_rounds=len(concurrent),
                                  native_concurrent_calls=8192, bpf_concurrent_calls=8192,
                                  wrong_post_update_flag_returns=sum(r['native_return'] != 0 for r in rows) if i == 3 else 0,
                                  differences=sum(r['bad'] for r in rows)+sum(r['bad'] for r in concurrent),
                                  raw=(run/'executions'/f'{i}.csv.gz').as_posix()))
    for folder, prefix, label in [('', load_prefix, 'stock-admission')] + [(f, 'exec-', l) for f, l in sources]:
        run = raw / folder
        if not (run / (prefix+'qemu-command.json.gz')).exists():
            prefix = prefix + '-'
        command = json.loads(read(run / (prefix+'qemu-command.json.gz')))
        serial = read(run / (prefix+'serial.log.gz'))
        version = re.search(r'Linux \(none\)[^\r\n]+', serial).group(0)
        guests.append(dict(attempt=label, image=command[command.index('-kernel')+1], version=version,
                           vcpus=command[command.index('-smp')+1], kvm='-enable-kvm' in command,
                           raw=(run/(prefix+'serial.log.gz')).as_posix()))
    table('cases.csv', cases)
    table('concurrency.csv', parallel)
    table('summary.csv', summaries)
    table('attempts.csv', attempts)
    table('guests.csv', guests)
    wk = json.loads(read(raw / 'wk-rows.json.gz'))
    table('wk.csv', [{key:r[key] for key in ['id','function','instructions','compilation_cache_origin',
                                          'own_body_verdict','verifier_message','load_verifier_message']} for r in wk])
    print(json.dumps(summaries, indent=2))
    print('CSV bytes:', sum(p.stat().st_size for p in HERE.glob('*.csv')))


if __name__ == '__main__':
    main()
