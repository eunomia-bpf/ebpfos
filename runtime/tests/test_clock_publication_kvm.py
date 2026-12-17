# SPDX-License-Identifier: GPL-2.0-only
"""Check publication of prepared clocks and filesystem readers."""
import csv
import gzip
import json
import os
import struct
import subprocess
import sys

import pytest

from runtime.tests.fixtures.safety_policy import check_publications, ordinary_entries
from tools import toolchain
from tools.aot.elf import ELF, btf_dump, btf_types
from tools.aot.lower_unit import lower
from tools.kvm_guest import guest


@pytest.mark.guest
def test_clock_publication(request, tmp_path):
    check_readers(request, tmp_path, 'clock', dict(rdtsc={}, native_sched_clock={}),
                  ('safe', 'livepatch'))


@pytest.mark.guest
def test_rq_clock_write_requests(request, tmp_path):
    check_readers(request, tmp_path, 'rq', {'update_rq_clock': {}}, ('safe',))


@pytest.mark.guest
def test_fair_clear_request(request, tmp_path):
    # Callees still block publication. The request must reach the kernel.
    check_readers(request, tmp_path, 'fair',
                  {'set_next_task_fair': {'safe': 'verified -> unverified:'}}, ('safe',))


@pytest.mark.guest
def test_idle_clock_publication(request, tmp_path):
    check_readers(request, tmp_path, 'idle', {'_update_idle_rq_clock_pelt': {}}, ('safe',))


@pytest.mark.guest
def test_ext4_publication(request, tmp_path):
    cases = {'ext4_' + name: {} for name in (
        'buffer_uptodate', 'has_journal_option', 'block_bitmap', 'inode_bitmap',
        'inode_table', 'free_group_clusters', 'free_inodes_count', 'itable_unused_count',
        'get_group_number', 'get_group_no_and_offset', 'get_stripe_size', 'inode_blocks',
        'orphan_file_empty')}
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
        passes = ['ebpfos-btf-native-object-descriptions']
        owners = [name]
        if group == 'rq':
            owners.append('_update_idle_rq_clock_pelt')
            members = owners + ['sched_clock_cpu', 'sched_clock', 'native_sched_clock']
            manifest = work / 'component.json'
            manifest.write_text(json.dumps(dict(id=name, members=members, entry_points=[name])))
            # Warning sites must match the linked image, including source coordinates.
            current = work / 'current'
            current.mkdir()
            subprocess.run([tree/'compiler/units', '--input', tree/'inputs/linked-ir.bc',
                            '--out', current, '--native-pointer-results',
                            '--select-function=' + ','.join(members)], check=True)
            units = {}
            for table in current.glob('functions-*.tsv'):
                with table.open() as stream:
                    for row in csv.DictReader(stream, delimiter='\t'):
                        units[row['function']] = current / row['id']
            inputs = []
            for member in members:
                source = units[member]
                lower(tree/'compiler', native, source.with_suffix('.bc'), source)
                target = source / 'typed.bc'
                subprocess.run([census, '--type-btf', native, source/'lowered.bc', member, target],
                               check=True)
                inputs.append(target)
            subprocess.run(['llvm-link-18', inputs[0], *('--override=' + str(p) for p in inputs[1:]),
                            '-o', work / 'join.bc'], check=True)
            subprocess.run([toolchain.path('native-component'), '--ir', manifest,
                            work / 'join.bc', work / 'packed.bc'], check=True)
            typed = work / 'packed.bc'
        else:
            subprocess.run([census, '--type-btf', native, prepared / unit / 'load.bc', name, typed],
                           check=True)
        if group == 'fair':
            owners.append('update_cfs_rq_load_avg')
        if group in ('idle', 'rq', 'fair'):
            sites = work/'sites.tsv'
            with sites.open('w') as stream:
                subprocess.run([sys.executable, '-m', 'tools.componentizer.component_link.warning_sites',
                                native, *owners], stdout=stream, check=True)
            rows = sites.read_text().splitlines()
            assert len(rows) == (3 if group == 'idle' else 4), rows
            resumed = work/'resumed.bc'
            subprocess.run([toolchain.path('native-component'), '--warning-sites', typed,
                            sites, resumed], check=True)
            typed = resumed
            if group != 'fair':
                passes.append('ebpfos-btf-write-requests<runqueues>')
            warnings = ','.join(f'{name}:{row.split()[0]}' for row in rows)
            if group == 'rq':
                warnings += ',' + warnings.replace(name, 'resched_curr')
            fields = ('clock_pelt', 'clock_idle', 'clock_pelt_idle')
            grants = ('__percpu_layout.runqueues.cfs.next' if group == 'fair' else
                      ','.join('rq.' + field for field in fields))
            kernel_args = 'ebpfos_safe_warn_once=' + warnings + ' ebpfos_safe_writes=' + grants

            if group == 'rq':
                kernel_args += (',rq.clock_update_flags,rq.clock,rq.clock_task,'
                                '__percpu_layout.__preempt_count,__percpu_layout.sched_clock_data.clock')
            if group in ('rq', 'fair'):
                passes.append('ebpfos-btf-write-requests<__percpu_area>')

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
        emit = [codegen, '-mtriple=bpf', '-mcpu=v4', '-filetype=obj', '-stack-size-section',
                '--koperation-bindings=' + str(work / 'ids.csv'), '--aot-pool-namespace=' + unit,
                '--source-invariants']
        subprocess.run([*emit, body, '-o', obj], check=True)
        sections = ELF(obj, machine=247).sections
        assert not any(s.data for s in sections if s.name == '.bpf.native')
        code, = (s.data for s in sections if s.name == 'component/' + name)
        if group in ('rq', 'fair'):
            types = btf_types(obj)
            prefix = 'component.write/__percpu_area/'
            tags = sorted((types[t['target']]['name'], t['name'][len(prefix):])
                          for t in types.values() if t['kind'] == 17 and t['name'].startswith(prefix)
                          and t['payload'] == b'\xff' * 4)
        if group == 'fair':
            expected = [(name, 'runqueues.cfs.curr'), (name, 'runqueues.cfs.next')]
            for group_name, fields in [('removed', ('nr', 'load_avg', 'util_avg', 'runnable_avg')),
                                       ('avg', ('load_avg', 'load_sum', 'util_avg', 'util_sum',
                                                'runnable_avg', 'runnable_sum'))]:
                expected.extend(('update_cfs_rq_load_avg', f'runqueues.cfs.{group_name}.{field}')
                                for field in fields)
            assert tags == sorted(expected)
        if group == 'rq':
            assert tags == [('sched_clock', '__preempt_count'), ('sched_clock_cpu', '__preempt_count'),
                            ('sched_clock_cpu', 'sched_clock_data.clock')]
            # The same clock body under a different rq entry has no atomic authority.
            ir = subprocess.check_output(['llvm-dis-18', body, '-o', '-'])
            wrong = work / 'resched.o'
            (work / 'resched.ll').write_bytes(ir.replace(b'update_rq_clock', b'resched_curr'))
            subprocess.run([*emit, work / 'resched.ll', '-o', wrong], check=True)
            entries['resched_curr'] = wrong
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
            subprocess.run([*emit, work / 'bounded.bc', '-o', bounded], check=True)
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
    if group in ('idle', 'rq'):
        name, = cases
        caller, op = ('wake_up_new_task', 'call') if group == 'rq' else ('update_rq_clock', 'jmp')
        code = instructions(native, caller)
        site, = (i for i, (_, insn, *args) in enumerate(code)
                 if insn == op and args[-1] == f'<{name}>')
        exercise = {name: 'wake_test published'}
        launch += f"""
/bin/busybox mount -t tracefs tracefs /trace
echo 'p:{group}_call {caller}+{code[site][0]}' > /trace/kprobe_events
echo 'p:{group}_native {name}+{body_offset(native, name)}' >> /trace/kprobe_events
"""
        if group == 'rq':
            launch += f"echo 'p:rq_done {caller}+{code[site + 1][0]}' >> /trace/kprobe_events\n"
        launch += """
echo 1 > /trace/events/kprobes/enable
wake_test() {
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
wake_test before
"""
    launch += ordinary_entries(tmp_path, files, entries, policies, exercise=exercise)
    if group == 'fair':
        files[name + '/component.json'].write_text(json.dumps(dict(id=name, members=owners, entry_points=[name])))
    if group == 'rq':
        files[name + '/component.json'] = manifest
        files['resched_curr/component.json'].write_text(manifest.read_text().replace(name, 'resched_curr'))
    if exercise:
        launch += 'wake_test after\n'
    guest(tmp_path / 'guest', output, image.resolve(), files, launch, group,
          kernel_args=kernel_args, memory_mib=512, retire_staging=True)
    raw = output / group
    assert gzip.decompress((raw / 'launch.rc.gz').read_bytes()).strip() == b'0'
    sections = ELF(native).sections
    for filename, section in [('kernel.notes', '.notes'), ('kernel.btf', '.BTF')]:
        expected, = (s.data for s in sections if s.name == section)
        with gzip.open(raw / (filename + '.gz')) as stream:
            assert expected and stream.read() == expected
    if group == 'rq':
        # The registered entry reaches the original retry loop. Its progress remains unproven.
        layout = {t['name']: t for t in btf_dump(native) if t['kind'] == 'STRUCT'}
        offset = sum(next(m['bits_offset'] for m in layout[owner]['members'] if m['name'] == field)
                     for owner, field in [('__percpu_layout', 'sched_clock_data'), ('sched_clock_data', 'clock')])
        denial = f'write to non-allowlisted shared field off={offset // 8} size=8'
        for entry, reason in [(name, 'infinite loop detected'), ('resched_curr', denial)]:
            assert gzip.decompress((raw / f'{entry}-safe.rc.gz').read_bytes()).strip() == b'1'
            log, = (raw / f'{entry}-safe-logs').glob('*/*.gz')
            assert reason in gzip.decompress(log.read_bytes()).decode()
        assert json.loads(gzip.decompress((raw / 'remaining.json.gz').read_bytes())) == []
        # Positive control for the reliable-TSC guest only. Fold the stable branch
        # before requesting writes, without truncating any exchange loop.
        stable = work / 'stable.bc'
        source = subprocess.check_output(['llvm-dis-18', typed, '-o', '-'])
        key = b'load volatile i32, ptr @__sched_clock_stable, align 4'
        assert source.count(key) == 1
        subprocess.run(['opt-18', '-passes=sccp,simplifycfg,verify', '-o', stable],
                       input=source.replace(key, b'add i32 0, 1'), check=True)
        typed = stable
        describe(passes, work / 'stable-writes.bc')
        bounded = work / 'stable.o'
        subprocess.run([*emit, work / 'stable-writes.bc', '-o', bounded], check=True)
        sections = ELF(bounded, machine=247).sections
        assert not any(section.data for section in sections if section.name == '.bpf.native')
        files[name + '/version.o'] = bounded
        kernel_args = kernel_args.replace(',__percpu_layout.sched_clock_data.clock', '')
        guest(tmp_path / 'stable', output, image.resolve(), files, launch, 'stable',
              kernel_args=kernel_args, memory_mib=512, retire_staging=True)
        raw = output / 'stable'
        assert gzip.decompress((raw / 'launch.rc.gz').read_bytes()).strip() == b'0'
        log = gzip.decompress((raw / 'kernel.log.gz').read_bytes())
        assert b'sched_clock: Marking stable' in log and b'sched_clock: Marking unstable' not in log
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
    if exercise:
        for phase in ('before', 'published', 'after'):
            trace = gzip.decompress((raw / f'{phase}.trace.gz').read_bytes()).decode()
            if group == 'rq':
                # Other scheduler paths also call this clock. Count only the wakeup itself.
                calls = trace.split('rq_call:')[1:]
                assert len(calls) == trace.count('rq_done:') == 16, trace
                for call in calls:
                    window, returned, _ = call.partition('rq_done:')
                    assert returned and window.count('rq_native:') == (0 if phase == 'published' else 1), trace
            else:
                calls = trace.count('idle_call:')
                assert calls and trace.count('idle_native:') == (0 if phase == 'published' else calls), trace
