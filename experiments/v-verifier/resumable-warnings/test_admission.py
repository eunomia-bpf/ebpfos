# SPDX-License-Identifier: GPL-2.0-only
"""Verify built-in warning selection and shared once state in a fresh guest."""
import csv
import gzip
import importlib.util
import json
from pathlib import Path
import struct

import pytest
from elftools.elf.elffile import ELFFile

from runtime.tests.fixtures.safety_policy import build_driver, profile_inputs
from tests.toolchain import libbpf
from tools.aot.elf import ELF
from tools.kvm_guest import guest

HERE = Path(__file__).parent
SLOT = 'bpf_dummy_ops.test_1'


def records(native):
    # pytest imports this file without adding its directory to sys.path.
    spec = importlib.util.spec_from_file_location('warning_sites', HERE / 'sites.py')
    sites_module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(sites_module)
    candidates = sites_module.candidates

    image = ELF(native)
    valid, = (idx for idx, _, _ in candidates(native, {'tcp_slow_start'}))
    table, = (s for s in image.sections if s.name == '__bug_table')
    ro, = (s for s in image.sections if s.name == '.rodata')
    rows = list(struct.iter_unpack('<iiH2x', table.data))
    sites = {'valid': valid, 'past_end': len(rows)}
    for i, (_, fmt, flags) in enumerate(rows):
        pos = table.header[3] + 12 * i + 4 + fmt - ro.header[3]
        if not 0 <= pos < len(ro.data):
            continue
        if not flags:
            sites.setdefault('fatal', i)
        if flags == 0x901 and not ro.data[pos]:
            sites.setdefault('repeatable', i)
        if flags == 0x913 and ro.data[pos]:
            sites.setdefault('message', i)
    assert len(sites) == 5
    return sites


def compile_probe(tmp_path, includes, name, value, run):
    obj = tmp_path / (name + '.o')
    flag = '-DDYNAMIC' if value is None else f'-DSITE={value}'
    run(['clang-18', '-target', 'bpf', '-O2', '-g', *includes, flag, '-c',
         HERE / 'warning.bpf.c', '-o', obj])
    with obj.open('rb') as stream:
        elf = ELFFile(stream)
        assert not elf.get_section_by_name('.bpf.native')
        rel = elf.get_section_by_name('.relstruct_ops')
        relocation, = rel.iter_relocations()
        target = elf.get_section(rel['sh_link']).get_symbol(relocation['r_info_sym'])
        assert target.name == 'bpf_ebpfos_warn_once'
        code = elf.get_section_by_name('struct_ops').data()
        pc = relocation['r_offset']
        assert code[pc] == 0x85
        if value is not None:
            assert struct.unpack_from('<i', code, pc - 4)[0] == value
    return obj


def test_warning_call(tmp_path):
    import subprocess
    from runtime.tests.fixtures.safety_policy import _fixture_includes

    for value in (0, 123, None):
        compile_probe(tmp_path, _fixture_includes(libbpf()), str(value), value, subprocess.check_call)


@pytest.mark.guest
def test_warning_admission(request, tmp_path):
    image, out, run = profile_inputs(request, 'warnings')
    native = image.with_name('native.vmlinux')
    sites = records(native)
    (out / 'sites.json').write_text(json.dumps(sites, indent=2))
    driver, includes = build_driver(tmp_path, run)
    repeat = tmp_path / 'repeat'
    run(['cc', '-O2', '-Wall', '-Wextra', '-static', *includes, HERE / 'repeat.c',
         libbpf(), '-lelf', '-lz', '-lzstd', '-o', repeat])
    files = {'driver': driver, 'repeat': repeat}
    for name, value in dict(sites, dynamic=None).items():
        files[name + '.o'] = compile_probe(tmp_path, includes, name, value, run)
    args = ' '.join('/' + k + '.o' for k in [*sites, 'dynamic'])
    selected = sites['valid']
    sections = {s.name: s.data for s in ELF(native).sections if s.name in ('.BTF', '.notes')}
    for label, grant in [('default', ''), ('wrong_slot', f'bpf_dummy_ops.test_2:{selected}'),
                         ('granted', f'{SLOT}:{selected}')]:
        launch = f"""set -e
/bin/busybox cat /sys/kernel/notes > /output/notes
/bin/busybox cat /sys/kernel/btf/vmlinux > /output/btf
/driver --safe {args} > /output/results.csv 2> /output/load.log
/bin/busybox cp /output/control-0.verifier /output/valid.verifier
"""
        if label == 'granted':
            launch += """test "$(/bin/busybox cat /proc/sys/kernel/panic_on_warn)" = 0
/driver --safe --plain /valid.o > /output/plain.csv 2> /output/plain.log
/driver /valid.o > /output/livepatch.csv 2> /output/livepatch.log
/repeat > /output/repeat.csv 2> /output/repeat.log
i=0
until /bin/busybox dmesg | /bin/busybox grep -q 'WARNING:.*tcp_slow_start'; do
    i=$((i+1))
    test "$i" -lt 200
    /bin/busybox usleep 10000
done
/bin/busybox dmesg > /output/first.log
/repeat >> /output/repeat.csv 2>> /output/repeat.log
/bin/busybox sleep 1
"""
        kernel_args = 'ebpfos_safe_warn_once=' + grant if grant else ''
        guest(tmp_path / 'guest', out, image.resolve(), files, launch, label,
              kernel_args=kernel_args, retire_staging=True)
        raw = out / label

        def read(name):
            return gzip.open(raw / (name + '.gz'), 'rt').read()

        assert read('launch.rc').strip() == '0'
        for name, sec in [('btf', '.BTF'), ('notes', '.notes')]:
            assert gzip.open(raw / (name + '.gz'), 'rb').read() == sections[sec]
        verdicts = csv.DictReader(read('results.csv').splitlines())
        for idx, (name, row) in enumerate(zip([*sites, 'dynamic'], verdicts, strict=True)):
            assert row['object'] == '/' + name + '.o'
            log = read('valid.verifier' if idx == 0 else f'control-{idx}.verifier')
            if label == 'granted' and name == 'valid':
                assert row['loaded'] == '1' and row['error'] == '0', log[-1200:]
                continue
            reason = {'valid': 'warning site not granted', 'dynamic': 'warning site must be a constant u32'}
            assert row['error'] == '-13' and row['loaded'] == '0', (row, log[-1200:])
            assert reason.get(name, 'invalid returning warning site') in log, log[-1200:]
        warnings = [line for line in read('kernel.log').splitlines() if 'WARNING:' in line]
        if label != 'granted':
            assert not warnings, warnings
            continue
        for profile in ('plain', 'livepatch'):
            row, = csv.DictReader(read(profile + '.csv').splitlines())
            assert row['loaded'] == '0' and row['error'] == '-13', row
        assert read('first.log').count('WARNING:') == 1
        rows = list(csv.reader(read('repeat.csv').splitlines()))
        assert len(rows) == 6 and len({r[0] for r in rows}) == 2, rows
        assert all(r[3] == '73' for r in rows)
        assert not any(x in read('kernel.log') for x in ('Oops:', 'Kernel panic', 'BUG:'))
        assert len(warnings) == 1 and 'tcp_slow_start' in warnings[0], warnings
