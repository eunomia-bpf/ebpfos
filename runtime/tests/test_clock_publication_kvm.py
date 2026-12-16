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
from runtime.tests.test_safety_policy import boundary_driver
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
def test_runqueue_readers(request, tmp_path):
    cases = dict(nr_running={}, nr_context_switches={},
                 nr_context_switches_cpu={'safe': 'pointer arithmetic on ptr_or_null_'})
    check_readers(request, tmp_path, 'runqueue', cases, ('safe',))


@pytest.mark.guest
def test_ext4_publication(request, tmp_path):
    cases = {'ext4_' + name: {} for name in (
        'buffer_uptodate', 'has_journal_option', 'block_bitmap', 'inode_bitmap',
        'inode_table', 'free_group_clusters', 'free_inodes_count', 'itable_unused_count',
        'get_group_number', 'get_group_no_and_offset', 'get_stripe_size', 'inode_blocks',
        'orphan_file_empty')}
    check_readers(request, tmp_path, 'ext4', cases, ('safe',))


def paired_cost(group, entries):
    # Measure only the operation, with probes disabled, in the same task.
    setup = ('/bin/busybox losetup /dev/loop0 /journal\n/bin/busybox losetup /dev/loop1 /plain'
             if group == 'ext4' else '')
    return f"""
echo 0 > /trace/events/kprobes/enable
{setup}
/usr/bin/python3.12 - {group} {' '.join(entries)} > /output/pairs <<'END'
import ctypes, json, os, sys, time
from contextlib import ExitStack
from pathlib import Path
from runtime.link.component_version import ComponentVersion
group = sys.argv[1]
# An idle runqueue wakeup requires an eligible second CPU.
if group != "idle":
    os.sched_setaffinity(0, [min(os.sched_getaffinity(0))])
if group == "ext4":
    libc = ctypes.CDLL(None, use_errno=True)
    expected = open("/expected", "rb").read()
    def operation():
        for dev in (b"/dev/loop1", b"/dev/loop0"):
            assert libc.mount(dev, b"/lower", b"ext4", 1, None) == 0, ctypes.get_errno()
            assert open("/lower/payload", "rb").read() == expected
            if dev == b"/dev/loop0":
                assert libc.mount(None, b"/lower", None, 32, None) == 0, ctypes.get_errno()
            assert libc.umount(b"/lower") == 0, ctypes.get_errno()
    count = 1
elif group == "runqueue":
    fd = os.open("/proc/stat", os.O_RDONLY)
    def operation():
        assert b"procs_running " in os.pread(fd, 65536, 0)
    count = 512
else:
    def operation():
        if os.fork() == 0:
            os._exit(0)
        assert os.wait()[1] == 0
    count = 32
with ExitStack() as objects:
    versions = []
    for name in sys.argv[2:]:
        component = json.load(open("/" + name + "/component.json"))
        v = objects.enter_context(ComponentVersion(component, "/" + name + "/version.o",
                                  library="/libcomponent.so", policy="safe")).load()
        assert [p["tier"] for p in v.programs()] == ["verified"]
        versions.append(v)
    probe = Path("/trace/events/kprobes/enable")
    trace = Path("/trace/trace")
    for pair in range(128):
        elapsed = [0, 0]
        for active in (pair % 2, 1 - pair % 2):
            with ExitStack() as links:
                if active:
                    for v in versions:
                        link = links.enter_context(v.bind(scope="pid", pid=os.getpid()))
                        links.callback(link.unlink)
                if pair in (0, 127):
                    Path("/trace/set_event_pid").write_text(str(os.getpid()))
                    trace.write_text("")
                    probe.write_text("1")
                    for _ in range(16 if group == "idle" else 1):
                        operation()
                    probe.write_text("0")
                    with Path("/output/timed-%d.trace" % active).open("a") as log:
                        log.write(trace.read_text())
                operation()
                start = time.perf_counter_ns()
                for _ in range(count):
                    operation()
                elapsed[active] = time.perf_counter_ns() - start
        print(count, *elapsed, flush=True)
END
"""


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
    sites = {}
    if group == 'runqueue':
        sites = {name: ('show_stat', name) for name in entries if not cases[name]}
        launch += '''
exercise() {
    echo > /trace/trace
    /bin/busybox cat /proc/stat > /output/$1.stat
    /bin/busybox cat /trace/trace > /output/$1.trace
}
'''
    if group == 'idle':
        sites['idle'] = ('update_rq_clock', '_update_idle_rq_clock_pelt')
    if group == 'ext4':
        # An unrelated scheduler grant must not invalidate the immutable count.
        kernel_args = 'ebpfos_safe_writes=rq.clock_pelt'
        sites['buffer'] = ('__ext4_get_inode_loc', 'ext4_buffer_uptodate')
        sites['journal'] = ('ext4_fill_super', 'ext4_has_journal_option')
        sites['stripe'] = ('ext4_fill_super', 'ext4_get_stripe_size')
        sites['inode'] = ('__ext4_iget', 'ext4_inode_blocks')
        sites['orphan'] = ('ext4_reconfigure', 'ext4_orphan_file_empty')
    phases = {name: label for label, (_, name) in sites.items()}
    if sites:
        # Some readers have only inlined callers in this image. Exercise every
        # publication, but require dispatch evidence at the surviving calls.
        for name, denials in cases.items():
            if 'safe' not in denials:
                phases.setdefault(name, name.removeprefix('ext4_'))
        launch += '/bin/busybox mount -t tracefs tracefs /trace\n'
    for label, (caller, name) in sites.items():
        site, = (pc for pc, op, *args in instructions(native, caller)
                 if op in ('call', 'jmp') and args[-1] == f'<{name}>')
        launch += f"echo 'p:{label}_call {caller}+{site}' >> /trace/kprobe_events\n"
    for name, label in phases.items():
        launch += f"echo 'p:{label}_native {name}+{body_offset(native, name)}' >> /trace/kprobe_events\n"
    if group == 'ext4':
        seed = tmp_path / 'seed'
        seed.mkdir()
        (seed / 'payload').write_bytes(bytes(range(256)) * 64)
        files['expected'] = seed / 'payload'
        for label, feature in [('plain', '^has_journal'), ('journal', 'orphan_file')]:
            disk = tmp_path / label
            subprocess.run(['mkfs.ext4', '-q', '-d', seed, '-O', feature, '-F', disk, '32M'],
                           check=True)
            files[label] = disk
        launch += """
/bin/busybox mkdir /lower
exercise() {
    echo > /trace/trace
    for fs in plain journal; do
        /bin/busybox losetup /dev/loop0 /$fs
        /bin/busybox mount -t ext4 -o ro /dev/loop0 /lower
        /bin/busybox cmp /expected /lower/payload
        if [ "$fs" = journal ]; then
            /bin/busybox mount -t ext4 -o remount,rw /dev/loop0 /lower
        fi
        /bin/busybox umount /lower
        /bin/busybox losetup -d /dev/loop0
    done
    /bin/busybox cat /trace/trace > /output/$1.trace
}
"""
    if group == 'idle':
        launch += """
exercise() {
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
}
"""
    exercise = {name: f'exercise {label}' for name, label in phases.items()}
    if sites:
        launch += 'echo 1 > /trace/events/kprobes/enable\nexercise before\n'
    launch += ordinary_entries(tmp_path, files, entries, policies, exercise=exercise)
    if group == 'ext4':
        # Reuse the real reader without adding any field requests.
        files['boundary'] = boundary_driver(tmp_path)
        launch += ('/boundary --binding /ext4_buffer_uptodate/version.o '
                   'ext4_buffer_uptodate ext4_has_journal_option > /output/binding\n')
    if sites:
        launch += 'exercise after\n'
    timed = paired_cost(group, phases) if sites else ''
    guest(tmp_path / 'guest', output, image.resolve(), files, launch + timed, group,
          kernel_args=kernel_args, memory_mib=512, cpus=8 if group == 'runqueue' else 4, retire_staging=True)
    raw = output / group
    assert gzip.decompress((raw / 'launch.rc.gz').read_bytes()).strip() == b'0'
    sections = ELF(native).sections
    for filename, section in [('kernel.notes', '.notes'), ('kernel.btf', '.BTF')]:
        expected, = (s.data for s in sections if s.name == section)
        with gzip.open(raw / (filename + '.gz')) as stream:
            assert expected and stream.read() == expected
    check_publications(raw, cases, policies)
    if sites:
        pairs = gzip.decompress((raw / 'pairs.gz').read_bytes()).splitlines()
        for active in (0, 1):
            trace = gzip.decompress((raw / f'timed-{active}.trace.gz').read_bytes()).decode()
            for label in sites:
                calls = trace.count(f'{label}_call:')
                assert calls and trace.count(f'{label}_native:') == (0 if active else calls), trace
        assert len(pairs) == 128 and all(len(row.split()) == 3 and min(map(int, row.split())) > 0
                                      for row in pairs)
    if group == 'runqueue':
        # Both bitmap walks bound the CPU to 0..7. On a smaller guest the
        # same bound no longer proves that every selection is valid.
        guest(tmp_path / 'small', output, image.resolve(), files, launch, 'small',
              memory_mib=512, cpus=4, retire_staging=True)
        small = output / 'small'
        assert gzip.decompress((small / 'launch.rc.gz').read_bytes()).strip() == b'0'
        check_publications(small, dict.fromkeys(entries, cases['nr_context_switches_cpu']), policies)
        last = 1
        for phase in ('before', *sites, 'after'):
            rows = gzip.decompress((raw / f'{phase}.stat.gz').read_bytes()).decode().splitlines()
            values = {row.split()[0]: int(row.split()[1]) for row in rows if row.startswith(('ctxt ', 'procs_running '))}
            assert values['ctxt'] >= last
            assert values['procs_running'] > 0
            last = values['ctxt']
    if group == 'ext4':
        assert gzip.decompress((raw / 'binding.gz').read_bytes()).strip() == (
            b'inactive ext4_buffer_uptodate matched, ext4_has_journal_option refused')
        # Keep the count and all type declarations, but hold the cursor
        # still as the count drops. A positive count alone is insufficient.
        reader = 'ext4_orphan_file_empty'
        elf = ELF(entries[reader], machine=247)
        section, = (s for s in elf.sections if s.name == 'component/' + reader)
        step, = (i for i, (op, _, _, imm) in enumerate(struct.iter_unpack('<BBhi', section.data))
                 if op == 0x07 and imm > 0)
        section.data = bytearray(section.data)
        struct.pack_into('<i', section.data, step * 8 + 4, 0)
        altered = tmp_path / 'stationary.o'
        elf.write(altered)
        control = {}
        command = ordinary_entries(tmp_path, control, {reader: entries[reader]}, policies)
        init = 'set -e\nexport PYTHONHOME=/usr PYTHONDONTWRITEBYTECODE=1\n'
        for label, obj, grant in (
                ('stride', altered, kernel_args),
                ('count', entries[reader], 'ebpfos_safe_writes=ext4_orphan_info.of_blocks')):
            control[f'{reader}/version.o'] = obj
            guest(tmp_path / label, output, image.resolve(), control, init + command,
                  label, kernel_args=grant, memory_mib=512, retire_staging=True)
            denied = output / label
            assert gzip.decompress((denied / 'launch.rc.gz').read_bytes()).strip() == b'0'
            check_publications(denied, {reader: {
                'safe': "invalid mem access 'untrusted_ptr_or_null_'"}}, policies)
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
    if sites:
        for phase in ('before', *phases.values(), 'after'):
            trace = gzip.decompress((raw / f'{phase}.trace.gz').read_bytes()).decode()
            if phase in phases.values():
                assert f'{phase}_native:' not in trace, trace
            for label in sites:
                calls = trace.count(f'{label}_call:')
                assert calls, trace
                if phase != label:
                    assert trace.count(f'{label}_native:') == calls, trace
