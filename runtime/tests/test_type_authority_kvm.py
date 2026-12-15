"""Check field requests and run the bounded TCP writer with both grants."""
import csv
import errno
import gzip
from pathlib import Path
import struct
import sys

import pytest

from tools.aot.elf import ELF, btf_extensions
from runtime.tests.fixtures.safety_policy import build_contract_objects
from tests.toolchain import libbpf
from tools import toolchain
from tools.kvm_guest import guest
from tools.common import run_logged

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture(scope='module')
def writers(tmp_path_factory, pytestconfig):
    cases = {f'case-{i}': ([f'CASE={i}'],) for i in range(9)}
    return build_contract_objects(tmp_path_factory, pytestconfig, 'type-authority',
                                  ROOT / 'runtime/measure/type_authority.bpf.c', cases)


def test_tcp_field_relocations(writers):
    for case, fields in ((6, [0]), (7, [1]), (8, [0, 1])):
        obj = ELF(writers[f'case-{case}.o'], machine=247)
        data = {s.name: s.data for s in obj.sections}
        code = data['struct_ops']
        assert '.struct_ops' in data and '.bpf.native' not in data
        insns = list(struct.iter_unpack('<BBhi', code))
        assert all(op != 0x85 for op, *_ in insns)
        stores = [i * 8 for i, (op, *_) in enumerate(insns) if op == 0x63]
        assert len(stores) == len(fields)
        ext = btf_extensions(data['.BTF.ext'], data['.BTF'])
        members = [(pos, bytes.fromhex(access).decode()) for label, section, records in ext
                   if label == 'core' and section == b'struct_ops'.hex()
                   for pos, _, access, kind in records if kind == 0 and pos in stores]
        assert members == list(zip(stores, [f'0:{field}' for field in fields], strict=True))


@pytest.mark.guest
def test_type_authority_default(request, tmp_path, writers):
    image = request.config.getoption('--kernel-image')
    output = request.config.getoption('--guest-results')
    if image is None or output is None:
        pytest.fail('provide --kernel-image and --guest-results')
    output = output / 'type-authority'
    output.mkdir(parents=True, exist_ok=True)
    library = libbpf()
    commands = []

    def build(arguments):
        run_logged(arguments, commands=commands, record=output/'build.json',
                   record_output=True, text=True)

    binder = tmp_path / 'field-authority.o'
    build([sys.executable, Path(toolchain.__file__).with_name('__main__.py'), 'field-authority-host-plain.o', '--output', binder])
    loader = tmp_path / 'loader'
    build(['clang++-18', '-std=c++17', '-O2', '-static',
           toolchain.path('guest-runtime-measure-type_authority_load.o'), binder, library,
           '-lelf', '-lz', '-lzstd', '-o', loader])
    files = {'loader': loader, **writers}
    fields = {'default': '', 'flags': 'task_struct.flags', 'pid': 'task_struct.pid',
              'window': 'tcp_sock.snd_cwnd', 'counter': 'tcp_sock.snd_cwnd_cnt',
              'both': 'tcp_sock.snd_cwnd,tcp_sock.snd_cwnd_cnt'}
    for label, selection in fields.items():
        grant = f'ebpfos_safe_writes={selection}' if selection else ''
        launch = 'set -e\n'
        if label == 'both':
            launch += '/bin/busybox ip link set lo up\n'
        for policy in ('safe', 'livepatch'):
            action = ' run' if label == 'both' and policy == 'safe' else ''
            launch += f'/loader {policy}{action} > /output/{policy}.csv 2> /output/{policy}.log\n'
        guest(tmp_path / 'guest', output, image.resolve(), files, launch, label,
              kernel_args=grant, memory_mib=2048, timeout_seconds=240, retire_staging=True)
        directory = output / label
        with gzip.open(directory / 'cmdline.gz', 'rt') as stream:
            grants = [arg for arg in stream.read().split() if arg.startswith('ebpfos_safe_writes=')]
            assert grants == ([grant] if grant else [])
        with gzip.open(directory / 'launch.rc.gz', 'rt') as stream:
            assert stream.read().strip() == '0'
        for policy in ('safe', 'livepatch'):
            check_requests(directory, policy)
        traffic = directory / 'connections.csv.gz'
        if label != 'both':
            assert not traffic.exists()
            continue
        with gzip.open(traffic, 'rt') as stream:
            rows = list(csv.DictReader(stream))
        assert len(rows) == 6 and len({row['id'] for row in rows}) == 1, rows
        for trial in range(3):
            first, second = rows[2 * trial:2 * trial + 2]
            for batch, row in enumerate((first, second)):
                assert (int(row['trial']), int(row['batch'])) == (trial, batch), row
                assert int(row['id']) > 0 and int(row['runs']) > 0, row
                assert row['retrans'] == '0', row
            assert int(first['runs']) >= 2 and int(first['after']) == int(first['before']) + 2, first
            assert second['after'] == second['before'] == first['after'], (first, second)


def check_requests(directory, policy):
    permitted = {
        'default': set(),
        'flags': {'original_field'},
        'pid': {'existing_second_field', 'callee_authority'},
        'window': {'window'},
        'counter': {'counter'},
        'both': {'window', 'counter', 'both'},
    }
    tcp_names = ('window', 'counter', 'both', 'window_unrequested', 'counter_unrequested', 'both_partial')
    names = ('original_field', 'existing_second_field', 'new_scalar_field', 'typed_pointer',
             'forged_pointer', 'partial_pointer', 'missing_authority', 'wrong_function',
             'callee_other_field', 'callee_authority') + tcp_names
    with gzip.open(directory / f'{policy}.csv.gz', 'rt') as stream:
        for name, row in zip(names, csv.DictReader(stream), strict=True):
            assert row['case'] == name, row
            with gzip.open(directory / f'{policy}-{name}.verifier.gz', 'rt') as log:
                text = log.read()
            detail = (directory.name, policy, row, text[-1000:])
            allowed = policy == 'livepatch' or name in permitted[directory.name]
            if name in tcp_names:
                assert "func 'cong_avoid' arg0 has btf_id " in text, detail
                assert '=trusted_ptr_tcp_sock(' in text, detail
            if allowed:
                assert row['loaded'] == '1' and row['error'] == '0', detail
            else:
                assert row['loaded'] == '0' and int(row['error']) == -errno.EACCES, detail
                assert 'safe policy: write to non-allowlisted shared field' in text, detail
            # The retired type-wide grant must never account for a load.
            assert 'relies on verifier option F' not in text, detail
