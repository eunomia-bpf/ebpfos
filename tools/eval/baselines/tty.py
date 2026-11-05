"""Matched native, upstream livepatch and ftrace trampoline TTY workloads."""
import argparse
import csv
import gzip
import io
import json
import os
from pathlib import Path
import statistics
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from functools import partial
from tools.common import run_logged
from tools.kvm_guest import guest


def packed(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(gzip.compress(value if isinstance(value, bytes) else json.dumps(value).encode()))


def run(args):
    work, raw = args.work.resolve(), args.out.resolve()
    work.mkdir(parents=True, exist_ok=True)
    raw.mkdir(parents=True, exist_ok=True)
    image = args.image_build.resolve()
    source = image.parent / 'source'
    legacy = ROOT / 'experiments/eval/livepatch-tty-20261024'
    def command(label, argv):
        argv = list(map(str, argv))
        result = subprocess.run(argv, cwd=ROOT, capture_output=True,
            env=dict(os.environ, PATH=str(args.pahole.parent) + os.pathsep + os.environ['PATH']))
        packed(raw / (label + '-command.json.gz'), dict(argv=argv, returncode=result.returncode))
        packed(raw / (label + '.log.gz'), result.stdout + result.stderr)
        result.check_returncode()
    command = partial(run_logged, rc_key='returncode', label_key=None, record_compressed=True, indent=None)
    modules = work / 'modules'
    command([sys.executable, legacy / 'modules.py', '--work', modules, '--image', image, '--out', raw / 'modules'], raw / ('livepatch-build' + '.log.gz'), record=raw / ('livepatch-build' + '-command.json.gz'), label='livepatch-build', cwd=ROOT, env=dict(os.environ, PATH=str(args.pahole.parent) + os.pathsep + os.environ['PATH']))
    for name in ['tty_trampoline.c']:
        data = Path(__file__).with_name(name).read_bytes()
        (modules / name).write_bytes(data)
        packed(raw / (name + '.gz'), data)
    with (modules / 'Makefile').open('a') as stream:
        stream.write('obj-m += tty_trampoline.o\n')
    command(['make', '-C', image, 'LLVM=-18', 'LLVM_IAS=1', 'M=' + str(modules), '-j2', 'modules'], raw / ('trampoline-build' + '.log.gz'), record=raw / ('trampoline-build' + '-command.json.gz'), label='trampoline-build', cwd=ROOT, env=dict(os.environ, PATH=str(args.pahole.parent) + os.pathsep + os.environ['PATH']))
    control = (legacy / 'control.cpp').read_text()
    # Reuse its job clock and module syscalls, without livepatch transition
    # polling for a trampoline whose registration completes in finit_module.
    marker = '    bool install=!std::strcmp(argv[1],"install");'
    addition = '''    if(!std::strcmp(argv[1],"load-trampoline")) {
        int fd=open(argv[2],O_RDONLY|O_CLOEXEC);if(fd<0)return 2;
        auto begin=now();int ret=syscall(SYS_finit_module,fd,"",0);
        int error=ret<0?errno:0;auto end=now();close(fd);
        std::printf("operation,patch,syscall_ns,errno\\nload-trampoline,%s,%llu,%d\\n",
            argv[3],(unsigned long long)(end-begin),error);
        return error?1:0;
    }
'''
    assert control.count(marker) == 1
    control = control.replace(marker, addition + marker)
    (work / 'control.cpp').write_text(control)
    packed(raw / 'control.cpp.gz', control.encode())
    for name, path in [('control', work / 'control.cpp'), ('probe', legacy / 'probe.cpp')]:
        command(['clang++-18', '-O2', '-Wall', '-Wextra', '-Werror', '-static', path, '-o', work / name], raw / (name + '-build' + '.log.gz'), record=raw / (name + '-build' + '-command.json.gz'), label=name + '-build', cwd=ROOT, env=dict(os.environ, PATH=str(args.pahole.parent) + os.pathsep + os.environ['PATH']))
    packed(raw / 'probe.cpp.gz', (legacy / 'probe.cpp').read_bytes())
    packed(raw / 'probe-included.cpp.gz', (legacy.parent / 'stable-tty-process-20261024/probe.cpp').read_bytes())
    files = {'control': work / 'control', 'probe': work / 'probe',
             'fixed.ko': modules / 'wk_tty_fixed.ko', 'trampoline.ko': modules / 'tty_trampoline.ko'}
    steps = []
    for cycle in range(args.cycles):
        order = ['native', 'livepatch', 'trampoline']
        order = order[cycle % 3:] + order[:cycle % 3]
        for arm in order:
            label = f'c{cycle:02d}-{arm}'
            if arm == 'livepatch':
                steps.append(f'/control install /fixed.ko wk_tty_fixed > /output/{label}-install.csv || exit 1')
            elif arm == 'trampoline':
                steps.append(f'/control load-trampoline /trampoline.ko tty_trampoline > /output/{label}-install.csv || exit 1')
            for phase, count in [('warm', 4), ('measure', args.repeats)]:
                for group in ['old', 'fixed']:
                    target = f'{label}-{phase}-{group}'
                    steps += ['/bin/busybox touch /output/start',
                              f'/control job /output/{target}-job.csv /probe {group} {count} > /output/{target}.csv || exit 1']
            if arm == 'livepatch':
                steps += [f'/control disable unused wk_tty_fixed > /output/{label}-disable.csv || exit 1',
                          f'/control unload unused wk_tty_fixed > /output/{label}-unload.csv || exit 1']
            elif arm == 'trampoline':
                steps.append(f'/control unload unused tty_trampoline > /output/{label}-unload.csv || exit 1')
    steps.append('echo 0 > /output/launch.rc')
    launch = '\n'.join(steps) + '\n'
    packed(raw / 'launch.sh.gz', launch.encode())
    packed(raw / 'protocol.json.gz', dict(cycles=args.cycles, repeats=args.repeats,
        order='rotate native/livepatch/trampoline by cycle; sequential independent process groups',
        workload='original nine TTY cases, two ioctls per repetition; warmup excluded',
        timing='whole worker wait4 CPU and wall include process startup and validation',
        switch='module syscall duration; livepatch also records observed transition completion',
        scope='global comparison; no per-process binding or individual-call price'))
    guest(work, raw, image / 'arch/x86/boot/bzImage', files, launch, 'tty',
          memory_mib=4096, timeout_seconds=300, retire_staging=True)
    code = int(gzip.decompress((raw / 'tty/launch.rc.gz').read_bytes()))
    packed(raw / 'exit.json.gz', dict(returncode=code))
    if code:
        raise RuntimeError('TTY baseline guest workload failed; retained raw')
    report(args)


def report(args):
    raw, out = args.out.resolve(), args.report.resolve()
    out.mkdir(parents=True, exist_ok=True)
    rows, jobs = [], {}
    for path in sorted((raw / 'tty').glob('*.csv.gz')):
        name = path.name.removesuffix('.csv.gz')
        records = list(csv.DictReader(io.StringIO(gzip.decompress(path.read_bytes()).decode())))
        for record in records:
            if 'mismatches' in record:
                if int(record['mismatches']) or int(record['syscall_errors']):
                    raise RuntimeError('TTY behaviour mismatch: ' + str(path))
                rows.append(dict(kind='correctness', cycle=name[:3], arm=name.split('-')[1],
                    metric='mismatches', value=record['mismatches'], source=str(path.relative_to(ROOT))))
            elif 'child_pid' in record:
                if int(record['wait_status']):
                    raise RuntimeError('TTY child failed: ' + str(path))
                if '-measure-' in name:
                    key = (name[:3], name.split('-')[1])
                    jobs[key] = jobs.get(key, 0) + int(record['cpu_ns'])
                for metric in ['cpu_ns', 'wall_ns']:
                    rows.append(dict(kind='job', cycle=name[:3], arm=name.split('-')[1],
                        metric=metric, value=record[metric], source=str(path.relative_to(ROOT))))
            else:
                if int(record['errno']):
                    raise RuntimeError('TTY module operation failed: ' + str(path))
                for metric in ['syscall_ns', 'completion_ns']:
                    if metric in record:
                        rows.append(dict(kind='switch', cycle=name[:3], arm=name.split('-')[1],
                            metric=record['operation'] + '_' + metric, value=record[metric], source=str(path.relative_to(ROOT))))
    ratios = {}
    for arm in ['livepatch', 'trampoline']:
        values = []
        for cycle in range(args.cycles):
            key = f'c{cycle:02d}'
            value = jobs[key, arm] / jobs[key, 'native']
            values.append(value)
            rows.append(dict(kind='paired_cycle', cycle=key, arm=arm,
                metric='worker_CPU_ratio', value=value, source=str(raw.relative_to(ROOT))))
        ratios[arm] = statistics.median(values)
        rows.append(dict(kind='summary', cycle='', arm=arm,
            metric='worker_CPU_ratio_median', value=ratios[arm], source=str(raw.relative_to(ROOT))))
    with (out / 'results.csv').open('w') as stream:
        writer = csv.DictWriter(stream, fieldnames=['kind', 'cycle', 'arm', 'metric', 'value', 'source'], lineterminator='\n')
        writer.writeheader(); writer.writerows(rows)
    (out / 'config.json').write_text(json.dumps(dict(image_build=str(args.image_build),
        cycles=args.cycles, repeats=args.repeats, raw=str(raw.relative_to(ROOT))), indent=2) + '\n')
    (out / 'analysis.md').write_text(f'One real KVM guest compares native Linux, upstream livepatch and an ftrace IP-redirection trampoline using the same unchanged TTY source and the same nine ioctl cases. Across {args.cycles} rotating cycles, median paired whole-worker CPU ratios are {ratios["livepatch"]:.4f} for livepatch and {ratios["trampoline"]:.4f} for the trampoline; these include startup and validation, and do not measure individual-call overhead. All recorded TTY cases and module operations pass, with restoration between arms. Livepatch transition completion and both module syscall durations remain separate in the table. This is a global baseline; no per-process result, matched eBPF comparison or confidence interval is claimed. Raw `{raw.relative_to(ROOT)}/`; [CSV](results.csv).\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for flag in ['work', 'out', 'report']:
        parser.add_argument('--' + flag, type=Path, required=True)
    parser.add_argument('--image-build', type=Path, default=ROOT / '.build/wk-link-image/image')
    parser.add_argument('--cycles', type=int, default=9)
    parser.add_argument('--repeats', type=int, default=128)
    parser.add_argument('--pahole', type=Path, default=Path('/workspaces/canonical/20261006-2d3e88d9f/native-encoder/pahole'))
    args = parser.parse_args()
    run(args)
