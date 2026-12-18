# SPDX-License-Identifier: GPL-2.0-only
"""Check publication of prepared clocks and filesystem readers."""
import csv
import gzip
import json
import os
import re
import struct
import subprocess

import pytest

from runtime.tests.fixtures.safety_policy import check_publications, ordinary_entries
from tools import toolchain
from tools.aot.bind_koperations import TargetBindings
from tools.aot.elf import ELF, btf_dump, btf_types
from tools.aot.lower_unit import lower
from tools.componentizer.component_link import warning_sites
from tools.kvm_guest import guest


@pytest.mark.guest
def test_clock_publication(request, tmp_path):
    check_readers(request, tmp_path, 'clock', dict(rdtsc={}, native_sched_clock={}),
                  ('safe', 'livepatch'))


@pytest.mark.guest
def test_rq_clock_write_requests(request, tmp_path):
    check_readers(request, tmp_path, 'rq', {'update_rq_clock': {}}, ('safe',))


@pytest.mark.guest
def test_fair_publication(request, tmp_path):
    check_readers(request, tmp_path, 'fair',
                  {'set_next_task_fair': {}, 'update_rq_clock': {}}, ('safe',))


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


def member_offset(native, record, field):
    t = next(t for t in btf_dump(native) if t['kind'] == 'STRUCT' and t['name'] == record)
    return next(m['bits_offset'] // 8 for m in t['members'] if m['name'] == field)


def fair_exercise(native):
    code = instructions(native, 'wake_up_new_task')
    site, = (i for i, (_, op, *args) in enumerate(code)
             if op == 'call' and args[-1] == '<update_rq_clock>')
    # Limit the window to the locked class update, before preemption resumes.
    sched = instructions(native, '__sched_setscheduler')
    change, = (i for i, (_, op, *args) in enumerate(sched)
               if op == 'call' and args[-1] == '<sched_change_end>')
    cpu = member_offset(native, 'rq', 'cpu')
    queued = member_offset(native, 'cfs_rq', 'nr_queued')
    return f"""
/bin/busybox mount -t tracefs tracefs /trace
echo 'p:rq_call wake_up_new_task+{code[site][0]} owner=+{cpu}(%di):u32' > /trace/kprobe_events
echo 'p:rq_done wake_up_new_task+{code[site + 1][0]}' >> /trace/kprobe_events
echo 'p:rq_read sched_clock_cpu observed=$arg1:u32' >> /trace/kprobe_events
echo 'p:rq_native update_rq_clock+{body_offset(native, "update_rq_clock")}' >> /trace/kprobe_events
echo 'p:fair_native set_next_task_fair+{body_offset(native, "set_next_task_fair")}' >> /trace/kprobe_events
echo 'p:fair_erase __dequeue_entity queued=+{queued}($arg1):u32' >> /trace/kprobe_events
echo 'p:fair_call __sched_setscheduler+{sched[change][0]}' >> /trace/kprobe_events
echo 'p:fair_done __sched_setscheduler+{sched[change + 1][0]}' >> /trace/kprobe_events
echo 1 > /trace/events/kprobes/enable
exercise() {{
    for peers in 0 5; do
        /usr/bin/python3.12 - "$peers" <<'PY'
import os
import signal
import sys
allowed = os.sched_getaffinity(0)
os.sched_setaffinity(0, [min(allowed)])
workers = []
for _ in range(int(sys.argv[1])):
    pid = os.fork()
    if not pid:
        signal.alarm(5)
        while True:
            pass
    workers.append(pid)
with open("/trace/set_event_pid", "w") as out:
    print(os.getpid(), file=out)
open("/trace/trace", "w").close()
with open("/trace/tracing_on", "w") as out:
    print(1, file=out)
if workers:
    os.sched_setaffinity(0, allowed)
for _ in range(16):
    if not os.fork():
        os._exit(0)
    assert os.wait()[1] == 0
os.sched_setaffinity(0, [min(allowed)])
for policy in [os.SCHED_BATCH, os.SCHED_OTHER] * 8:
    os.sched_setscheduler(0, policy, os.sched_param(0))
    assert os.sched_getscheduler(0) == policy
with open("/trace/tracing_on", "w") as out:
    print(0, file=out)
for pid in workers:
    os.kill(pid, signal.SIGTERM)
    assert os.waitpid(pid, 0)[1] == signal.SIGTERM
PY
        /bin/busybox cat /trace/trace > /output/$1-$peers.trace
        echo > /trace/set_event_pid
    done
}}
exercise before
"""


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
    bind = TargetBindings(native, census=census, ids=tree/'compiler/koperation-ids')
    plugin = toolchain.path('btf-types.so')
    codegen = toolchain.path('bpf-codegen')
    entries = {}
    retry = group == 'rq'
    warnings, writes = [], []
    for name in cases:
        fair = name == 'set_next_task_fair'
        unit = providers[name][0]
        work = tmp_path / name
        work.mkdir()
        typed, body = work / 'typed.bc', work / 'body.bc'
        passes = ['ebpfos-btf-native-object-descriptions']
        owners = [name]
        if group in ('rq', 'fair'):
            if fair:
                members = [name, 'update_cfs_rq_load_avg', '__update_load_avg_se',
                           '__update_load_avg_cfs_rq', '__accumulate_pelt_segments']
            else:
                owners.append('_update_idle_rq_clock_pelt')
                members = owners.copy()
                if retry:
                    members += ['sched_clock_cpu', 'sched_clock', 'native_sched_clock']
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
            if fair:
                # Keep the accounting bodies private and the locked dequeue resident.
                subprocess.run([toolchain.path('entry-bundle-compiled-imports'), '--source-closure',
                                '--replace-native', inputs[0], work/'join.bc', *inputs[1:]], check=True)
                package = work/'root.json'
                package.write_text(json.dumps(dict(id=name, members=[name], entry_points=[name])))
            else:
                subprocess.run(['llvm-link-18', inputs[0], *('--override=' + str(p) for p in inputs[1:]),
                                '-o', work/'join.bc'], check=True)
                package = manifest
            subprocess.run([toolchain.path('native-component'), '--ir', package,
                            work/'join.bc', work/'packed.bc'], check=True)
            typed = work / 'packed.bc'
        else:
            subprocess.run([census, '--type-btf', native, prepared / unit / 'load.bc', name, typed],
                           check=True)
        if group in ('idle', 'rq', 'fair'):
            if group == 'idle':
                with pytest.raises(ValueError, match='linked warnings differ from resident sites'):
                    warning_sites.lower(native, [name, 'update_rq_clock'], typed, work/'extra.bc')
            resumed = work/'resumed.bc'
            ids = warning_sites.lower(native, owners, typed, resumed)
            assert len(ids) == (3 if group == 'idle' else 4)
            typed = resumed
            passes.append('ebpfos-btf-write-requests<runqueues>')
            warnings.extend(f'{name}:{site}' for site in ids)
            fields = ('clock_pelt', 'clock_idle', 'clock_pelt_idle')
            if not fair:
                writes.extend('rq.' + field for field in fields)
            if name == 'update_rq_clock':
                writes.extend(['rq.clock_update_flags', 'rq.clock', 'rq.clock_task'])
                if retry:
                    warnings.extend(f'resched_curr:{site}' for site in ids)
                    writes.extend(['__percpu_layout.__preempt_count', '__percpu_layout.sched_clock_data.clock'])
                else:
                    writes.append('rq.clock.read')
            if group in ('rq', 'fair'):
                passes.append('ebpfos-btf-write-requests<__percpu_area>')
            if fair:
                passes.append('ebpfos-btf-write-requests<init_task>')

        def describe(pipeline, dest):
            subprocess.run(['opt-18', '-load-pass-plugin=' + str(plugin),
                            '-passes=' + ','.join(pipeline + ['verify']), typed, '-o', dest],
                           env=dict(os.environ, EBPFOS_TYPE_BTF=str(native)), check=True)

        describe(passes, body)
        bind(body, name, work)
        obj = work / 'version.o'
        emit = [codegen, '-mtriple=bpf', '-mcpu=v4', '-filetype=obj', '-stack-size-section',
                '--koperation-bindings=' + str(work / 'koperation-bindings.csv'), '--aot-pool-namespace=' + unit,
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
        if fair:
            # The normal path calls the updater directly. Its sibling still
            # needs the inner lock to clear the removed counters.
            ir = subprocess.check_output(['llvm-dis-18', body, '-o', '-'], text=True)
            assert 'call i32 @__update_load_avg_cfs_rq(' in ir.split('\n}', 1)[0]
            unlocked, count = re.subn(r'(?m)^.*call void @_raw_spin_(?:un)?lock\(.*$', '', ir)
            assert count == 2
            (work / 'unlocked.ll').write_text(unlocked)
            no_lock = work / 'unlocked.o'
            subprocess.run([*emit, work / 'unlocked.ll', '-o', no_lock], check=True)
            # Grants are independent of the generated requests.
            sums = 'load_avg load_sum util_avg util_sum runnable_avg runnable_sum'.split()
            avg = sums + ['last_update_time', 'period_contrib']
            removed = ['removed.' + f for f in ('nr', 'load_avg', 'util_avg', 'runnable_avg')]
            writers = {
                name: ['curr', 'next'],
                'update_cfs_rq_load_avg': removed + ['avg.' + f for f in sums],
                '__update_load_avg_cfs_rq': ['avg.' + f for f in avg],
            }
            expected = [(owner, 'runqueues.cfs.' + field)
                        for owner, fields in writers.items() for field in fields]
            assert tags == sorted(expected)
            grants = sorted({'__percpu_layout.' + field for _, field in expected})
            grants += ['task_struct.se.avg.' + field for field in avg + ['util_est']]
            grants += ['task_struct.se.' + field for field in
                       ('vprot', 'exec_start', 'prev_sum_exec_runtime', 'group_node.next', 'group_node.prev')]
            grants += ['rq.cfs_tasks.next', 'rq.cfs_tasks.move', 'rq.misfit_task_load', 'rq.cfs.dequeue']
            writes.extend(grants)
        if retry:
            assert tags == [('sched_clock', '__preempt_count'), ('sched_clock_cpu', '__preempt_count'),
                            ('sched_clock_cpu', 'sched_clock_data.clock')]
            # The same clock body under a different rq entry has no atomic authority.
            ir = subprocess.check_output(['llvm-dis-18', body, '-o', '-'])
            wrong = work / 'resched.o'
            (work / 'resched.ll').write_bytes(ir.replace(b'update_rq_clock', b'resched_curr'))
            subprocess.run([*emit, work / 'resched.ll', '-o', wrong], check=True)
            entries['resched_curr'] = wrong
        elif name == 'update_rq_clock':
            assert not tags, tags
            # A single guarded call site inside a two-trip loop is still a repeated effect.
            lines = subprocess.check_output(['opt-18', '-passes=instnamer', '-S', body, '-o', '-'],
                                            text=True).splitlines()
            site, = (i for i, line in enumerate(lines) if 'call i64 @sched_clock_cpu(' in line)
            assert ' = load i32,' in lines[site-1]
            pred = next(line.split(':')[0] for line in reversed(lines[:site]) if re.match(r'^[-.\w]+:', line))
            lines[site-1:site+1] = ['  br label %twice', 'twice:',
                f'  %trip = phi i32 [0, %{pred}], [%nextTrip, %twice]',
                lines[site-1].replace('load i32', 'load volatile i32'), lines[site],
                '  %nextTrip = add i32 %trip, 1', '  %again = icmp ult i32 %nextTrip, 2',
                '  br i1 %again, label %twice, label %doneReading', 'doneReading:']
            (work / 'twice.ll').write_text('\n'.join(lines) + '\n')
            repeated = work / 'twice.o'
            subprocess.run([*emit, work / 'twice.ll', '-o', repeated], check=True)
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

    kernel_args = ('ebpfos_safe_warn_once=' + ','.join(warnings) +
                   ' ebpfos_safe_writes=' + ','.join(writes)) if writes else ''
    files = {}
    launch = """set -e
export PYTHONHOME=/usr PYTHONDONTWRITEBYTECODE=1
/bin/busybox cat /sys/kernel/notes > /output/kernel.notes
/bin/busybox cat /sys/kernel/btf/vmlinux > /output/kernel.btf
"""
    exercise = {}
    if group == 'idle':
        site, = (pc for pc, op, *args in instructions(native, 'update_rq_clock')
                 if op == 'jmp' and args[-1] == f'<{name}>')
        exercise = {name: 'exercise published'}
        launch += f"""
/bin/busybox mount -t tracefs tracefs /trace
echo 'p:idle_call update_rq_clock+{site}' > /trace/kprobe_events
echo 'p:idle_native {name}+{body_offset(native, name)}' >> /trace/kprobe_events
"""
        launch += """
echo 1 > /trace/events/kprobes/enable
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
exercise before
"""
    if group == 'fair':
        launch += fair_exercise(native)
        # Keep the first publication active until the clock has rolled back.
        files['update_rq_clock/version.o'] = entries.pop('update_rq_clock')
        exercise = {'set_next_task_fair': """
    # Keep the first view refilling translations on the same CPU as the probes.
    /usr/bin/python3.12 - <<'PY' &
import os, time
os.sched_setaffinity(0, [min(os.sched_getaffinity(0))])
while not os.path.exists('/output/stop'):
    for policy in (os.SCHED_BATCH, os.SCHED_OTHER) * 16:
        os.sched_setscheduler(0, policy, os.sched_param(0))
    if not os.path.exists('/output/ready'):
        open('/output/ready', 'w').close()
    time.sleep(0.0001)
PY
    worker=$!
    while [ ! -f /output/ready ]; do kill -0 "$worker"; /bin/busybox sleep 0.01; done
    out=/output/update_rq_clock-safe
    rc=0
    ebpfos publish /update_rq_clock --policy safe --library /libcomponent.so --scope pid --pid $$ > $out.out 2> $out.err || rc=$?
    echo "$rc" > $out.rc
    if [ "$rc" = 0 ]; then
        ebpfos list > /output/current.json
        exercise published
        ebpfos rollback > $out.rollback
        exercise fair_only
    fi
    /bin/busybox touch /output/stop
    wait "$worker"
    /bin/busybox mv /update_rq_clock/verifier $out-logs
"""}
    launch += ordinary_entries(tmp_path, files, entries, policies, exercise=exercise)
    if group in ('fair', 'rq'):
        for entry in cases:
            files[entry + '/component.json'] = tmp_path / entry / 'component.json'
    if retry:
        files['resched_curr/component.json'].write_text(manifest.read_text().replace(name, 'resched_curr'))
    if exercise:
        launch += 'exercise after\n'

    def boot(label, args, *, unstable=False):
        guest(tmp_path / label, output, image.resolve(), files, launch, label,
              kernel_args=args, require_tsc=not unstable, memory_mib=512, retire_staging=True)
        raw = output / label
        assert gzip.decompress((raw / 'launch.rc.gz').read_bytes()).strip() == b'0'
        sections = ELF(native).sections
        for filename, section in [('kernel.notes', '.notes'), ('kernel.btf', '.BTF')]:
            expected, = (s.data for s in sections if s.name == section)
            with gzip.open(raw / (filename + '.gz')) as stream:
                assert expected and stream.read() == expected
        return raw

    def check_denial(raw, entry, reason):
        assert int(gzip.decompress((raw / f'{entry}-safe.rc.gz').read_bytes())) == 1
        log, = (raw / f'{entry}-safe-logs').glob('*/*.gz')
        assert reason in gzip.decompress(log.read_bytes()).decode()
        assert json.loads(gzip.decompress((raw / 'remaining.json.gz').read_bytes())) == []

    if retry:
        # The registered entry reaches the original retry loop. Its progress remains unproven.
        layout = {t['name']: t for t in btf_dump(native) if t['kind'] == 'STRUCT'}
        offset = sum(next(m['bits_offset'] for m in layout[owner]['members'] if m['name'] == field)
                     for owner, field in [('__percpu_layout', 'sched_clock_data'), ('sched_clock_data', 'clock')])
        denial = f'write to non-allowlisted shared field off={offset // 8} size=8'
        raw = boot('retry', kernel_args)
        check_denial(raw, name, 'infinite loop detected')
        check_denial(raw, 'resched_curr', denial)
        return

    raw = boot(group, kernel_args)
    check_publications(raw, cases, policies)
    if group == 'fair':
        log = gzip.decompress((raw / 'kernel.log.gz').read_bytes())
        assert b'sched_clock: Marking stable' in log and b'sched_clock: Marking unstable' not in log
        check_execution(raw, group)
        for label, args in [('missing', kernel_args.replace(',rq.cfs.dequeue', '')),
                            ('writable', kernel_args + ',task_struct.se.on_rq')]:
            check_denial(boot(label, args), 'set_next_task_fair', 'unproven guarded entry pair')
        site = next(w for w in warnings if w.startswith('update_rq_clock:'))
        for label, args, reason in [
                ('missing-clock', kernel_args.replace(',rq.clock.read', ''), 'unproven guarded entry CPU'),
                ('missing-warning', kernel_args.replace(',' + site + ',', ','),
                 'warning site not granted for ' + site)]:
            denied = boot(label, args)
            check_denial(denied, 'update_rq_clock', reason)
            check_publications(denied, {'set_next_task_fair': {}}, policies)
        raw = boot('unstable', kernel_args + ' tsc=unstable', unstable=True)
        log = gzip.decompress((raw / 'kernel.log.gz').read_bytes())
        assert b'Marking TSC unstable' in log and b'sched_clock: Marking stable' not in log
        check_publications(raw, cases, policies)
        files['update_rq_clock/version.o'] = repeated
        denied = boot('repeated', kernel_args)
        check_denial(denied, 'update_rq_clock', 'unproven guarded entry CPU')
        check_publications(denied, {'set_next_task_fair': {}}, policies)
        without_sum = kernel_args.replace(',__percpu_layout.runqueues.cfs.avg.runnable_sum', '')
        refusal = 'write to non-allowlisted shared field'
        check_denial(boot('missing-sum', without_sum), 'set_next_task_fair', refusal)
        files['set_next_task_fair/version.o'] = no_lock
        check_denial(boot('unlocked', kernel_args), 'set_next_task_fair', refusal)
    if group == 'idle':
        # Keep the exact same object and warning sites, withhold only the last grant.
        partial = boot('partial', kernel_args.rsplit(',', 1)[0])
        check_publications(partial, {name: {'safe': 'write to non-allowlisted shared field'}}, policies)
        files[f'{name}/version.o'] = bounded
        denied = boot('bounded', kernel_args)
        check_publications(denied, {name: {'safe': 'cannot write into'}}, policies)
    if exercise:
        check_execution(raw, group)


def check_execution(raw, group):
    if group == 'fair':
        active = json.loads(gzip.decompress((raw / 'current.json.gz').read_bytes()))
        assert len(active) == 2 and all(p['pid'] == 1 for p in active)
        for name in ('set_next_task_fair', 'update_rq_clock'):
            pub = json.loads(gzip.decompress((raw / f'{name}-safe.out.gz').read_bytes()))
            assert (name, pub['id']) in [(p['component'], p['id']) for p in active]
    phases = ['before', 'published', 'after']
    if group == 'fair':
        phases.insert(2, 'fair_only')
    for phase in phases:
        if group == 'idle':
            expected = int(phase != 'published')
            trace = gzip.decompress((raw / f'{phase}.trace.gz').read_bytes()).decode()
            calls = trace.count('idle_call:')
            assert calls and trace.count('idle_native:') == expected * calls, trace
            continue
        for peers in (0, 5):
            trace = gzip.decompress((raw / f'{phase}-{peers}.trace.gz').read_bytes()).decode()
            if peers:
                cpus = re.findall(r'\[(\d+)\].*rq_call:.*owner=(\d+)', trace)
                assert len(cpus) == 16 and any(int(cpu) != int(owner) for cpu, owner in cpus), trace
            for tag in ('rq', 'fair'):
                expected = int(phase in ('before', 'after') or (phase == 'fair_only' and tag == 'rq'))
                calls = trace.split(tag + '_call:')[1:]
                assert len(calls) == trace.count(tag + '_done:') == 16, trace
                for call in calls:
                    window, returned, _ = call.partition(tag + '_done:')
                    assert returned and window.count(tag + '_native:') == expected, trace
                    if tag == 'fair':
                        queued, = re.findall(r'fair_erase:.*queued=(\d+)', window)
                        assert int(queued) > peers, window
                    else:
                        owner, = re.findall(r'owner=(\d+)', window)
                        assert re.findall(r'rq_read:.*observed=(\d+)', window) == [owner], window
