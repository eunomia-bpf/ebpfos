#!/usr/bin/env python3
"""Run matched native/compiled real-entry timings and complete OS workloads."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import shlex
import subprocess
import sys
import tarfile
import zipfile

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT/'experiments/rt-live'))
from runtime.link.pipeline import guest, packed
from entry_build import sdk_includes


def main():
    p = argparse.ArgumentParser(__doc__)
    for key in ['manifest', 'work', 'out', 'image', 'sdk', 'compiler', 'libbpf']:
        p.add_argument('--'+key, type=Path, required=True)
    p.add_argument('--select', help='comma-separated pilot cut; omitted for the complete frozen selection')
    p.add_argument('--rounds', type=int, default=5)
    p.add_argument('--repeat', type=int, default=2)
    p.add_argument('--fixed-addresses', action='store_true', help='disable ASLR in workload children equally in both arms')
    p.add_argument('--argument-role-tool', type=Path, help='derive observation classes from original and prepared IR; native entries only')
    p.add_argument('--domain', choices=['native-entry', 'task'], default='native-entry')
    p.add_argument('--only-job', choices=['files','pipes','processes','memory','syscalls','devices','perf','controls','serial-controls','serio','witnesses','percpu','timers','jit','faultreads','jitpack','balance','signals'])
    p.add_argument('--extra-job', action='append', default=[], choices=['controls','serial-controls','serio','witnesses','percpu','timers','faultreads','jitpack','admission','signals','tmpfs','taskcalls','input-listings','atime'], help='append a focused job; repeat for separate windows')
    p.add_argument('--arm', action='append', choices=['native-plain', 'compiled-plain', 'native-observed', 'compiled-observed'])
    a = p.parse_args()
    if a.argument_role_tool and a.domain != 'native-entry':
        p.error('original-formal roles do not describe task-frame syscall words')
    for name, value in vars(a).items():
        if isinstance(value, Path): setattr(a, name, value.resolve())
    if (a.out/'inputs.zip').exists():
        raise ValueError('retain the consumed inputs and executed attempts; use a fresh output directory')
    a.work.mkdir(parents=True, exist_ok=True)
    a.out.mkdir(parents=True, exist_ok=True)
    commands = []

    def run(label, argv):
        argv = list(map(str, argv))
        result = subprocess.run(argv, capture_output=True)
        commands.append(dict(label=label, argv=argv, rc=result.returncode))
        packed(a.out/(label+'.log.gz'), json.dumps(commands[-1]).encode()+b'\n'+result.stdout+result.stderr)
        packed(a.out/'build-commands.json.gz', json.dumps(commands, indent=2).encode())
        result.check_returncode()
        return result.stdout

    data = a.manifest.read_bytes()
    rows = json.loads(gzip.decompress(data) if a.manifest.suffix == '.gz' else data)
    if a.select:
        selected = set(a.select.split(','))
        rows = [r for r in rows if r['function'] in selected]
        if {r['function'] for r in rows} != selected: raise ValueError('pilot name absent from actual inputs')
    files = {}
    inputs = []
    for index, original in enumerate(rows):
        row = dict(original)
        if row.get('status') == 'emitted':
            if a.argument_role_tool:
                original_ir = Path(row['source_ir'])
                entry_ir = Path(row['object']).with_name('component-final.bc')
                row['argument_roles'] = json.loads(run('argument-roles-'+str(index),
                    [a.argument_role_tool, original_ir, entry_ir, row['function']]))
            for key, suffix in [('object', '.o'), ('fields', '.tsv')]:
                name = f'function-{index}'+suffix
                files[name] = Path(row[key])
                row[key] = '/'+name
        inputs.append(row)
    (a.work/'functions.json').write_text(json.dumps(inputs))
    files['functions.json'] = a.work/'functions.json'
    includes = sdk_includes(a.sdk, a.work, run)
    defines = ['-DRT_ENTRY_CAPACITY='+str(max(1, len(inputs))), '-DRT_INDEPENDENT_OBJECTS']
    if a.domain == 'task': defines.append('-DRT_TASK_EXPORTS='+str(max(1, len(inputs))))
    controller_source = HERE/('scale_task_controller.cpp' if a.domain == 'task' else 'scale_controller.cpp')
    llvm = shlex.split(subprocess.check_output(['llvm-config-18', '--link-static', '--ldflags', '--system-libs', '--libs', 'support'], text=True))
    run('controller-build', ['clang++-18', '-static', '-O2', '-std=c++17', *defines, *includes,
        '-I/usr/lib/llvm-18/include', '-MD', '-MF', a.work/'controller.d', controller_source,
        a.compiler/'field_authority.o', a.compiler/'field_authority_load.o', a.libbpf,
        *llvm, '-lelf', '-lz', '-lzstd', '-o', a.work/'controller'])
    files['controller'] = a.work/'controller'
    clients = [('scale-workload', HERE/'scale_workload.cpp'),
               ('scheduler-load', ROOT/'experiments/rt-live/scheduler_load.c')]
    if 'admission' in a.extra_job:
        clients.append(('bpf-admission', ROOT/'experiments/rt-live/workloads/bpf-admission.c'))
    if a.domain == 'task' or 'taskcalls' in a.extra_job:
        clients.append(('scale-task-calls', HERE/'scale_task_calls.cpp'))
    for label, source in clients:
        driver = 'clang++-18' if source.suffix == '.cpp' else 'gcc'
        headers = ['-I'+str(ROOT/'kernel/tools/include/uapi')] if label == 'bpf-admission' else []
        run(label+'-build', [driver, '-static', '-O2', *headers, source, '-o', a.work/label])
        files[label] = a.work/label
    for label, source in [('manager', ROOT/'experiments/rt-live'/('task_views.bpf.c' if a.domain == 'task' else 'function_entries.bpf.c')),
                          ('observer', HERE/'scale_observe.bpf.c')]:
        run(label+'-build', ['clang-18', '-target', 'bpf', '-mcpu=v3', '-O2', '-g', *defines,
            *includes, '-I/usr/include/x86_64-linux-gnu', '-c', source, '-o', a.work/(label+'.o')])
        files[label+'.o'] = a.work/(label+'.o')
    files['workload'] = ROOT/'experiments/rt-live/workload.sh'
    dependencies = shlex.split((a.work/'controller.d').read_text().replace('\\\n', ' ').split(':', 1)[1])
    sources = {Path(v).resolve() for v in dependencies if v.startswith(str(ROOT))}
    sources.update(HERE/name for name in ['scale_run.py', 'scale_observe.bpf.c', 'scale_observe.h', 'scale_workload.cpp'])
    if a.argument_role_tool:
        sources.add(HERE/'scale_argument_roles.cpp')
        packed(a.out/'argument-role-tool.gz', a.argument_role_tool.read_bytes())
    if a.domain == 'task': sources.add(HERE/'scale_task_calls.cpp')
    sources.update([ROOT/'runtime/link/pipeline.py', *sorted((ROOT/'tools/kvm_guest').glob('*.py')), ROOT/'tools/kvm_guest/export.c', files['workload'], ROOT/'experiments/rt-live/scheduler_load.c'])
    sources.update(source for _, source in clients)
    with tarfile.open(a.out/'source.tar.gz', 'w:gz') as archive:
        for source in sorted(sources): archive.add(source, arcname=source.relative_to(ROOT), recursive=False)
    with zipfile.ZipFile(a.out/'inputs.zip', 'w', zipfile.ZIP_DEFLATED) as archive:
        for name, path in files.items(): archive.write(path, name)
    packed(a.out/'inputs.json.gz', json.dumps([dict(guest=name, path=str(path), bytes=path.stat().st_size,
        sha256=hashlib.sha256(path.read_bytes()).hexdigest()) for name, path in files.items()], indent=2).encode())
    packed(a.out/'method.json.gz', json.dumps(dict(argv=sys.argv, functions=len(rows), domain=a.domain,
        clock='CLOCK_MONOTONIC / bpf_ktime_get_ns; actual TSC clocksource checked by shared KVM transport',
        input_classes=('first five x86-64 syscall words read from actual BTF pt_regs offsets; fixture mapping and bytes checked separately' if a.domain == 'task' else
                       ('up to five actual argument register words; unused in both IRs ignored; memory/NULL-only pointers use NULL state; numerical or unresolved addresses retain full words; pointer contents not equated' if a.argument_role_tool else
                        'actual image pt_regs first five x86-64 syscall words when present; otherwise exact first five scalar or compiler address words; other pointers normalized to NULL/non-NULL; remaining pointer contents not equated')),
        samples_per_cpu_window=128, sampling=('every task entry, then uniform completed-call reservoir' if a.domain == 'task' else
                                             'per-function manifest period (default eight), then uniform completed-call reservoir'),
        no_return='no completed span; remains in coverage and end-to-end timing',
        ordinary='separate boots with all call probes absent', image=str(a.image)), indent=2).encode())
    arms = a.arm or ['native-plain', 'compiled-plain', 'native-observed', 'compiled-observed']
    for repeat in range(a.repeat):
        for arm in arms if repeat % 2 == 0 else list(reversed(arms)):
            mode, observation = arm.split('-')
            out = a.out/f'repeat-{repeat:02d}'
            if (out/arm/'summary.json.gz').is_file(): raise ValueError('refuse overwriting an executed guest: '+str(out/arm))
            launch = ('/bin/busybox --install -s /bin\nmkdir -p /tmp /dev/pts\n/bin/busybox mount -t devpts devpts /dev/pts\n'
                f'SCALE_ROUNDS={a.rounds} '+('SCALE_FIXED_ADDRESSES=1 ' if a.fixed_addresses else '')+
                (f'SCALE_ONLY_JOB={a.only_job} ' if a.only_job else '')+
                (f'SCALE_EXTRA_JOB={",".join(a.extra_job)} ' if a.extra_job else '')+f'/bin/busybox taskset -c 0 /controller {mode} {observation}'
                ' > /output/controller.log 2>&1\necho $? > /output/controller.rc\n')
            packed(out/(arm+'-launch.sh.gz'), launch.encode())
            guest(a.work/f'repeat-{repeat:02d}', out, a.image, files, launch, arm,
                  memory_mib=4096, timeout_seconds=900, retire_staging=True)
            rc = int(gzip.decompress((out/arm/'controller.rc.gz').read_bytes()))
            summary_path = out/arm/'summary.json.gz'
            if not summary_path.is_file():
                raise RuntimeError(f'controller exited {rc} before its workload summary; retain {out/arm}')
            summary = json.loads(gzip.decompress(summary_path.read_bytes()))
            print(json.dumps(dict(repeat=repeat, arm=arm, rc=rc, **summary)), flush=True)
            if rc or summary['errors']: raise RuntimeError('retain failed '+arm+' guest')


if __name__ == '__main__':
    main()
