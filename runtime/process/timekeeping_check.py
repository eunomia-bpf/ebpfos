"""Internal original-data and scheduler-class execution check over Session."""
import argparse
import csv
import gzip
import io
import json
from pathlib import Path
import shutil
import subprocess
import tarfile

from runtime.link.api import Session
from runtime.link.pipeline import ROOT
from runtime.link.sdk import sdk_includes
from runtime.link.source_module import compile_units
from tools.kvm_guest import guest


STAGES = ['original', 'first', 'first-updated', 'clock-restored',
          'second', 'second-updated', 'restored', 'unloaded']
SETTINGS = [(5, 7), (5, 7), (13, 37), (13, 37), (13, 37), (7, 11), (7, 11), (7, 11)]


def report(raw):
    def read(path):
        return gzip.decompress(path.with_name(path.name + '.gz').read_bytes()).decode()

    output, native = raw / 'session/object-link', raw / 'native/native'
    events = [json.loads(line) for line in read(output / 'object-session.jsonl').splitlines()]
    failures = [(e.get('name'), e['errno']) for e in events if e['errno']]
    if failures != [('wrong-owner', -95), ('wrong-abi', -91)]:
        raise ValueError('cold owner/prototype refusals differ')
    if any(e.get('kernel_publications') for e in events if e['errno']):
        raise ValueError('refused request published')
    commands = json.loads(read(raw / 'session/input-plan.json'))['commands']
    removal = next(i for i, c in enumerate(commands, 1)
                   if c.get('argv') == ['/time-workload', 'unload', 'rt_sched_hotplug'])
    statuses = [e for e in events if e['op'] == 'status']
    if any(e['code_units_alive'] != (1 if e['step'] < removal else 0) for e in statuses):
        raise ValueError('loaded provider BTF lifetime differs')
    retired = {x['name'] for e in events for x in e.get('retired_source_views', [])}
    if retired != {'clock-first', 'clock-second', 'rr-first', 'rr-second'}:
        raise ValueError('source leases did not retire after module removal')
    semantic = ['stage', 'cpu', 'time_calls', 'interval_calls', 'errors', 'has_mm',
                'policy', 'order', 'tables_unchanged', 'interval', 'tick_nsec',
                'syscall_ns', 'input', 'tai_seconds', 'milliseconds', 'boot_offset']
    observations, references = [], []
    for index, stage in enumerate(STAGES):
        rows = list(csv.DictReader(io.StringIO(read(output / (stage + '.csv')))))
        expected = list(csv.DictReader(io.StringIO(read(native / (stage + '.csv')))))
        if len(rows) != 4 or len(expected) != 4 or read(native / (stage + '.rc')).strip() != '0':
            raise ValueError('missing worker/native rows: ' + stage)
        for cpu, (row, reference) in enumerate(zip(rows, expected)):
            if any(row[k] != reference[k] for k in semantic):
                raise ValueError('native relations differ: ' + stage)
            facts = dict(time_calls='192', interval_calls='64', errors='0', has_mm='0',
                         policy='2', order='1', tables_unchanged='1', cpu=str(cpu))
            if any(row[k] != v for k, v in facts.items()):
                raise ValueError('worker or class result differs: ' + stage)
            time_generation = 0 if index in (1, 2) else 1 if index in (4, 5) else None
            rr_generation = 0 if index in (1, 2, 3) else 1 if index in (4, 5) else None
            probes = [192 if i == time_generation else 0 for i in range(2)]
            probes += [64 if i == rr_generation else 0 for i in range(2)]
            if [int(row[k]) for k in ['probe_time_first', 'probe_time_second',
                                     'probe_rr_first', 'probe_rr_second']] != probes:
                raise ValueError('replacement own-body probes differ: ' + stage)
            for value in (row, reference):
                for kind in ['real', 'boot', 'tai']:
                    if int(value[kind + '_return']) != int(value['input']) + int(value[kind + '_offset']):
                        raise ValueError('stock timekeeper snapshot differs: ' + stage)
                if int(value['tai_offset']) - int(value['real_offset']) != int(value['tai_seconds']) * 1000000000:
                    raise ValueError('TAI update relation differs')
            observations.append(row)
            references.append(reference)
    identity = ['clock_method', 'interval_method', 'array', 'real_cell', 'boot_cell',
                'tai_cell', 'stop', 'deadline', 'rt', 'fair', 'idle']
    if any(row[k] != observations[0][k] for row in observations for k in identity):
        raise ValueError('original allocations, methods or class identities changed')
    first = {row['stage']: row for row in observations if row['cpu'] == '0'}
    if first['first']['real_offset'] == first['first-updated']['real_offset'] or first['second']['real_offset'] == first['second-updated']['real_offset']:
        raise ValueError('original realtime state did not change')
    for name in ['observer', 'close']:
        if read(native / (name + '.rc')).strip() != '0':
            raise ValueError('native observer lifecycle failed')
    extract = raw / 'extract'
    extract.mkdir(exist_ok=True)
    sessions = [dict(step=e['step'], op=e['op'], errno=e['errno'], name=e.get('name', ''),
                     code_units_alive=e.get('code_units_alive', ''),
                     kernel_publications=e.get('kernel_publications', ''),
                     retired=';'.join(x['name'] for x in e.get('retired_source_views', []))) for e in events]
    for name, rows in [('observations', observations), ('native', references), ('sessions', sessions)]:
        with (extract / (name + '.csv')).open('w') as stream:
            writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator='\n')
            writer.writeheader()
            writer.writerows(rows)
    return dict(operations=len(events), observations=len(observations), native_comparisons=len(references),
                worker_time_calls=sum(int(r['time_calls']) for r in observations),
                worker_interval_calls=sum(int(r['interval_calls']) for r in observations),
                replacement_probe_hits=sum(int(r[k]) for r in observations for k in
                                           ['probe_time_first', 'probe_time_second', 'probe_rr_first', 'probe_rr_second']),
                cpus=4, executed_replacement_bodies=4, new_linux_source_names_executed=1,
                shared_scheduler_class=True, private_scheduler_class=False,
                clock_state_updates=2, original_array_and_cells_stable=True,
                new_ebpf_admissions=0)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['source', 'build', 'image', 'binding-ir', 'binding-optimized-ir', 'binding-elf',
                 'effects-reader', 'module', 'scheduler-module', 'work', 'out']:
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--interface', choices=['library', 'command'], default='library')
    a = parser.parse_args()
    source, build, work, out = [getattr(a, name).resolve() for name in ['source', 'build', 'work', 'out']]
    work.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)

    def run(label, args, cwd=None):
        args = list(map(str, args))
        result = subprocess.run(args, cwd=cwd, capture_output=True)
        (out / (label + '.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args, rc=result.returncode)).encode() + b'\n' + result.stdout + result.stderr))
        if result.returncode:
            raise RuntimeError(label + ': ' + result.stderr.decode(errors='replace')[-4000:])
        return result.stdout

    with tarfile.open(out / 'controller-source.tar.gz', 'w:gz') as archive:
        for directory in ['runtime/link', 'tools/componentizer/effects']:
            for path in sorted((ROOT / directory).rglob('*')):
                if path.is_file() and '__pycache__' not in path.parts:
                    archive.add(path, arcname=str(path.relative_to(ROOT)))
        for name in ['runtime/process/object_link.py', 'tools/kvm_guest/__init__.py','tools/kvm_guest/__main__.py','tools/kvm_guest/memory.py','tools/kvm_guest/export.c', 'runtime/process/timekeeping_check.py']:
            archive.add(ROOT / name, arcname=name)
    includes = sdk_includes(source, work, run)
    client = work / 'time-workload'
    run('client-build', ['clang-18', '-O2', '-static', ROOT / 'tests/timekeeping-views/workload.c', '-o', client])
    observer = work / 'observer'
    observer.mkdir(exist_ok=True)
    for name in ['device.c', 'control.h']:
        shutil.copy2(ROOT / 'tests/timekeeping-views' / name, observer / name)
    (observer / 'Makefile').write_text('obj-m += rt_time_observe.o\nrt_time_observe-y := device.o\nccflags-y += -I' + str(source / 'kernel/sched') + '\n')
    run('observer-build', ['make', '-s', '-C', source, 'O=' + str(build), 'M=' + str(observer), 'LLVM=-18', 'modules'])
    for path in (ROOT / 'tests/timekeeping-views').iterdir():
        if path.is_file():
            (out / (path.name + '.gz')).write_bytes(gzip.compress(path.read_bytes()))
    time_versions = json.loads((a.module.parent / 'versions.json').read_text())['versions']
    rr_versions = json.loads((a.scheduler_module.parent / 'versions.json').read_text())['versions']
    roots = ['ktime_mono_to_any', 'get_rr_interval_rt']
    targets, effects = {}, {}
    for root, versions in zip(roots, [time_versions, rr_versions]):
        targets[root] = [next(e['target'] for e in v['entries'] if e['source'] == root) for v in versions]
        unit = next(u for u in versions[0]['translation_units'] if any(e['source'] == root for e in u['entries']))
        location = work / root
        location.mkdir(exist_ok=True)
        unit_out = out / 'sources' / root
        unit_out.mkdir(parents=True, exist_ok=True)

        def unit_run(label, args, cwd=None):
            return run(root + '-' + label, args, cwd=cwd)

        _, compiled = compile_units(build=build, recipe=Path(unit['recipe']),
                                    units=[('original', Path(unit['source_file']).read_text())],
                                    work=location, out=unit_out, run=unit_run)
        effects[root] = compiled[0]

    def binding(root, generation):
        return [dict(function=root, replacement=targets[root][generation], source=str(effects[root]), source_function=root)]

    session = Session()
    for root in roots:
        session.baseline(root, effects[root])
    session.execute(['/bin/busybox', 'insmod', '/rt_time_versions.ko'])
    session.execute(['/bin/busybox', 'insmod', '/rt_sched_hotplug.ko'])
    probe_names = targets[roots[0]] + targets[roots[1]]
    session.execute(['/bin/busybox', 'insmod', '/rt_time_observe.ko', 'methods=' + ','.join(probe_names)])
    session.link('wrong-owner', binding(roots[1], 0), backend='native', module='rt_sched_hotplug', shared_object='dl_sched_class', expect_errno=-95)
    invalid = binding(roots[0], 0)
    invalid[0]['replacement'] = targets[roots[1]][0]
    session.commands.append(dict(op='prepare_global', name='wrong-abi', bindings=invalid, module='rt_sched_hotplug', backend='native', expect_errno=-91))
    for generation, suffix in enumerate(['first', 'second']):
        session.commands.append(dict(op='prepare_global', name='clock-' + suffix, bindings=binding(roots[0], generation), module='rt_time_versions', backend='native'))
        session.link('rr-' + suffix, binding(roots[1], generation), backend='native', module='rt_sched_hotplug', shared_object='rt_sched_class')
    session.execute(['/time-workload', 'pinned', 'rt_time_versions'])
    session.execute(['/time-workload', 'pinned', 'rt_sched_hotplug'])

    def update(seconds, tai):
        session.execute(['/time-workload', 'set', str(seconds), str(tai)])

    def observe(index, clock=None, interval=None):
        milliseconds, tai = SETTINGS[index]
        session.execute(['/time-workload', STAGES[index], clock or 'original', interval or 'original',
                         str(milliseconds), str(tai)], stdout='/output/' + STAGES[index] + '.csv')

    def switch(name, old, new):
        session.commands.append(dict(op='switch_global', name=name, **{'from': old, 'to': new}))

    def close(name):
        session.commands.append(dict(op='close_global', name=name, retirement_wait_ms=5000))

    update(1000000000, 7)
    observe(0)
    switch('clock-first', 0, 1)
    session.select('rr-first')
    observe(1, probe_names[0], probe_names[2])
    update(2000000000, 37)
    observe(2, probe_names[0], probe_names[2])
    switch('clock-first', 1, 0)
    close('clock-first')
    observe(3, interval=probe_names[2])
    session.unlink('rr-first', retirement_wait_ms=5000)
    switch('clock-second', 0, 1)
    session.select('rr-second')
    observe(4, probe_names[1], probe_names[3])
    update(1500000000, 11)
    observe(5, probe_names[1], probe_names[3])
    switch('clock-second', 1, 0)
    close('clock-second')
    session.unlink('rr-second', retirement_wait_ms=5000)
    observe(6)
    session.status('rr-first').status('rr-second')
    session.execute(['/time-workload', 'disarm'])
    session.execute(['/time-workload', 'unload', 'rt_time_versions'])
    session.execute(['/time-workload', 'unload', 'rt_sched_hotplug'])
    session.status('rr-first', release_wait_ms=5000).status('rr-second', release_wait_ms=5000)
    observe(7)
    session.execute(['/bin/busybox', 'rmmod', 'rt_time_observe'])
    configuration = dict(sdk=source, libbpf=build / 'tools/bpf/resolve_btfids/libbpf/libbpf.a', image=a.image.resolve(),
                         binding_ir=a.binding_ir.resolve(), binding_optimized_ir=a.binding_optimized_ir.resolve(), binding_elf=a.binding_elf.resolve(),
                         effects_reader=a.effects_reader.resolve(), differential_effects=True, mode='native-comparison', memory_mib=2048, timeout_seconds=1200,
                         file=['time-workload=' + str(client), 'rt_time_observe.ko=' + str(observer / 'rt_time_observe.ko'),
                               'rt_time_versions.ko=' + str(a.module.resolve()), 'rt_sched_hotplug.ko=' + str(a.scheduler_module.resolve())])
    if a.interface == 'library':
        session.run(work=work / 'session', out=out / 'session', **configuration)
    else:
        args = ['python3', '-B', ROOT / 'tools/rt.py', 'session', '--plan', session.write(work / 'plan.json'), '--work', work / 'session', '--out', out / 'session']
        for key, value in configuration.items():
            if key == 'file':
                for item in value:
                    args += ['--file', item]
            elif value is True:
                args += ['--' + key.replace('_', '-')]
            else:
                args += ['--' + key.replace('_', '-'), str(value)]
        run('command', args)
    native = out / 'native'
    native.mkdir(exist_ok=True)
    launch = '/bin/busybox insmod /rt_time_observe.ko\necho $? > /output/observer.rc\n'
    for index, stage in enumerate(STAGES):
        if index in (0, 2, 5):
            seconds, tai = {0: (1000000000, 7), 2: (2000000000, 37), 5: (1500000000, 11)}[index]
            launch += '/time-workload set ' + str(seconds) + ' ' + str(tai) + ' > /output/set-' + str(index) + '.log 2>&1\necho $? > /output/set-' + str(index) + '.rc\n'
        milliseconds, tai = SETTINGS[index]
        launch += '/time-workload ' + stage + ' original original ' + str(milliseconds) + ' ' + str(tai) + ' > /output/' + stage + '.csv 2> /output/' + stage + '.log\necho $? > /output/' + stage + '.rc\n'
    launch += '/bin/busybox rmmod rt_time_observe\necho $? > /output/close.rc\n'
    guest(work / 'native', native, a.image.resolve(), {'time-workload': client, 'rt_time_observe.ko': observer / 'rt_time_observe.ko'}, launch, 'native', memory_mib=512, timeout_seconds=240)
    result = report(out)
    (out / 'report.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result))


if __name__ == '__main__':
    main()
