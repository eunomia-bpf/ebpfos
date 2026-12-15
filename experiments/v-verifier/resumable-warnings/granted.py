# SPDX-License-Identifier: GPL-2.0-only
"""Check returning warning grants with the full verified Reno table."""
from collections import Counter
import csv
import gzip
import json
from pathlib import Path
import struct
import subprocess
import sys

from run import object_counts
from tools import toolchain
from tools.aot.elf import ELF, btf_dump
from tools.kvm_guest import guest

HERE = Path(__file__).resolve().parent
CASES = json.loads((HERE / 'config.json').read_text())


def run(*args, **kwargs):
    subprocess.run(args, check=True, **kwargs)


CAPTURE = """set -e
/bin/busybox cat /sys/kernel/btf/vmlinux > /output/kernel.btf
/bin/busybox cat /sys/kernel/notes > /output/kernel.notes
"""


def check_image(raw, native):
    sections = ELF(native).sections
    for name, section in [('kernel.btf', '.BTF'), ('kernel.notes', '.notes')]:
        expected, = (s.data for s in sections if s.name == section)
        with gzip.open(raw / (name + '.gz'), 'rb') as stream:
            if not expected or stream.read() != expected:
                raise ValueError(f'guest {name} differs from the selected native image')


def growth_fields(report_path, elf, native):
    """Match the retained writers to the stores in their sole inlined callback."""
    with report_path.open() as stream:
        rows = list(csv.DictReader(stream, delimiter='\t'))
    tcp, = (t for t in btf_dump(native) if t['kind'] == 'STRUCT' and t['name'] == 'tcp_sock')
    members = {m['name']: m['bits_offset'] for m in tcp['members'] if not m.get('bitfield_size')}
    fields = {}
    expected = Counter()
    for row in rows:
        if (row['function'] not in CASES['reno']['inputs'] or row['origin'] != 'argument'
                or row['argument'] != '0' or row['status'] != 'field' or row['type'] != 'tcp_sock'
                or row['size'] != '4' or row['atomic'] != '0'):
            raise ValueError(row)
        key = row['field_or_reason']
        field = int(row['btf_id']), int(row['offset']), int(row['size'])
        if field[0] != tcp['id'] or members.get(key) != field[1] * 8:
            raise ValueError(row)
        if fields.setdefault(key, field) != field:
            raise ValueError(row)
        expected[field[1]] += 1
    if set(fields) != {'snd_cwnd', 'snd_cwnd_cnt'} or len(expected) != 2:
        raise ValueError(fields)
    stores = Counter()
    for _, name, section, start, size in elf.functions():
        code = elf.sections[section].data[start:start + size]
        for op, _, offset, _ in struct.iter_unpack('<BBhi', code):
            if op & 7 in (2, 3):
                if name != 'grow_window' or op not in (0x62, 0x63):
                    raise ValueError((name, op, offset))
                stores[offset] += 1
    if stores != expected:
        raise ValueError((stores, expected))
    return sorted(fields.values())


def recovery(tree, out):
    """Exercise the real TCP table with returning calls in its growth slot."""
    prepared = tree / 'inputs/prepared'
    units = json.loads((prepared / 'source-providers.json').read_text())['units']
    threshold = 'tcp_reno_ssthresh'
    bodies = ['tcp_reno_undo_cwnd', *CASES['reno']['inputs']]
    out.mkdir()
    with (out / 'sites.tsv').open('w') as stream:
        run(sys.executable, HERE / 'sites.py', tree / 'inputs/native.vmlinux',
            *CASES['reno']['inputs'], stdout=stream)
    run('make', '-f', HERE.parent / 'tcp-readers/Makefile', f'tree={tree}', f'out={out}',
        'slot=ssthresh', 'result=__u32', 'body=' + threshold, 'provider=' + units[threshold][0],
        'reno=' + ' '.join(units[name][0] for name in bodies),
        'field_objects=' + ' '.join(str(toolchain.path(name)) for name in
                                    ('field-authority.o', 'field-authority-load.o')),
        'packager=' + str(toolchain.path('native-component')), f'warning_sites={out}/sites.tsv')
    obj = out / 'tcp-reno.o'
    elf = ELF(obj, machine=247)
    assert not any(s.data for s in elf.sections if s.name == '.bpf.native')
    with (out / 'requests.tsv').open() as stream:
        requests = list(csv.reader(stream, delimiter='\t'))
    _, _, calls = object_counts(out, 'lowered', obj=obj)
    assert len({row[0] for row in requests}) == calls == 4
    # After inlining the pointer comes from the callback context. Keep the
    # typed stores from before inlining, but bind only the surviving owner.
    native = tree / 'inputs/native.vmlinux'
    report_path = out / 'writes.tsv'
    run(toolchain.path('effect-field-writes'), '--input', out / 'tcp-reno-lowered.bc',
        '--btf', native, '--table', out / 'source-fields.tsv', '--report', report_path)
    fields = growth_fields(report_path, elf, native)
    table = out / 'fields.tsv'
    with table.open('w') as stream:
        writer = csv.writer(stream, delimiter='\t', lineterminator='\n')
        writer.writerow(['function', 'btf_id', 'offset', 'size'])
        for field in fields:
            writer.writerow(['grow_window', *field])
    grants = ','.join('tcp_congestion_ops.cong_avoid:' + row[0] for row in requests)
    for label in ('denied', 'fields'):
        args = 'ebpfos_safe_writes=tcp_sock.snd_cwnd,tcp_sock.snd_cwnd_cnt'
        if label == 'fields':
            args += ' ebpfos_safe_warn_once=' + grants
        launch = CAPTURE + f"""set -e
test "$(/bin/busybox cat /proc/sys/kernel/panic_on_warn)" = 0
/bin/busybox ip link set lo up
/run {label} > /output/fields.csv 2> /output/fields.log
"""
        guest(out / 'work', out, tree / 'inputs/native.bzImage',
              {'reno.o': obj, 'run': out / 'tcp-recovery', 'fields.tsv': table},
              launch, label, kernel_args=args, retire_staging=True)
        raw = out / label
        check_image(raw, native)
        def read(name):
            return gzip.open(raw / (name + '.gz'), 'rt').read()
        log = read('fields.log')
        assert read('launch.rc').strip() == '0', log[-1500:]
        assert args in read('cmdline')
        assert 'WARNING:' not in read('kernel.log') and 'Oops:' not in read('kernel.log')
        lines = read('fields.csv').splitlines()
        assert list(csv.reader(lines[:3])) == [['read_socket', '0'], ['undo_window', '0'],
                    ['grow_window', '2', *(f'0:{t}:{o}:{n}' for t, o, n in fields)]]
        if label == 'denied':
            assert 'warning site not granted for tcp_congestion_ops.cong_avoid:' in log, log[-1500:]
            assert len(lines) == 3
            continue
        rows = list(csv.DictReader(lines[3:]))
        for name in ('grow_window', 'read_socket', 'undo_window'):
            calls = [row for row in rows if row['name'] == name]
            assert len({row['id'] for row in calls}) == 1
            assert [row['phase'] for row in calls] == ['attached', 'native', 'clean', 'recovery', 'recovery', 'recovery', 'detached']
            assert int(calls[-1]['runs']) > 0 and calls[-1]['runs'] == calls[-2]['runs']
            if name == 'grow_window':
                assert int(calls[2]['runs']) > 0
        print(label, grants, log[-500:], lines[-3:])

if __name__ == '__main__':
    recovery(*(Path(arg).resolve() for arg in sys.argv[1:]))
