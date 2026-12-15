# SPDX-License-Identifier: GPL-2.0-only
"""Check publication of prepared clocks and filesystem readers."""
import gzip
import json
import os
import struct
import subprocess
import sys

import pytest

from runtime.tests.fixtures.safety_policy import check_publications, ordinary_entries
from tools import toolchain
from tools.aot.elf import ELF, btf_dump
from tools.kvm_guest import guest


@pytest.mark.guest
def test_clock_publication(request, tmp_path):
    check_readers(request, tmp_path, 'clock', dict(rdtsc={}, native_sched_clock={}),
                  ('safe', 'livepatch'))


@pytest.mark.guest
def test_idle_clock_publication(request, tmp_path):
    check_readers(request, tmp_path, 'idle', {'_update_idle_rq_clock_pelt': {}}, ('safe',))


@pytest.mark.guest
def test_ext4_publication(request, tmp_path):
    extent = 'safe policy: untrusted read requires a known memory extent'
    nullable = "invalid mem access 'untrusted_ptr_or_null_'"
    cases = dict(ext4_buffer_uptodate={}, ext4_has_journal_option={})
    for name in ('block_bitmap', 'inode_bitmap', 'inode_table', 'free_group_clusters',
                 'free_inodes_count', 'itable_unused_count', 'get_group_number',
                 'get_group_no_and_offset', 'orphan_file_empty'):
        cases['ext4_' + name] = {'safe': extent}
    for name in ('ext4_get_stripe_size', 'ext4_inode_blocks'):
        cases[name] = {'safe': nullable}
    check_readers(request, tmp_path, 'ext4', cases, ('safe',))


def instructions(native, function):
    code = subprocess.check_output(['objdump', '-d', '--no-show-raw-insn',
                                    f'--disassemble={function}', native], text=True)
    rows = [line.split() for line in code.splitlines() if ':\t' in line]
    entry = int(rows[0][0][:-1], 16)
    return [(int(pc[:-1], 16) - entry, *rest) for pc, *rest in rows]


def body_offset(native, function):
    code = instructions(native, function)
    end = 5 + (4 if code[0][1] == 'endbr64' else 0)
    return next(offset for offset, *_ in code if offset >= end)


def check_readers(request, tmp_path, group, cases, policies):
    tree = request.config.getoption('--runtime-tree')
    if not tree:
        pytest.skip(f'provide --runtime-tree with prepared {group} bodies')
    native = tree / 'inputs/native.vmlinux'
    prepared = tree / 'inputs/prepared'
    providers = json.loads((prepared / 'source-providers.json').read_text())['units']
    image = request.config.getoption('--kernel-image')
    output = request.config.getoption('--guest-results') / f'{group}-publication'
    output.mkdir(parents=True, exist_ok=True)
    if group == 'clock':
        descriptor, = (t['id'] for t in btf_dump(native)
                       if t['kind'] == 'FUNC' and t['name'] == 'bpf_ebpfos_kop_rdtsc')
    census = toolchain.path('census-unit')
    plugin = toolchain.path('btf-types.so')
    codegen = toolchain.path('bpf-codegen')
    entries = {}
    kernel_args = ""
    for name in cases:
        unit = providers[name][0]
        work = tmp_path / name
        work.mkdir()
        typed, body = work / 'typed.bc', work / 'body.bc'
        subprocess.run([census, '--type-btf', native, prepared / unit / 'load.bc', name, typed],
                       check=True)
        passes = ['ebpfos-btf-native-object-descriptions']
        if group == 'idle':
            sites = work/'sites.tsv'
            with sites.open('w') as stream:
                subprocess.run([sys.executable, '-m', 'tools.componentizer.component_link.warning_sites',
                                native, name], stdout=stream, check=True)
            rows = sites.read_text().splitlines()
            assert len(rows) == 3, rows
            resumed = work/'resumed.bc'
            subprocess.run([toolchain.path('native-component'), '--warning-sites', typed,
                            sites, resumed], check=True)
            typed = resumed
            passes.append('ebpfos-btf-write-requests<runqueues>')
            warnings = ','.join(f'{name}:{row.split()[0]}' for row in rows)
            fields = ('clock_pelt', 'clock_idle', 'clock_pelt_idle')
            kernel_args = ('ebpfos_safe_warn_once=' + warnings + ' ebpfos_safe_writes=' +
                           ','.join('rq.' + field for field in fields))

        def describe(pipeline, dest):
            subprocess.run(['opt-18', '-load-pass-plugin=' + str(plugin),
                            '-passes=' + ','.join(pipeline + ['verify']), typed, '-o', dest],
                           env=dict(os.environ, EBPFOS_TYPE_BTF=str(native)), check=True)

        describe(passes, body)
        subprocess.run([census, '--bindings', body, name, work / 'bindings.tsv'], check=True)
        with (work / 'bindings.tsv').open() as src, (work / 'ids.csv').open('w') as dst:
            subprocess.run([tree / 'compiler/koperation-ids', native], stdin=src, stdout=dst,
                           check=True)
        obj = work / 'version.o'
        subprocess.run([codegen, '-mtriple=bpf', '-mcpu=v4', '-filetype=obj', '-stack-size-section',
                        '--koperation-bindings=' + str(work / 'ids.csv'), '--aot-pool-namespace=' + unit,
                        '--source-invariants', body, '-o', obj], check=True)
        sections = ELF(obj, machine=247).sections
        assert not any(s.data for s in sections if s.name == '.bpf.native')
        code, = (s.data for s in sections if s.name == 'component/' + name)
        # Require the checked operation itself, even if the source body changes.
        if group == 'clock':
            assert (0x85, 0x40, 0, descriptor) in struct.iter_unpack('<BBhi', code), name
        if group == 'idle':
            btf, = (s.data for s in sections if s.name == '.BTF')
            assert btf.count(b'component.write/') == len(fields)
            assert all(f'component.write/runqueues/{field}\0'.encode() in btf for field in fields)
            # Keep the instructions, omit the shared field requests and nominal writer ABI.
            bounded = work / 'bounded.o'
            describe(passes[:-1], work / 'bounded.bc')
            subprocess.run([codegen, '-mtriple=bpf', '-mcpu=v4', '-filetype=obj', '-stack-size-section',
                            '--koperation-bindings=' + str(work / 'ids.csv'), '--aot-pool-namespace=' + unit,
                            '--source-invariants', work / 'bounded.bc', '-o', bounded], check=True)
            alt = {s.name: s.data for s in ELF(bounded, machine=247).sections}
            assert alt['component/' + name] == code
            assert b'component.write/' not in alt['.BTF']
            calls = {i * 8 for i, (op, *_) in enumerate(struct.iter_unpack('<BBhi', code)) if op == 0x85}
            elf = ELF(obj, machine=247)
            rel, = (i for i, s in enumerate(sections) if s.name == '.relcomponent/' + name)
            assert len(calls) == 3
            assert calls == {off for off, info in elf.relocation_entries(rel)
                             if elf.symbol_name(elf.symbols[info >> 32]) == 'bpf_ebpfos_warn_once'}
        entries[name] = obj

    files = {}
    launch = """set -e
export PYTHONHOME=/usr PYTHONDONTWRITEBYTECODE=1
/bin/busybox cat /sys/kernel/notes > /output/kernel.notes
/bin/busybox cat /sys/kernel/btf/vmlinux > /output/kernel.btf
"""
    exercise = {}
    if group == 'ext4':
        disk = tmp_path/'nojournal.img'
        subprocess.run(['mkfs.ext4', '-q', '-O', '^has_journal', '-F', disk, '16M'], check=True)
        files[disk.name] = disk
        readers = {name.removeprefix('ext4_'): name for name, denials in cases.items()
                   if 'safe' not in denials}
        calls = {args[-1]: pc for pc, op, *args in instructions(native, 'ext4_fill_super')
                 if op == 'call' and args}
        exercise = {name: f'mount_test {label}' for label, name in readers.items()}
        # Sample the native bodies past the entry patch. Each unchanged reader
        # is a positive control for the other on the same cold mount.
        launch += '/bin/busybox mount -t tracefs tracefs /trace\n'
        for label, name in readers.items():
            if f'<{name}>' in calls:
                site = calls[f'<{name}>']
                launch += f"echo 'p:{label}_call ext4_fill_super+{site}' >> /trace/kprobe_events\n"
            offset = body_offset(native, name)
            launch += f"echo 'p:{label}_native {name}+{offset}' >> /trace/kprobe_events\n"
        launch += """
echo 1 > /trace/events/kprobes/enable
/bin/busybox mkdir /lower
mount_test() {
    /bin/busybox losetup /dev/loop0 /nojournal.img
    echo > /trace/trace
    /bin/busybox mount -t ext4 -o ro /dev/loop0 /lower
    /bin/busybox cat /trace/trace > /output/$1.trace
    /bin/busybox umount /lower
    /bin/busybox losetup -d /dev/loop0
}
mount_test before
"""
    if group == 'idle':
        name, = entries
        jump, = (pc for pc, op, *args in instructions(native, 'update_rq_clock')
                 if op == 'jmp' and args[-1] == f'<{name}>')
        exercise = {name: 'wake_test published'}
        launch += f"""
/bin/busybox mount -t tracefs tracefs /trace
echo 'p:idle_call update_rq_clock+{jump}' > /trace/kprobe_events
echo 'p:idle_native {name}+{body_offset(native, name)}' >> /trace/kprobe_events
echo 1 > /trace/events/kprobes/enable
wake_test() {{
    /usr/bin/python3.12 -c '
import os
with open("/trace/set_event_pid", "w") as out:
    print(os.getpid(), file=out)
open("/trace/trace", "w").close()
for _ in range(16):
    if not os.fork():
        os._exit(0)
    assert os.wait()[1] == 0
'
    /bin/busybox cat /trace/trace > /output/$1.trace
    echo > /trace/set_event_pid
}}
wake_test before
"""
    launch += ordinary_entries(tmp_path, files, entries, policies, exercise=exercise)
    if exercise:
        launch += 'wake_test after\n' if group == 'idle' else 'mount_test after\n'
    guest(tmp_path / 'guest', output, image.resolve(), files, launch, group,
          kernel_args=kernel_args, memory_mib=512, retire_staging=True)
    raw = output / group
    assert gzip.decompress((raw / 'launch.rc.gz').read_bytes()).strip() == b'0'
    sections = ELF(native).sections
    for filename, section in [('kernel.notes', '.notes'), ('kernel.btf', '.BTF')]:
        expected, = (s.data for s in sections if s.name == section)
        with gzip.open(raw / (filename + '.gz')) as stream:
            assert expected and stream.read() == expected
    check_publications(raw, cases, policies)
    if group == 'idle':
        # Keep the exact same object and warning sites, withhold only the last grant.
        guest(tmp_path / 'partial', output, image.resolve(), files, launch, 'partial',
              kernel_args=kernel_args.rsplit(',', 1)[0], memory_mib=512, retire_staging=True)
        partial = output / 'partial'
        assert gzip.decompress((partial / 'launch.rc.gz').read_bytes()).strip() == b'0'
        check_publications(partial, {name: {'safe': 'write to non-allowlisted shared field'}}, policies)
        files[f'{name}/version.o'] = bounded
        guest(tmp_path / 'bounded', output, image.resolve(), files, launch, 'bounded',
              kernel_args=kernel_args, memory_mib=512, retire_staging=True)
        denied = output / 'bounded'
        assert gzip.decompress((denied / 'launch.rc.gz').read_bytes()).strip() == b'0'
        check_publications(denied, {name: {'safe': 'cannot write into'}}, policies)
        for phase in ('before', 'published', 'after'):
            trace = gzip.decompress((raw / f'{phase}.trace.gz').read_bytes()).decode()
            calls = trace.count('idle_call:')
            assert calls and trace.count('idle_native:') == (0 if phase == 'published' else calls), trace
    if group == 'ext4':
        for phase in ('before', *readers, 'after'):
            trace = gzip.decompress((raw / f'{phase}.trace.gz').read_bytes()).decode()
            for label, name in readers.items():
                if f'<{name}>' in calls:
                    assert f'{label}_call:' in trace, trace
            assert {r for r in readers if f'{r}_native:' in trace} == readers.keys() - {phase}, trace
