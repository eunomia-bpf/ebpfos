"""Exercise original namespace data and held inode methods through Session."""
import argparse
import csv
import gzip
import io
import json
from pathlib import Path
import shutil
import subprocess

from runtime.link.api import Session
from runtime.link.pipeline import ROOT
from runtime.link.source_module import compile_units
from runtime.link.sdk import sdk_includes
from tools.kvm_guest import guest


def report(raw):
    def read(path):
        return gzip.decompress(path.with_name(path.name + '.gz').read_bytes()).decode()

    output, native = raw / 'session/object-link', raw / 'native/native'
    events = [json.loads(line) for line in read(output / 'object-session.jsonl').splitlines()]
    failures = [e for e in events if e['errno']]
    if [(e.get('name'), e['errno']) for e in failures] != [('wrong', -95)] or any(e['kernel_publications'] for e in failures):
        raise ValueError('namespace owner refusal differs')
    statuses = [e for e in events if e['op'] == 'status']
    commands = json.loads(read(raw / 'session/input-plan.json'))['commands']
    unload = next(i for i, c in enumerate(commands, 1) if c.get('argv') == ['/namespace-workload', 'unload'])
    exit_signal = next(i for i, c in enumerate(commands, 1)
                       if c.get('argv') == ['/bin/busybox', 'touch', '/output/keep.exit', '/output/revoke.exit'])
    # Module BTF remains discoverable while the unreferenced provider is still
    # loaded. Successful stock removal and lease retirement, before releasing
    # the creators, establish the lifetime result; this is not a refcount.
    if any(e['code_units_alive'] != (1 if e['step'] < unload else 0) for e in statuses):
        raise ValueError('namespace provider BTF lifetime differs')
    retired = {x['name'] for e in events if unload < e['step'] <= exit_signal
               for x in e.get('retired_source_views', [])}
    if retired != {'keep', 'revoke'} or min(e['step'] for e in events if e['op'] == 'join') <= exit_signal:
        raise ValueError('namespace source leases did not retire before creator release')
    observations, references = [], []
    semantic = ['stage', 'cpu', 'calls', 'negative', 'has_mm', 'readlink_match',
                'original_link_operations', 'original_namespace_operations']
    for actor, count in [('original', 4), ('keep', 8), ('revoke', 8), ('fresh', 4)]:
        rows = list(csv.DictReader(io.StringIO(read(output / (actor + '.csv')))))
        expected = list(csv.DictReader(io.StringIO(read(native / (actor + '.csv')))))
        if len(rows) != count or len(expected) != count or read(native / (actor + '.rc')).strip() != '0':
            raise ValueError('incomplete namespace observations: ' + actor)
        for row, reference in zip(rows, expected):
            if any(row[k] != reference[k] for k in semantic):
                raise ValueError('native namespace result differs: ' + actor)
            if any(row[k] != v for k, v in dict(calls='64', negative='64', has_mm='0', readlink_match='1',
                                               original_link_operations='1', original_namespace_operations='1').items()):
                raise ValueError('namespace worker or original allocation differs')
            active = 0 if actor == 'keep' else 1 if actor == 'revoke' and row['stage'] == 'initial' else None
            if [int(row[k]) for k in ['probe_first', 'probe_second']] != [64 if i == active else 0 for i in range(2)]:
                raise ValueError('namespace own-body probes differ: ' + actor + ' ' + row['stage'])
            observations.append(dict(actor=actor, **row))
            references.append(dict(actor=actor, **reference))
    original = observations[0]
    for row in observations:
        if row['actor'] in ['original', 'fresh'] or row['actor'] == 'revoke' and row['stage'] == 'after-unlink':
            if row['method'] != original['method']:
                raise ValueError('original namespace method differs')
    first = {}
    for actor in ['keep', 'revoke']:
        rows = [r for r in observations if r['actor'] == actor]
        initial, after = rows[0], rows[4]
        if any(initial[k] != after[k] for k in ['inode', 'operations']):
            raise ValueError('held namespace object/table changed')
        if actor == 'keep' and initial['method'] != after['method']:
            raise ValueError('unlinked held namespace method changed')
        first[actor] = initial
    for field in ['inode', 'operations', 'method']:
        if first['keep'][field] == first['revoke'][field]:
            raise ValueError('namespace views alias: ' + field)
    for name in ['observer', 'observer-close']:
        if read(native / (name + '.rc')).strip() != '0':
            raise ValueError('native namespace observer failed')
    extract = raw / 'extract'
    extract.mkdir(exist_ok=True)
    for name, rows in [('observations', observations), ('native', references),
                       ('sessions', [dict(step=e['step'], op=e['op'], errno=e['errno'], name=e.get('name', ''),
                                          code_units_alive=e.get('code_units_alive', ''),
                                          journal_open=e.get('controller_journal_open', '')) for e in events])]:
        with (extract / (name + '.csv')).open('w') as stream:
            writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator='\n')
            writer.writeheader()
            writer.writerows(rows)
    return dict(operations=len(events), observations=len(observations), native_comparisons=len(references),
                worker_lookups=sum(int(r['calls']) for r in observations),
                replacement_probe_hits=sum(int(r['probe_first']) + int(r['probe_second']) for r in observations),
                original_allocation_checks=2 * len(observations), cpus=4, generations=2,
                code_retired_while_creators_alive=True, new_ebpf_admissions=0)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ['source', 'build', 'image', 'binding-ir', 'binding-optimized-ir', 'binding-elf',
                 'effects-reader', 'module', 'work', 'out']:
        p.add_argument('--' + name, type=Path, required=True)
    p.add_argument('--interface', choices=['library', 'command'], default='library')
    a = p.parse_args()
    work, out = a.work.resolve(), a.out.resolve()
    work.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)

    def run(label, args, cwd=None):
        args = list(map(str, args))
        q = subprocess.run(args, cwd=cwd, capture_output=True)
        (out / (label + '.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args, rc=q.returncode)).encode() + b'\n' + q.stdout + q.stderr))
        if q.returncode:
            raise RuntimeError(label + ': ' + q.stderr.decode(errors='replace')[-3000:])
        return q.stdout

    fixture, trace_source = ROOT / 'tests/inode-views', ROOT / 'tests/scheduler-views'
    for path in [Path(__file__), *[fixture / n for n in ['namespace.c', 'namespace-device.c', 'namespace-control.h']],
                 trace_source / 'trace.c', trace_source / 'trace.h', a.source / 'fs/proc/internal.h']:
        (out / (path.name + '.gz')).write_bytes(gzip.compress(path.read_bytes()))
    client = work / 'namespace-workload'
    includes = sdk_includes(a.source.resolve(), work, run)
    libbpf = a.build.resolve() / 'tools/bpf/resolve_btfids/libbpf/libbpf.a'
    run('workload-build', ['clang-18', '-O2', '-Wall', '-Wextra', '-Werror', '-static', '-D__EXPORTED_HEADERS__',
                           '-I' + str(ROOT), *includes, fixture / 'namespace.c', libbpf, '-lelf', '-lz', '-lzstd', '-o', client])
    observer, trace = work / 'observer', work / 'trace'
    observer.mkdir(exist_ok=True)
    trace.mkdir(exist_ok=True)
    for name in ['namespace-device.c', 'namespace-control.h']:
        shutil.copyfile(fixture / name, observer / name)
    (observer / 'Makefile').write_text('obj-m := rt_namespace_observer.o\nrt_namespace_observer-y := namespace-device.o\nccflags-y += -I' + str(a.source.resolve() / 'fs/proc') + '\n')
    for name in ['trace.c', 'trace.h']:
        shutil.copyfile(trace_source / name, trace / name)
    (trace / 'Makefile').write_text('obj-m := rt_namespace_trace.o\nrt_namespace_trace-y := trace.o\n')
    for name, directory in [('observer', observer), ('trace', trace)]:
        run(name + '-build', ['make', '-s', '-C', a.source.resolve(), 'O=' + str(a.build.resolve()),
                              'M=' + str(directory), 'LLVM=-18', 'modules'])
    versions = json.loads((a.module.parent / 'versions.json').read_text())['versions']
    root = 'proc_ns_dir_lookup'
    if len(versions) != 2 or any(v['entries'][0]['source'] != root for v in versions):
        raise ValueError('expected two namespace generations')
    targets = [v['entries'][0]['target'] for v in versions]
    unit = versions[0]['translation_units'][0]
    _, effects = compile_units(build=a.build.resolve(), recipe=Path(unit['recipe']),
                               units=[('unchanged', Path(unit['source_file']).read_text())],
                               work=work, out=out, run=run)
    s = Session().baseline(root, effects[0])
    s.execute(['/bin/busybox', 'insmod', '/rt_namespace_versions.ko'])
    s.execute(['/bin/busybox', 'insmod', '/rt_namespace_observer.ko'])
    s.execute(['/bin/busybox', 'insmod', '/rt_namespace_trace.ko', 'methods=' + ','.join(targets), 'all_tasks=1'])

    def workload(*args):
        return ['/bin/busybox', 'env', 'RT_NAMESPACE_TRACE=1', '/namespace-workload', *args]

    def binding(index):
        return [dict(function=root, replacement=targets[index], source=str(effects[0]), source_function=root)]

    s.execute(workload('once', '/output/original', root, root), stdout='/output/original.csv')
    s.link('wrong', binding(0), backend='native', module='rt_namespace_versions', shared_object='pidfs_inode_operations', expect_errno=-95)
    for index, actor in enumerate(['keep', 'revoke']):
        s.link(actor, binding(index), backend='native', module='rt_namespace_versions')
        s.spawn(actor, workload('hold', '/output/' + actor, targets[index], targets[index] if actor == 'keep' else root),
                view=actor, ready=True, stdout='/output/' + actor + '.csv')
    s.unlink('keep').revoke('revoke').unlink('revoke').status('keep').status('revoke')
    s.execute(['/bin/busybox', 'touch', '/output/keep.release'])
    s.execute(['/namespace-workload', 'wait', '/output/keep', 'done'])
    s.execute(workload('once', '/output/fresh', root, root), stdout='/output/fresh.csv')
    s.execute(['/bin/busybox', 'touch', '/output/revoke.release'])
    s.execute(['/namespace-workload', 'wait', '/output/revoke', 'done'])
    s.execute(['/bin/busybox', 'rmmod', 'rt_namespace_trace']).status('keep').status('revoke')
    s.execute(['/namespace-workload', 'pinned']).execute(['/bin/busybox', 'touch', '/output/keep.finish', '/output/revoke.finish'])
    for actor in ['keep', 'revoke']:
        s.execute(['/namespace-workload', 'wait', '/output/' + actor, 'dropped'])
    for actor in ['keep', 'revoke']:
        s.status(actor, release_wait_ms=5000)
    s.execute(['/namespace-workload', 'unload'])
    for actor in ['keep', 'revoke']:
        s.status(actor, release_wait_ms=5000)
    s.execute(['/bin/busybox', 'touch', '/output/keep.exit', '/output/revoke.exit'])
    for actor in ['keep', 'revoke']:
        s.join(actor)
    s.execute(['/bin/busybox', 'rmmod', 'rt_namespace_observer'])
    files = ['namespace-workload=' + str(client), 'rt_namespace_versions.ko=' + str(a.module.resolve()),
             'rt_namespace_observer.ko=' + str(observer / 'rt_namespace_observer.ko'),
             'rt_namespace_trace.ko=' + str(trace / 'rt_namespace_trace.ko')]
    configuration = dict(sdk=a.source.resolve(), libbpf=a.build.resolve() / 'tools/bpf/resolve_btfids/libbpf/libbpf.a',
                         image=a.image.resolve(), binding_ir=a.binding_ir.resolve(), binding_optimized_ir=a.binding_optimized_ir.resolve(),
                         binding_elf=a.binding_elf.resolve(), effects_reader=a.effects_reader.resolve(),
                         differential_effects=True, mode='native-comparison', memory_mib=4096, timeout_seconds=1800, file=files)
    if a.interface == 'library':
        s.run(work=work / 'session', out=out / 'session', **configuration)
    else:
        command = ['python3', '-B', ROOT / 'tools/rt.py', 'session', '--plan', s.write(work / 'plan.json'),
                   '--work', work / 'session', '--out', out / 'session']
        for key, value in configuration.items():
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
    launch = '/bin/busybox insmod /rt_namespace_observer.ko\necho $? > /output/observer.rc\n'
    launch += '/namespace-workload once /output/original ' + root + ' ' + root + ' > /output/original.csv\necho $? > /output/original.rc\n'
    for actor in ['keep', 'revoke']:
        launch += '/namespace-workload hold /output/' + actor + ' ' + root + ' ' + root + ' > /output/' + actor + '.csv 2> /output/' + actor + '.log &\nrt_ns_' + actor + '=$!\n/namespace-workload wait /output/' + actor + ' ready\n'
    launch += '/bin/busybox touch /output/keep.release\n/namespace-workload wait /output/keep done\n'
    launch += '/namespace-workload once /output/fresh ' + root + ' ' + root + ' > /output/fresh.csv\necho $? > /output/fresh.rc\n'
    launch += '/bin/busybox touch /output/revoke.release\n/namespace-workload wait /output/revoke done\n/bin/busybox touch /output/keep.finish /output/revoke.finish\n'
    for actor in ['keep', 'revoke']:
        launch += '/namespace-workload wait /output/' + actor + ' dropped\n'
    launch += '/bin/busybox touch /output/keep.exit /output/revoke.exit\n'
    for actor in ['keep', 'revoke']:
        launch += 'wait "$rt_ns_' + actor + '"\necho $? > /output/' + actor + '.rc\n'
    launch += '/bin/busybox rmmod rt_namespace_observer\necho $? > /output/observer-close.rc\n'
    guest(work / 'native', native, a.image.resolve(), {'namespace-workload': client,
          'rt_namespace_observer.ko': observer / 'rt_namespace_observer.ko', 'manager.o': work / 'session/manager.o'}, launch, 'native', memory_mib=512, timeout_seconds=600)
    result = report(out)
    (out / 'report.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result), flush=True)


if __name__ == '__main__':
    main()
