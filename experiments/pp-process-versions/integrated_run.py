#!/usr/bin/env python3
"""Rebase RT's selected ready set and run PP inside its final BusyBox block."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import gzip
import json
from pathlib import Path
import shutil
import subprocess
import sys
import traceback

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ['work', 'out', 'image', 'vmlinux', 'baseline-image', 'manifest', 'rt-controller',
                 'rt-manager', 'scheduler-load', 'tools', 'runtime']:
        p.add_argument('--'+name, type=Path, required=True)
    p.add_argument('--prepared', action='store_true', help='reuse a manifest already rebased to this image')
    p.add_argument('--field-policy', type=Path, help='use this typed VMA-field policy as version 2')
    p.add_argument('--fork-views', action='store_true', help='exercise inherited VMA views and independent mm updates')
    p.add_argument('--shared-export', type=Path, help='add this unchanged scalar export to each compiled policy view')
    p.add_argument('--process-launch', action='store_true', help='exercise shared descriptor-table isolation and exec selection')
    p.add_argument('--process-updates', action='store_true', help='exercise serialized threaded updates and selection rollback')
    p.add_argument('--compose-views', action='store_true', help='derive process views by importing checked exports')
    p.add_argument('--private-enter', action='store_true', help='check private-mm process entry, shared-mm refusal and exec')
    p.add_argument('--evolve-views', action='store_true', help='derive from the selected view inside the process update lock')
    p.add_argument('--creation-views', action='store_true', help='serialize object construction against view update and rollback')
    p.add_argument('--resolve-views', action='store_true', help='resolve and verify component versions on request from a privileged peer')
    p.add_argument('--factory-views', action='store_true', help='install file-owned policy operations automatically during mmap')
    p.add_argument('--memory-component', action='store_true', help='exercise split/remap component versions')
    p.add_argument('--vma-types', type=Path, help='retained VMA type header (gzip) for the selected image')
    p.add_argument('--factory-only', action='store_true', help='run only the file-owned component workload')
    p.add_argument('--functional-only', action='store_true', help='omit callback timing loops')
    a = p.parse_args()
    if a.factory_only and not a.factory_views:
        p.error('--factory-only requires --factory-views')
    if a.functional_only and not a.factory_only:
        p.error('--functional-only requires --factory-only')
    if a.memory_component and not a.vma_types:
        p.error('--memory-component requires --vma-types')
    work, out = a.work.resolve(), a.out.resolve()
    work.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)

    def pack(name, body):
        (out/(name+'.gz')).write_bytes(gzip.compress(body))

    def run(label, args):
        args = list(map(str, args))
        r = subprocess.run(args, capture_output=True)
        target = out/(label+'.log.gz')
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(gzip.compress(json.dumps(dict(argv=args, rc=r.returncode)).encode()+b'\n'+r.stdout+r.stderr))
        if r.returncode:
            raise RuntimeError(label+': '+r.stderr.decode(errors='replace')[-1800:])
        return r.stdout

    try:
        names = ['integrated_run.py', 'integrated_control.cpp', 'aligned_control.cpp', 'aligned_worker.c',
                 'three_policy_callers.h', 'aligned.h', 'late_view.h', 'delegated_view.h', 'view_courier.c',
                 'abi.h', 'channels.h', 'manager_client.h', 'view_manager.h', 'view_manager.bpf.c',
                 'field_callers.h', 'field_policy.bpf.c', 'field_policy.h']
        if a.fork_views:
            if not a.field_policy:
                raise ValueError('--fork-views requires --field-policy')
            names.append('fork_callers.h')
        if a.shared_export:
            names.append('export_views.h')
        if a.process_launch:
            names += ['process_launch.cpp', 'process_launch_worker.c']
        if a.process_updates:
            names += ['process_updates.cpp', 'process_updates_worker.c']
        if a.compose_views:
            names += ['compose_control.cpp', 'process_launch_worker.c']
        if a.private_enter:
            names += ['private_enter_control.cpp', 'private_enter_exec.c', 'process_launch_worker.c']
        if a.evolve_views:
            names += ['evolve_control.cpp', 'evolve_worker.cpp']
        if a.creation_views:
            names += ['creation_control.cpp', 'creation_worker.c', 'process_updates.cpp']
        if a.resolve_views:
            names += ['resolve_control.cpp', 'resolve_worker.c', 'resolve_courier.c', 'resolve_rejected.bpf.c', 'resolver_recovery.h']
        if a.factory_views:
            names += ['factory_control.cpp', 'factory_worker.c']
        if a.memory_component:
            names += ['memory_component.bpf.c', 'factory_effects.h', 'factory_effect_layout.h',
                      'factory_effect_migration.h', 'factory_effect_schema.c', 'factory_effect_cancel.h',
                      'factory_delivery.h', 'factory_update_delivery.h', 'factory_recovery_delivery.h',
                      'factory_interruptible.h', 'factory_effect_commit.h', 'factory_effect_prefix.h']
        for name in names:
            pack(name, (HERE/name).read_bytes())
        for name in ['function_view_process.h', 'function_views.h', 'function_views.bpf.c', 'function_views_client.h']:
            pack('rt-'+name, (ROOT/'experiments/rt-live'/name).read_bytes())
        if a.process_updates or a.evolve_views or a.creation_views or a.resolve_views or a.factory_views:
            pack('rt-function_view_update.h', (ROOT/'experiments/rt-live/function_view_update.h').read_bytes())
        if a.creation_views or a.resolve_views or a.factory_views:
            pack('rt-function_view_create.h', (ROOT/'experiments/rt-live/function_view_create.h').read_bytes())
        if a.memory_component:
            pack('rt-function_view_effect.h', (ROOT/'experiments/rt-live/function_view_effect.h').read_bytes())
        if a.compose_views or a.evolve_views or a.resolve_views:
            for name in ['function_view_compose.h', 'function_view_compose.bpf.c', 'function_view_compose_client.h']:
                pack('rt-'+name, (ROOT/'experiments/rt-live'/name).read_bytes())
        if a.evolve_views:
            pack('rt-function_view_evolve_client.h', (ROOT/'experiments/rt-live/function_view_evolve_client.h').read_bytes())
        if a.resolve_views or a.factory_views:
            pack('rt-function_view_resolver.h', (ROOT/'experiments/rt-live/function_view_resolver.h').read_bytes())
        tools = work/'tools'
        tools.mkdir()
        for name in ['image-link-allocated', 'field-relocate-allocated', 'entry-abi', 'entry-points-emitted']:
            shutil.copyfile(a.tools/name, tools/name)
            (tools/name).chmod(0o755)
            pack(name, (tools/name).read_bytes())
        selected = json.loads(gzip.decompress(a.manifest.read_bytes()))
        assert all(r['status'] == 'emitted' for r in selected)
        pack('baseline.json', json.dumps(selected).encode())

        def prepare(row):
            row = dict(row)
            name = row['function']
            unit = work/'units'/name
            unit.mkdir(parents=True)
            source = Path(row['object']).with_name('component-final.bc')
            run('prepare/'+name+'/image', [tools/'image-link-allocated', source, a.baseline_image, a.vmlinux, unit/'component-final.bc'])
            run('prepare/'+name+'/fields', [tools/'field-relocate-allocated', a.baseline_image, a.vmlinux, row['fields'],
                                          unit/'fields.tsv', unit/'types.csv', '--percpu-symbols'])
            (unit/'entries').write_text(name+'\n')
            run('prepare/'+name+'/abi', [tools/'entry-abi', unit/'component-final.bc', a.vmlinux, unit/'entries', unit/'abi.json'])
            run('prepare/'+name+'/emit', ['llc-18', '-march=bpf', '-mcpu=v4', '-filetype=obj', unit/'component-final.bc', '-o', unit/'component.o'])
            sites = json.loads(run('prepare/'+name+'/sites', [tools/'entry-points-emitted', a.vmlinux, unit/'abi.json', unit/'component.o']))
            row.update(object=str(unit/'component.o'), fields=str(unit/'fields.tsv'),
                       site=next(r for r in sites['entries'] if r['function'] == name))
            row.pop('next_object', None)
            row.pop('next_fields', None)
            if row['site']['status'] != 'prepared':
                raise RuntimeError(name+': '+row['site']['status'])
            artifact = out/'artifacts'/name
            artifact.mkdir(parents=True)
            for file in ['component.o', 'component-final.bc', 'fields.tsv']:
                shutil.copyfile(unit/file, artifact/file)
            row['object'] = str(artifact/'component.o')
            row['fields'] = str(artifact/'fields.tsv')
            return row

        if a.prepared:
            prepared = []
            for row in selected:
                row = dict(row)
                source = Path(row['object']).parent
                artifact = out/'artifacts'/row['function']
                artifact.mkdir(parents=True)
                for name in ['component.o', 'component-final.bc', 'fields.tsv']:
                    shutil.copyfile(source/name, artifact/name)
                row.update(object=str(artifact/'component.o'), fields=str(artifact/'fields.tsv'))
                prepared.append(row)
        else:
            with ThreadPoolExecutor(max_workers=2) as pool:
                prepared = list(pool.map(prepare, selected))
        pack('current-functions.json', json.dumps(prepared).encode())
        print('Rebased selected RT functions', len(prepared), flush=True)
        includes = ['-I', ROOT/'kernel/include/uapi', '-I', ROOT/'kernel/tools/lib',
                    '-I', ROOT/'kernel/tools/include', '-I', '/usr/include/x86_64-linux-gnu']
        flags = ['-DPP_RT_MANAGER', '-DPP_PIPE_CHANNELS', '-DPP_LATE_VIEWS', '-DPP_DELEGATED_VIEWS', '-DPP_THREE_VIEWS']
        if a.factory_only:
            flags.append('-DPP_FACTORY_ONLY')
        if a.functional_only:
            flags.append('-DPP_FUNCTIONAL_ONLY')
        if a.field_policy:
            flags.append('-DPP_FIELD_POLICY')
        if a.fork_views:
            flags.append('-DPP_FORK_VIEWS')
        if a.shared_export:
            flags.append('-DPP_EXPORT_VIEWS')
        extra_sources = []
        if a.process_launch:
            flags.append('-DPP_PROCESS_LAUNCH')
            extra_sources.append(HERE/'process_launch.cpp')
        if a.process_updates:
            flags.append('-DPP_PROCESS_UPDATES')
            extra_sources.append(HERE/'process_updates.cpp')
        if a.compose_views:
            flags.append('-DPP_COMPOSE_VIEWS')
            extra_sources.append(HERE/'compose_control.cpp')
        if a.private_enter:
            flags.append('-DPP_PRIVATE_ENTER')
            extra_sources.append(HERE/'private_enter_control.cpp')
        if a.evolve_views:
            flags.append('-DPP_EVOLVE_VIEWS')
            extra_sources.append(HERE/'evolve_control.cpp')
        if a.creation_views:
            flags.append('-DPP_CREATION_VIEWS')
            extra_sources.append(HERE/'creation_control.cpp')
        if a.resolve_views:
            flags.append('-DPP_RESOLVE_VIEWS')
            extra_sources.append(HERE/'resolve_control.cpp')
        if a.factory_views:
            flags.append('-DPP_FACTORY_VIEWS')
            extra_sources.append(HERE/'factory_control.cpp')
        if a.memory_component:
            flags.append('-DPP_MEMORY_COMPONENT')
        run('pp-control-build', ['clang++-18', '-O2', '-static', '-std=c++17', *includes, *flags,
                                HERE/'integrated_control.cpp', HERE/'aligned_control.cpp', *extra_sources,
                                '/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a',
                                '-lelf', '-lz', '-lzstd', '-pthread', '-o', work/'pp-control'])
        run('worker-build', ['gcc', '-O2', '-static', '-pthread', *flags, HERE/'aligned_worker.c', '-o', work/'aligned-worker'])
        run('courier-build', ['gcc', '-O2', '-static', HERE/'view_courier.c', '-o', work/'view-courier'])
        run('view-manager-build', ['clang-18', '-target', 'bpf', '-mcpu=v3', '-g', '-O2', *includes,
                                   '-c', HERE/'view_manager.bpf.c', '-o', work/'pp-manager.o'])
        files = {'controller': a.rt_controller.resolve(), 'manager.o': a.rt_manager.resolve(),
                 'scheduler-load': a.scheduler_load.resolve()}
        for name in ['pp-control', 'aligned-worker', 'view-courier', 'pp-manager.o']:
            files[name] = work/name
        if a.process_launch or a.compose_views:
            run('launch-worker-build', ['gcc', '-O2', '-static', HERE/'process_launch_worker.c', '-o', work/'process-launch-worker'])
            files['process-launch-worker'] = work/'process-launch-worker'
        if a.compose_views or a.evolve_views or a.resolve_views:
            run('compose-manager-build', ['clang-18', '-target', 'bpf', '-mcpu=v3', '-g', '-O2', *includes,
                                         '-c', ROOT/'experiments/rt-live/function_view_compose.bpf.c', '-o', work/'compose-manager.o'])
            files['compose-manager.o'] = work/'compose-manager.o'
        if a.evolve_views:
            run('evolve-worker-build', ['clang++-18', '-O2', '-static', '-std=c++17', *includes,
                                       HERE/'evolve_worker.cpp',
                                       '/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a',
                                       '-lelf', '-lz', '-lzstd', '-pthread', '-o', work/'evolve-worker'])
            files['evolve-worker'] = work/'evolve-worker'
        if a.private_enter:
            run('private-exec-build', ['gcc', '-O2', '-static', HERE/'private_enter_exec.c', '-o', work/'private-enter-exec'])
            run('private-worker-build', ['gcc', '-O2', '-static', '-DPP_LAUNCH_TAG="private-exec"', HERE/'process_launch_worker.c', '-o', work/'private-policy-worker'])
            files['private-enter-exec'] = work/'private-enter-exec'
            files['private-policy-worker'] = work/'private-policy-worker'
        if a.process_updates:
            run('updates-worker-build', ['gcc', '-O2', '-static', '-pthread', HERE/'process_updates_worker.c', '-o', work/'process-updates-worker'])
            files['process-updates-worker'] = work/'process-updates-worker'
        if a.creation_views:
            run('creation-worker-build', ['gcc', '-O2', '-static', '-pthread', HERE/'creation_worker.c', '-o', work/'creation-worker'])
            files['creation-worker'] = work/'creation-worker'
        if a.resolve_views:
            run('resolve-worker-build', ['gcc', '-O2', '-static', '-pthread', HERE/'resolve_worker.c', '-o', work/'resolve-worker'])
            run('resolve-courier-build', ['gcc', '-O2', '-static', '-pthread', HERE/'resolve_courier.c', '-o', work/'resolve-courier'])
            files['resolve-courier'] = work/'resolve-courier'
            run('resolve-rejected-build', ['clang-18', '-target', 'bpf', '-mcpu=v3', '-g', '-O2', *includes,
                                          '-c', HERE/'resolve_rejected.bpf.c', '-o', work/'resolve-rejected.o'])
            files['resolve-worker'] = work/'resolve-worker'
            files['resolve-rejected.o'] = work/'resolve-rejected.o'
        if a.factory_views:
            run('factory-worker-build', ['gcc', '-O2', '-static', '-pthread',
                *(['-DPP_MEMORY_COMPONENT'] if a.memory_component else []),
                *(['-DPP_FUNCTIONAL_ONLY'] if a.functional_only else []),
                HERE/'factory_worker.c', '-o', work/'factory-worker'])
            files['factory-worker'] = work/'factory-worker'
        if a.memory_component:
            (work/'vma-types.h').write_bytes(gzip.decompress(a.vma_types.read_bytes()))
            pack('vma-types.h',(work/'vma-types.h').read_bytes())
            for label,defines in [('component-allow',[]),('component-restrict',['-DCOMPONENT_RESTRICT'])]:
                run(label+'-build',['clang-18','-target','bpf','-mcpu=v4','-O2','-g','-I',work,
                    '-I',HERE,*defines,'-c',HERE/'memory_component.bpf.c','-o',work/(label+'.o')])
                files[label+'.o']=work/(label+'.o')
        if a.shared_export:
            files['shared-export.o'] = a.shared_export.resolve()
        for name in ['deny.o', 'allow.o', 'aligned.o']:
            (work/name).write_bytes(a.field_policy.read_bytes() if name == 'aligned.o' and a.field_policy else
                                   gzip.decompress((a.runtime/(name+'.gz')).read_bytes()))
            files[name] = work/name
        for label, path in list(files.items()):
            pack(label, path.read_bytes())
        # Only the already selected, rebased ready set is loaded. No whole-image
        # compiler batch or new function admission search is performed here.
        for i, row in enumerate(prepared):
            for key, suffix in [('object', '.o'), ('fields', '.tsv')]:
                name = str(i)+suffix
                files[name] = Path(row[key])
                row[key] = '/'+name
        manifest = work/'functions.json'
        manifest.write_text(json.dumps(prepared))
        files['functions.json'] = manifest
        workload = work/'rt-workload'
        workload.write_bytes((ROOT/'experiments/rt-live/workload.sh').read_bytes())
        files['rt-workload'] = workload
        sys.path.insert(0, str(ROOT/'experiments/rt-live'))
        from component_run import guest
        for arm in ['native', 'compiled']:
            expected = 1 if arm == 'native' else len(prepared)
            wrapper = work/(arm+'-workload')
            wrapper.write_text('#!/bin/busybox sh\nset -e\n/bin/busybox sh /rt-workload\n'
                               f'if [ ! -e /tmp/pp-once ] && [ "$(cat /tmp/rt-active)" = {expected} ]; then\n'
                               ' touch /tmp/pp-once\n mkdir /file-store\n mount -t ramfs ramfs /file-store\n'
                               f' PP_SHARED_COUNT={len(prepared)} /pp-control {arm} > /output/aligned.csv 2> /output/pp-control.log\n'
                               ' echo $? > /output/aligned.rc\nfi\n')
            files['workload'] = wrapper
            launch = ('/bin/busybox --install -s /bin\nmkdir -p /tmp\n'
                      f'RT_CPU_HOTPLUG=1 /bin/busybox taskset -c 0 /controller /functions.json /manager.o {arm} > /output/controller.log 2>&1\n'
                      'echo $? > /output/controller.rc\n')
            pack(arm+'-workload.sh', wrapper.read_bytes())
            pack(arm+'-launch.sh', launch.encode())
            guest(work/'guests', out, a.image.resolve(), files, launch, arm, retire_staging=True)
            summary = json.loads(gzip.decompress((out/arm/'summary.json.gz').read_bytes()))
            required = len(prepared) if arm == 'compiled' else 0
            if summary['linked_in_place'] != required or summary['load_failures']:
                raise RuntimeError(f"{arm}: linked {summary['linked_in_place']}/{required}; "
                                   f"load_failures={summary['load_failures']}")
            for name in ['controller.rc', 'aligned.rc']:
                rc = gzip.decompress((out/arm/(name+'.gz')).read_bytes()).strip()
                if rc != b'0':
                    raise RuntimeError(arm+' '+name+' '+repr(rc))
            print(arm+' integrated KVM passed', flush=True)
        pack('inputs.json', json.dumps(vars(a), default=str, indent=2).encode())
    except BaseException:
        pack('failure.log', traceback.format_exc().encode())
        raise


if __name__ == '__main__':
    main()
