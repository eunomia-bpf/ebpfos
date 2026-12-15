# SPDX-License-Identifier: GPL-2.0-only
"""Check returning warning grants with the full verified Reno table."""
from collections import Counter
import csv
import gzip
import json
import re
from pathlib import Path
import struct
import sys

from run import CASES, run
from tools import toolchain
from tools.aot.elf import ELF, btf_dump
from tools.kvm_guest import guest

HERE = Path(__file__).resolve().parent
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


def growth_contract(out, elf, native):
    """Match the original writers and warning sites to the inlined growth callback."""
    with (out / 'writes.tsv').open() as stream:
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
    # Requests name the source functions. All four calls must end up in grow_window.
    with (out / 'sites.tsv').open() as stream:
        catalog = list(csv.reader(stream, delimiter='\t'))
    sites = {row[0]: (row[-5], row[3]) for row in catalog}
    with (out / 'requests.tsv').open() as stream:
        requests = list(csv.reader(stream, delimiter='\t'))
    assert len(requests) == len(catalog) == len(sites) == 4
    assert {site: (owner, line) for site, owner, line, _ in requests} == sites
    stores = Counter()
    calls = {}
    for _, name, section, start, size in elf.functions():
        code = elf.sections[section].data[start:start + size]
        for i, (op, _, offset, _) in enumerate(struct.iter_unpack('<BBhi', code)):
            if op == 0x85:
                assert name == 'grow_window' and i > 0
                move, reg, off, site = struct.unpack_from('<BBhi', code, i * 8 - 8)
                assert (move, reg, off) == (0xb4, 1, 0)
                calls[section, start + i * 8] = str(site)
            if op & 7 in (2, 3):
                if name != 'grow_window' or op not in (0x62, 0x63):
                    raise ValueError((name, op, offset))
                stores[offset] += 1
    if stores != expected:
        raise ValueError((stores, expected))
    assert sorted(calls.values()) == sorted(sites)
    rel, = (i for i, s in enumerate(elf.sections) if s.name == '.relstruct_ops')
    for offset, info in elf.relocation_entries(rel):
        assert info & 0xffffffff == 10  # R_BPF_64_32
        assert elf.symbol_name(elf.symbols[info >> 32]) == 'bpf_ebpfos_warn_once'
        calls.pop((elf.sections[rel].header[7], offset))
    assert not calls
    return sorted(fields.values()), [row[0] for row in requests]


def build(tree, out):
    """Exercise the real TCP table with returning calls in its growth slot."""
    prepared = tree / 'inputs/prepared'
    units = json.loads((prepared / 'source-providers.json').read_text())['units']
    threshold = 'tcp_reno_ssthresh'
    bodies = ['tcp_reno_undo_cwnd', *CASES['reno']['inputs']]
    out.mkdir()
    with (out / 'sites.tsv').open('w') as stream:
        run(sys.executable, '-m', 'tools.componentizer.component_link.warning_sites',
            tree / 'inputs/native.vmlinux',
            *CASES['reno']['inputs'], stdout=stream)
    run('make', '-f', HERE.parent / 'tcp-readers/Makefile', f'tree={tree}', f'out={out}',
        'slot=ssthresh', 'result=__u32', 'body=' + threshold, 'provider=' + units[threshold][0],
        'reno=' + ' '.join(units[name][0] for name in bodies),
        'field_objects=' + ' '.join(str(toolchain.path(name)) for name in
                                    ('field-authority.o', 'field-authority-load.o')),
        'packager=' + str(toolchain.path('native-component')), f'warning_sites={out}/sites.tsv')
    native = tree / 'inputs/native.vmlinux'
    report_path = out / 'writes.tsv'
    run(toolchain.path('effect-field-writes'), '--input', out / 'tcp-reno-lowered.bc',
        '--btf', native, '--table', out / 'source-fields.tsv', '--report', report_path)


def check_transfers(log):
    """Compare each TCP transfer with the native control in the same boot."""
    transfers = re.findall(r'^(reno|reader_test) loss=([01]) retrans=(\d+) cwnd=(\d+)/(\d+)/(\d+) '
                           r'ssthresh=(\d+)/(\d+)/(\d+)$', log, re.M)
    assert [(r[0], r[1]) for r in transfers] == [
        ('reno', '1'), ('reno', '0'), ('reader_test', '0'), *[('reader_test', '1')] * 3]
    for i, row in enumerate(transfers):
        _, loss, retries, start, during, end, before, threshold, after = row
        reference = transfers[0 if loss == '1' else 1]
        # Clean ACKs can still be in flight at the intermediate sample.
        # The loss probe waits for TCP_CA_Loss before taking that sample.
        if loss == '1':
            assert int(retries) > 0 and start == end and before == after
            assert int(during) < int(start) and int(threshold) < int(before)
            assert during == reference[4], (i, 'loss window', row, reference)
        else:
            assert int(retries) == 0 and int(end) > int(start)
        assert (start, end) == (reference[3], reference[5]), (i, 'window', row, reference)
        assert row[6:] == reference[6:], (i, 'thresholds', row, reference)
    return transfers


def recovery(tree, out, *, replay=False):
    if not replay:
        build(tree, out)
    native = tree / 'inputs/native.vmlinux'
    obj = out / 'tcp-reno.o'
    elf = ELF(obj, machine=247)
    assert not any(s.data for s in elf.sections if s.name == '.bpf.native')
    fields, sites = growth_contract(out, elf, native)
    table = out / 'fields.tsv'
    bindings = [['function', 'btf_id', 'offset', 'size']]
    bindings.extend(['grow_window', *map(str, field)] for field in fields)
    if not replay:
        with table.open('w') as stream:
            csv.writer(stream, delimiter='\t', lineterminator='\n').writerows(bindings)
    with table.open() as stream:
        assert list(csv.reader(stream, delimiter='\t')) == bindings
    grants = ','.join('tcp_congestion_ops.cong_avoid:' + site for site in sites)
    for label in ('denied', 'fields'):
        args = 'ebpfos_safe_writes=tcp_sock.snd_cwnd,tcp_sock.snd_cwnd_cnt'
        if label == 'fields':
            args += ' ebpfos_safe_warn_once=' + grants
        launch = CAPTURE + f"""set -e
test "$(/bin/busybox cat /proc/sys/kernel/panic_on_warn)" = 0
/bin/busybox ip link set lo up
/run {label} > /output/fields.csv 2> /output/fields.log
"""
        if not replay:
            guest(out / 'work', out, tree / 'inputs/native.bzImage',
                  {'reno.o': obj, 'run': out / 'tcp-recovery', 'fields.tsv': table},
                  launch, label, kernel_args=args, retire_staging=True)
        raw = out / label
        check_image(raw, native)
        def read(name):
            return gzip.open(raw / (name + '.gz'), 'rt').read()
        log = read('fields.log')
        assert read('launch.rc').strip() == '0', log[-1500:]
        assert [arg for arg in read('cmdline').split() if arg.startswith('ebpfos_safe_')] == args.split()
        assert 'WARNING:' not in read('kernel.log') and 'Oops:' not in read('kernel.log')
        lines = read('fields.csv').splitlines()
        assert list(csv.reader(lines[:3])) == [['read_socket', '0'], ['undo_window', '0'],
                    ['grow_window', '2', *(f'0:{t}:{o}:{n}' for t, o, n in fields)]]
        if label == 'denied':
            reason, = (line for line in log.splitlines() if line.startswith('warning site not granted for '))
            assert reason.removeprefix('warning site not granted for ') in grants.split(','), reason
            assert len(lines) == 3
            continue
        transfers = check_transfers(log)
        rows = list(csv.DictReader(lines[3:]))
        assert len(rows) == 21 and len({row['id'] for row in rows}) == 3
        for name in ('grow_window', 'read_socket', 'undo_window'):
            calls = [row for row in rows if row['name'] == name]
            assert len({row['id'] for row in calls}) == 1
            assert [row['phase'] for row in calls] == ['attached', 'native', 'clean', 'recovery', 'recovery', 'recovery', 'detached']
            counts = [int(row['runs']) for row in calls]
            assert counts[:2] == [0, 0] and counts[-1] == counts[-2]
            assert (counts[2] > 0) == (name == 'grow_window')
            assert all(a < b for a, b in zip(counts[2:5], counts[3:6]))
            print(name, counts)
        print('Clean window', transfers[2][3:6], 'recovery', transfers[3][3:6])


if __name__ == '__main__':
    if len(sys.argv) < 3 or sys.argv[3:] not in ([], ['--replay']):
        sys.exit('usage: granted.py TREE OUT [--replay]')
    recovery(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), replay=bool(sys.argv[3:]))
