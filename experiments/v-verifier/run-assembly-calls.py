#!/usr/bin/env python3
"""KVM compiler-fixture comparison; adds no Linux source coverage."""
import argparse
import base64
import gzip
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
from kvm_guest import GuestProcess
HERE = Path(__file__).resolve().parent
PLAN = ROOT / 'tools/componentizer/plan'


def main():
    parser = argparse.ArgumentParser(__doc__)
    for name in ('canonical', 'image', 'lifter', 'abi-plugin', 'closure-tool', 'out', 'build'):
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--source-df-caller', action='store_true')
    args = parser.parse_args()
    canonical, image, lifter, abi, selector, out, build = (
        getattr(args, name).resolve() for name in
        ('canonical', 'image', 'lifter', 'abi_plugin', 'closure_tool', 'out', 'build'))
    out.mkdir(parents=True, exist_ok=True)
    build.mkdir(parents=True, exist_ok=True)
    commands = []

    def record():
        (out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')

    def command(label, argv):
        argv = list(map(str, argv))
        entry = {'label': label, 'argv': argv}
        commands.append(entry)
        record()
        with (out / (label + '.log')).open('w') as log:
            result = subprocess.run(argv, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT)
        entry['returncode'] = result.returncode
        record()
        if result.returncode:
            raise subprocess.CalledProcessError(result.returncode, argv)

    command('assemble', ['llvm-mc-18', '-triple=x86_64-pc-linux-gnu', '-filetype=obj',
        PLAN / 'fixtures/asm_calls.S', '-o', build / 'calls.o'])
    command('effect-ir', ['clang-18', '-O2', '-g', '-fPIC', '-emit-llvm', '-c',
        PLAN / 'fixtures/asm_call_effect.c', '-o', build / 'effect.bc'])
    caller_flags = ['-DASM_DIRECTION_CALLER', '-fno-omit-frame-pointer', '-mno-red-zone'] if args.source_df_caller else []
    command('driver-ir', ['clang-18', '-O2', '-g', '-fPIC', *caller_flags, '-emit-llvm', '-c',
        HERE / 'assembly_call_driver.c', '-o', build / 'driver.bc'])
    command('source-link', ['llvm-link-18', build / 'effect.bc', build / 'driver.bc',
        '-o', build / 'source.bc'])
    (out / 'symbols.txt').write_text('saved_call\nsaved_stack_call\n')
    command('lift-calls', [lifter, build / 'source.bc', build / 'calls.o', out / 'symbols.txt',
        build / 'lifted.bc', out / 'lifting.json', '--no-inline'])
    command('optimize', ['opt-18', '-load-pass-plugin', abi,
        '-passes=default<O2>,ebpfos-abi-debug,verify', build / 'lifted.bc', '-o', build / 'final.bc'])
    command('audit-closure', [selector, '--input', build / 'final.bc', '--root',
        'assembly_call_driver', '--out', build / 'audit.bc', '--graph', out / 'closure.tsv'])
    command('emit-bpf', ['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj',
        build / 'final.bc', '-o', build / 'closure.o'])
    command('bpf-disassembly', ['llvm-objdump-18', '-dr', build / 'closure.o'])
    command('native', ['clang-18', '-O2', '-static', '-DNATIVE_ORACLE', *caller_flags,
        HERE / 'assembly_call_driver.c', PLAN / 'fixtures/asm_call_effect.c',
        build / 'calls.o', '-o', build / 'oracle'])
    library = canonical / 'libbpf-current-cc0b.a'
    command('loader', ['cc', '-O2', '-static', '-I', ROOT / 'kernel/tools/lib',
        '-I', ROOT / 'kernel/tools/include', HERE / 'list_closure_runner.c', library,
        '-lelf', '-lz', '-lzstd', '-o', build / 'runner'])
    command('compiler', ['clang-18', '--version'])
    command('repository-revision', ['git', 'rev-parse', 'HEAD'])
    for name in ('calls.o', 'effect.bc', 'source.bc', 'lifted.bc', 'final.bc', 'closure.o', 'oracle', 'runner'):
        shutil.copy2(build / name, out / name)
    for path in (Path(__file__), HERE / 'assembly_call_driver.c', HERE / 'list_closure_runner.c',
                 PLAN / 'asm_file_lift.cpp', PLAN / 'asm_function_lifter.h', PLAN / 'asm_vector_state.h',
                 *([PLAN / 'asm_direction_flag.h'] if args.source_df_caller else []),
                 PLAN / 'fixtures/asm_calls.S', PLAN / 'fixtures/asm_call_effect.c'):
        shutil.copy2(path, out / path.name)
    (out / 'identities.json').write_text(json.dumps({str(path): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in (image, lifter, abi, selector, library, build / 'closure.o',
                     ROOT / 'kernel/kernel/bpf/verifier.c')}, indent=2) + '\n')

    def guest(mode):
        fs = build / ('rootfs-' + mode)
        for directory in ('bin', 'dev', 'proc', 'sys'):
            (fs / directory).mkdir(parents=True, exist_ok=True)
        shutil.copy2('/bin/busybox', fs / 'bin/busybox')
        shutil.copy2(build / ('oracle' if mode == 'native' else 'runner'), fs / 'run')
        if mode == 'bpf':
            shutil.copy2(build / 'closure.o', fs / 'closure.o')
        invocation = '/run' if mode == 'native' else '/run assembly_call_driver 1024 1024 --state'
        (fs / 'init').write_text('''#!/bin/busybox sh
/bin/busybox mount -t devtmpfs devtmpfs /dev
/bin/busybox mount -t proc proc /proc
/bin/busybox mount -t sysfs sysfs /sys
/bin/busybox uname -a
echo V_CPUS=$(/bin/busybox nproc)
''' + invocation + '''
status=$?
if [ -f /verifier.log ]; then
  echo VERIFIER_GZIP_BASE64_BEGIN
  /bin/busybox gzip -c /verifier.log | /bin/busybox base64
  echo VERIFIER_GZIP_BASE64_END
fi
echo V_CLOSURE_RC=$status
/bin/busybox sync
/bin/busybox sleep 1
/bin/busybox poweroff -f
''')
        (fs / 'init').chmod(0o755)
        with (build / (mode + '-initramfs.gz')).open('wb') as archive:
            listing = subprocess.check_output(['find', '.', '-print0'], cwd=fs)
            packed = subprocess.run(['cpio', '--null', '-o', '-H', 'newc', '--quiet'],
                cwd=fs, input=listing, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True)
            subprocess.run(['gzip', '-1'], input=packed.stdout, stdout=archive, check=True)
        argv = list(map(str, ['qemu-system-x86_64', '-enable-kvm', '-cpu', 'host', '-smp', '4', '-m', '1024',
            '-kernel', image, '-initrd', build / (mode + '-initramfs.gz'),
            '-append', 'console=ttyS0 loglevel=3 panic=-1 kunit.enable=0 init=/init', '-nographic', '-no-reboot']))
        entry = {'label': mode + '-kvm', 'argv': argv}
        commands.append(entry)
        record()
        log_path = out / (mode + '-kvm.log')
        completed = False
        with log_path.open('w') as log:
            process = GuestProcess(argv, timeout=180, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT)
            deadline = time.monotonic() + 180
            try:
                while process.poll() is None and time.monotonic() < deadline:
                    if 'V_CLOSURE_RC=' in log_path.read_text():
                        completed = True
                        break
                    time.sleep(0.2)
            finally:
                process.shutdown()
        output = log_path.read_text()
        completed = 'V_CLOSURE_RC=' in output
        entry.update({'returncode': process.returncode,
                      'host_stopped_after_marker': completed and process.host_reclaimed,
                      'host_reclaimed': process.host_reclaimed})
        record()
        if mode == 'bpf' and 'VERIFIER_GZIP_BASE64_BEGIN' in output:
            encoded = output.split('VERIFIER_GZIP_BASE64_BEGIN', 1)[1].split('VERIFIER_GZIP_BASE64_END', 1)[0]
            (out / 'stock-verifier.log').write_bytes(gzip.decompress(base64.b64decode(encoded)))
        if not completed or 'V_CPUS=4' not in output or 'V_CLOSURE_RC=0' not in output:
            raise RuntimeError(mode + ' guest did not complete successfully')
        return [line.strip() for line in output.splitlines() if line.startswith(('CASE ', 'STATE '))]

    native, bpf = guest('native'), guest('bpf')
    spec = importlib.util.spec_from_file_location('closure_runs', HERE / 'run-list-closures.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    _, summary = module.compare_runs(native, bpf, ['saved_call', 'saved_stack_call'],
        [1024, 1024], require_state=True, case_groups=[0, 1])
    summary.update({'compiler_fixture_only': True, 'new_linux_admitted_functions': 0,
                    'rcu_read_side_completed': False, 'user_transfer_completed': False,
                    'source_direction_flag_caller': args.source_df_caller})
    (out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary, indent=2))


if __name__ == '__main__':
    main()
