#!/usr/bin/env python3
"""One small native-carrier/stock-verifier KVM control, never an image batch."""
import argparse
import gzip
import importlib.util
import io
import json
import re
import shutil
import subprocess
import tarfile
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / 'tools/jobs/__init__.py').is_file())
spec = importlib.util.spec_from_file_location(
    'px3_guest', HERE / '../koperation-instructions/run.py')
guest = importlib.util.module_from_spec(spec)
spec.loader.exec_module(guest)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--kernel', type=Path, default=ROOT / '.build/kvm-test-kernel-x86_64')
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    commands = []
    with tempfile.TemporaryDirectory(prefix='build-', dir=out) as scratch:
        work = Path(scratch)
        module = work / 'module'
        module.mkdir()

        def run(argv):
            commands.append(list(map(str, argv)))
            (out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
            result = subprocess.run(commands[-1], capture_output=True, timeout=150)
            with gzip.open(out / 'build.log.gz', 'ab') as log:
                log.write(result.stdout + result.stderr)
            result.check_returncode()

        for name in ('probe.c', 'abi.h', 'Makefile'):
            shutil.copy2(HERE / name, module / name)
        run(['make', '-s', '-C', ROOT / 'kernel', 'O=' + str(args.kernel.resolve()),
             'M=' + str(module), '-j2', 'modules'])
        files = {'probe.ko': module / 'probe.ko'}
        for name, macro in [('bare', ''), ('irq_pair', 'IRQ_PAIR'), ('rcu_pair', 'RCU_PAIR'),
                            ('irq_forged', 'IRQ_FORGED'), ('irq_leak', 'IRQ_LEAK'),
                            ('rcu_unlock', 'RCU_UNLOCK'), ('rcu_leak', 'RCU_LEAK')]:
            obj = work / (name + '.o')
            run(['clang-18', '-O2', '-g', '-target', 'bpf', '-mcpu=v3',
                 '-I/usr/include/x86_64-linux-gnu', '-I' + str(ROOT / 'kernel/tools/lib'),
                 *(['-D' + macro] if macro else []), '-c', HERE / 'component.c', '-o', obj])
            run(['llvm-objdump-18', '-d', obj])
            files[name + '.o'] = obj
        executable = work / 'control'
        run(['clang++-18', '-O2', '-Wall', '-Wextra', '-Werror', '-static',
             '-I' + str(ROOT / 'kernel/tools/lib'), '-I' + str(ROOT / 'kernel/tools/include'),
             HERE / 'control.cpp',
             '/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a',
             '-lelf', '-lz', '-lzstd', '-o', executable])
        files['control'] = executable
        run(['clang-18', '--version'])
        run(['g++', '--version'])
        text = guest.linux_guest(out, args.kernel.resolve() / 'arch/x86/boot/bzImage',
                                files, '/bin/busybox dmesg -n 1\n'
                                '/bin/busybox insmod /probe.ko && /control')
        archive = gzip.decompress((out / 'guest-logs.tar.gz').read_bytes())
        with tarfile.open(fileobj=io.BytesIO(archive)) as logs:
            diagnostics = {member.name: logs.extractfile(member).read().decode()
                           for member in logs if member.isfile()}
        # Rejecting for the intended scope error matters more than errno alone.
        for name, diagnostic in {
            'irq_forged': 'expected an initialized irq flag',
            'irq_leak': 'BPF_EXIT instruction in main prog cannot be used inside bpf_local_irq_save-ed region',
            'rcu_unlock': 'unmatched rcu read unlock',
            'rcu_leak': 'BPF_EXIT instruction in main prog cannot be used inside bpf_rcu_read_lock-ed region',
        }.items():
            if diagnostic not in diagnostics[name + '.log']:
                raise RuntimeError('inspect negative verifier log: ' + name)
        done = re.search(r'PX3_INHERITED_DONE calls=(\d+) failures=(\d+)', text)
        if not done or done.groups() != ('36864', '0'):
            raise RuntimeError('runtime state-preservation check did not pass')
        records = [dict(re.findall(r'(\w+)=([\w.-]+)', line))
                   for line in text.splitlines() if 'PX3_INHERITED_' in line]
        (out / 'summary.json').write_text(json.dumps({
            'calls': int(done[1]), 'failures': int(done[2]), 'records': records,
            'scope': 'non-sleepable socket-filter type; native task and hard-timer carriers'
        }, indent=2) + '\n')


if __name__ == '__main__':
    main()
