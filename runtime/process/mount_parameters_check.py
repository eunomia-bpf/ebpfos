"""Internal KVM mount-parameter execution check over Session or rt session."""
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
from runtime.link.source_module import compile_units
from tools.kvm_guest import guest

STAGES = ['original', 'first', 'restored-first', 'second', 'restored-second', 'unloaded']
ROOTS = ['ramfs_parse_param', 'shmem_parse_one']


def report(raw):
    def read(path):
        return gzip.decompress(path.with_name(path.name + '.gz').read_bytes()).decode()

    output, native = raw / 'session/object-link', raw / 'native/native'
    events = [json.loads(line) for line in read(output / 'object-session.jsonl').splitlines()]
    if any(e['errno'] for e in events):
        raise ValueError('mount parameter session failed')
    if {x['name'] for e in events for x in e.get('retired_source_views', [])} != {'first', 'second'}:
        raise ValueError('source leases did not retire after provider removal')
    prepared = [e for e in events if e['op'] == 'prepare_global']
    if [e['compared_versions'] for e in prepared] != [2, 4]:
        raise ValueError('both original source contracts were not checked')
    observations, references, traces = [], [], []
    addresses = ['ramfs_array', 'shmem_array']
    for stage in STAGES:
        rows = list(csv.DictReader(io.StringIO(read(output / (stage + '.csv')))))
        original = list(csv.DictReader(io.StringIO(read(native / (stage + '.csv')))))
        if len(rows) != 40 or len(original) != 40 or read(native / (stage + '.rc')).strip() != '0':
            raise ValueError('incomplete native mount observations: ' + stage)
        for row, reference in zip(rows, original):
            if any(row[k] != reference[k] for k in row if k not in addresses):
                raise ValueError('native mount result differs: ' + stage)
            if row['attempts'] != '8' or int(row['mounted']) + int(row['rejected']) != 8:
                raise ValueError('incomplete mount case')
            observations.append(dict(stage=stage, **row))
            references.append(dict(stage=stage, **reference))
        if stage == 'unloaded':
            continue
        counts = list(csv.DictReader(io.StringIO(read(output / (stage + '-trace.csv')))))
        if len(counts) != 16:
            raise ValueError('incomplete replacement trace: ' + stage)
        generation = 0 if stage == 'first' else 1 if stage == 'second' else None
        for i, row in enumerate(counts):
            method, cpu = int(row['method']), int(row['cpu'])
            expected = [72, 168][method % 2] if generation == method // 2 else 0
            if (method, cpu) != (i // 4, i % 4) or int(row['calls']) != expected:
                raise ValueError('replacement body count differs: ' + stage + ' ' + str(row))
            traces.append(dict(stage=stage, **row))
    if any(row[k] != observations[0][k] for row in observations for k in addresses):
        raise ValueError('original parameter arrays moved')
    if any(read(native / (stage + '.rc')).strip() != '0' for stage in STAGES):
        raise ValueError('native mount lifecycle failed')
    extract = raw / 'extract'
    extract.mkdir(exist_ok=True)
    sessions = [dict(step=e['step'], op=e['op'], name=e.get('name', ''), errno=e['errno'],
                     retired=';'.join(x['name'] for x in e.get('retired_source_views', []))) for e in events]
    for name, rows in [('observations', observations), ('native', references), ('traces', traces), ('sessions', sessions)]:
        with (extract / (name + '.csv')).open('w') as stream:
            writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator='\n')
            writer.writeheader()
            writer.writerows(rows)
    return dict(operations=len(events), observations=len(observations), native_comparisons=len(references),
                mount_attempts=sum(int(r['attempts']) for r in observations),
                mounted=sum(int(r['mounted']) for r in observations),
                rejected=sum(int(r['rejected']) for r in observations),
                files_checked=sum(int(r['files_checked']) for r in observations),
                replacement_probe_hits=sum(int(r['calls']) for r in traces),
                cpus=4, executed_replacement_bodies=4, new_linux_source_names_executed=2,
                original_array_addresses_stable=True, retired_source_leases=2, new_ebpf_admissions=0)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['source', 'build', 'image', 'binding-ir', 'binding-optimized-ir', 'binding-elf',
                 'effects-reader', 'module', 'work', 'out']:
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--interface', choices=['library', 'command'], default='library')
    a = parser.parse_args()
    source, build, work, out = [getattr(a, name).resolve() for name in ['source', 'build', 'work', 'out']]
    work.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)

    def run(label, command, cwd=None):
        command = list(map(str, command))
        q = subprocess.run(command, cwd=cwd, capture_output=True)
        (out / (label + '.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=command, rc=q.returncode)).encode() + b'\n' + q.stdout + q.stderr))
        if q.returncode:
            raise RuntimeError(label + ': ' + q.stderr.decode(errors='replace')[-4000:])
        return q.stdout

    with tarfile.open(out / 'controller-source.tar.gz', 'w:gz') as archive:
        for directory in ['runtime/link', 'tools/componentizer/effects']:
            for path in sorted((ROOT / directory).rglob('*')):
                if path.is_file() and '__pycache__' not in path.parts:
                    archive.add(path, arcname=str(path.relative_to(ROOT)))
        for name in ['runtime/process/object_link.py', 'tools/kvm_guest/__init__.py','tools/kvm_guest/__main__.py','tools/kvm_guest/memory.py','tools/kvm_guest/export.c', 'runtime/process/mount_parameters_check.py']:
            archive.add(ROOT / name, arcname=name)
    fixture, trace_source = ROOT / 'tests/mount-parameters/workload.c', ROOT / 'tests/scheduler-views'
    for path in [fixture, trace_source / 'trace.c', trace_source / 'trace.h']:
        (out / (path.name + '.gz')).write_bytes(gzip.compress(path.read_bytes()))
    client = work / 'mount-workload'
    run('client-build', ['clang-18', '-O2', '-Wall', '-Wextra', '-Werror', '-static', fixture, '-o', client])
    trace = work / 'trace'
    trace.mkdir(exist_ok=True)
    for name in ['trace.c', 'trace.h']:
        shutil.copyfile(trace_source / name, trace / name)
    (trace / 'Makefile').write_text('obj-m := rt_mount_trace.o\nrt_mount_trace-y := trace.o\n')
    run('trace-build', ['make', '-s', '-C', source, 'O=' + str(build), 'M=' + str(trace), 'LLVM=-18', 'modules'])
    versions = json.loads((a.module.parent / 'versions.json').read_bytes())['versions']
    if len(versions) != 2:
        raise ValueError('expected two unchanged-source generations')
    targets = [{e['source']: e['target'] for e in v['entries']} for v in versions]
    effects = {}
    for root in ROOTS:
        unit = next(u for u in versions[0]['translation_units'] if any(e['source'] == root for e in u['entries']))
        location, destination = work / root, out / 'sources' / root
        location.mkdir(exist_ok=True)
        destination.mkdir(parents=True, exist_ok=True)

        def unit_run(label, command, cwd=None):
            return run(root + '-' + label, command, cwd)

        _, bodies = compile_units(build=build, recipe=Path(unit['recipe']),
                                  units=[('original', Path(unit['source_file']).read_text())],
                                  work=location, out=destination, run=unit_run)
        effects[root] = bodies[0]
    session = Session()
    for root in ROOTS:
        session.baseline(root, effects[root])
    session.execute(['/bin/busybox', 'insmod', '/rt_mount_versions.ko'])
    names = [targets[i][root] for i in range(2) for root in ROOTS]
    session.execute(['/bin/busybox', 'insmod', '/rt_mount_trace.ko', 'methods=' + ','.join(names)])

    def observe(stage):
        session.execute(['/mount-workload', 'trace' if stage != 'unloaded' else 'native'], stdout='/output/' + stage + '.csv')
        if stage != 'unloaded':
            session.execute(['/bin/busybox', 'mv', '/output/trace.csv', '/output/' + stage + '-trace.csv'])

    observe('original')
    for i, name in enumerate(['first', 'second']):
        bindings = [dict(function=root, replacement=targets[i][root], source=str(effects[root]), source_function=root) for root in ROOTS]
        session.commands.append(dict(op='prepare_global', name=name, bindings=bindings, module='rt_mount_versions', backend='native'))
    session.execute(['/mount-workload', 'pinned'])
    for name in ['first', 'second']:
        session.commands.append(dict(op='switch_global', name=name, **{'from': 0, 'to': 1}))
        observe(name)
        session.execute(['/mount-workload', 'pinned'])
        session.commands.append(dict(op='switch_global', name=name, **{'from': 1, 'to': 0}))
        session.commands.append(dict(op='close_global', name=name, retirement_wait_ms=10000))
        observe('restored-' + name)
    session.execute(['/bin/busybox', 'rmmod', 'rt_mount_trace'])
    session.execute(['/mount-workload', 'unload'])
    observe('unloaded')
    config = dict(sdk=source, libbpf=build / 'tools/bpf/resolve_btfids/libbpf/libbpf.a', image=a.image.resolve(),
                  binding_ir=a.binding_ir.resolve(), binding_optimized_ir=a.binding_optimized_ir.resolve(),
                  binding_elf=a.binding_elf.resolve(), effects_reader=a.effects_reader.resolve(),
                  differential_effects=True, mode='native-comparison', memory_mib=4096, timeout_seconds=1800,
                  file=['mount-workload=' + str(client), 'rt_mount_versions.ko=' + str(a.module.resolve()),
                        'rt_mount_trace.ko=' + str(trace / 'rt_mount_trace.ko')])
    if a.interface == 'library':
        session.run(work=work / 'session', out=out / 'session', **config)
    else:
        command = ['python3', '-B', ROOT / 'tools/rt.py', 'session', '--plan', session.write(work / 'plan.json'),
                   '--work', work / 'session', '--out', out / 'session']
        for key, value in config.items():
            if key == 'file':
                for item in value:
                    command += ['--file', item]
            elif value is True:
                command += ['--' + key.replace('_', '-')]
            else:
                command += ['--' + key.replace('_', '-'), str(value)]
        run('command', command)
    native = out / 'native'
    native.mkdir(exist_ok=True)
    launch = ''.join('/mount-workload native > /output/' + stage + '.csv 2> /output/' + stage + '.log\necho $? > /output/' + stage + '.rc\n' for stage in STAGES)
    guest(work / 'native', native, a.image.resolve(), {'mount-workload': client}, launch, 'native', memory_mib=512, timeout_seconds=600)
    result = report(out)
    (out / 'report.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result), flush=True)


if __name__ == '__main__':
    main()
