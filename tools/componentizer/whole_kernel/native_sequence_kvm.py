"""Focused native/BPF comparison of one shared C inline-assembly fixture."""
import argparse
import csv
from datetime import datetime, timezone
import gzip
from pathlib import Path
import shlex
import shutil
import subprocess
import tempfile

from tools.aot.elf import ELF
from tools.aot.frames import frames
from tools.kvm_guest import guest

ROOT = Path(__file__).resolve().parents[3]


def build(compiler, kernel_build, output, work):
    output.mkdir(parents=True, exist_ok=True)
    work.mkdir(parents=True, exist_ok=True)
    fixture = ROOT / 'runtime/tests/fixtures'
    flags = shlex.split(subprocess.check_output(
        ['llvm-config-18', '--cxxflags', '--ldflags', '--libs', 'core',
         'irreader', 'bitwriter', '--system-libs'], text=True))
    adapter = work / 'retarget'
    subprocess.run(['clang++-18', *flags, '-O0', '-std=c++17',
                    fixture / 'inlineasm_retarget.cpp', '-o', adapter], check=True)
    source, lowered = output / 'native.bc', output / 'bpf.bc'
    subprocess.run(['clang-18', '-x', 'c', '-O2', '-g', '-fno-stack-protector', '-fno-omit-frame-pointer',
                    '-fno-asynchronous-unwind-tables', '-emit-llvm', '-c',
                    fixture / 'inlineasm_cases.h', '-o', source], check=True)
    subprocess.run([adapter, source, lowered], check=True)
    obj = output / 'compiled.bpf.o'
    subprocess.run([compiler, '-stack-size-section', lowered, '-o', obj], check=True)
    image, sizes = ELF(obj, machine=247), frames(obj)
    (output / 'records').write_bytes(next(s.data for s in image.sections if s.name == '.bpf.native'))
    entries = []
    for _, name, section, start, size in image.functions():
        name = name.removeprefix('inlineasm_case_')
        (output / (name + '.insns')).write_bytes(image.sections[section].data[start:start + size])
        entries.append((name, sizes['inlineasm_case_' + name]))
    (output / 'entries').write_text(''.join(f'{name} {size}\n' for name, size in sorted(entries)))
    module = work / 'inlineasm_codegen_control.c'
    if not module.exists():
        module.symlink_to(ROOT / 'runtime/tests/inlineasm_codegen_control.c')
    (work / 'Makefile').write_text('obj-m += inlineasm_codegen_control.o\n'
        f'ccflags-y += -I{ROOT / "runtime/tests"} -fno-omit-frame-pointer -m80387\n')
    subprocess.run(['make', '-C', kernel_build, 'LLVM=-18', 'M=' + str(work),
                    'KBUILD_EXTRA_SYMBOLS=' + str(kernel_build / 'vmlinux.symvers'),
                    'modules'], check=True)
    shutil.copy2(work / 'inlineasm_codegen_control.ko', output / 'control.ko')
    subprocess.run(['cc', '-O2', '-static', '-I' + str(ROOT / 'kernel/tools/lib'),
                    '-I' + str(ROOT / 'kernel/tools/include/uapi'),
                    ROOT / 'runtime/tests/inlineasm_codegen_check.c',
                    kernel_build / 'asmjit-libbpf/libbpf.a', '-lelf', '-lz', '-lzstd',
                    '-o', output / 'check'], check=True)


def run(inputs, image, output, table):
    memory = subprocess.check_output(['free', '-g'], text=True)
    if int(memory.splitlines()[1].split()[-1]) < 6:
        raise RuntimeError('less than 6 GiB available before KVM')
    output.mkdir(parents=True, exist_ok=True)
    (output / 'memory.txt').write_text(memory)
    files = {'check': inputs / 'check', 'control.ko': inputs / 'control.ko',
             'inputs/compiled.bpf.o': inputs / 'compiled.bpf.o'}
    for path in [inputs / 'entries', inputs / 'records', *inputs.glob('*.insns')]:
        files['inputs/' + path.name] = path
    launch = ('uname -a > /output/uname\n'
              'insmod /control.ko > /output/module.stdout 2> /output/module.stderr\n'
              'echo $? > /output/module.rc\n'
              '/check /inputs > /output/check.stdout 2> /output/check.stderr\n'
              'echo $? > /output/check.rc\n'
              'unload_status=1\nattempts=0\n'
              'while test "$attempts" -lt 100; do\n'
              '  if rmmod inlineasm_codegen_control >> /output/unload.stdout 2>> /output/unload.stderr; then\n'
              '    unload_status=0\n    break\n  fi\n'
              '  attempts=$((attempts + 1))\n  sleep 0.1\ndone\n'
              'echo "$unload_status" > /output/unload.rc\n')
    with tempfile.TemporaryDirectory(prefix='inlineasm-kvm-', dir='/var/tmp') as scratch:
        try:
            guest(Path(scratch), output, image, files, launch, 'run', memory_mib=2048,
                  timeout_seconds=180, retire_staging=True, kernel_args='noapic')
        finally:
            table.parent.mkdir(parents=True, exist_ok=True)
            new = not table.exists()
            raw = output / 'run/check.stdout.gz'
            lines = gzip.decompress(raw.read_bytes()).decode().splitlines() if raw.exists() else []
            with table.open('a') as stream:
                writer = csv.writer(stream, lineterminator='\n')
                if new:
                    writer.writerow(['utc', 'test', 'observation', 'raw'])
                for line in lines:
                    writer.writerow([datetime.now(timezone.utc).isoformat(), 'native comparison', line, str(output)])
                if not lines:
                    writer.writerow([datetime.now(timezone.utc).isoformat(), 'guest', 'no comparison output', str(output)])
    for name in ('module.rc', 'check.rc', 'unload.rc'):
        value = gzip.decompress((output / 'run' / (name + '.gz')).read_bytes()).strip()
        if value != b'0':
            raise RuntimeError(f'{name}: {value!r}; raw output: {output}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--compiler', type=Path, required=True)
    parser.add_argument('--kernel-build', type=Path, required=True)
    parser.add_argument('--image', type=Path, required=True)
    parser.add_argument('--inputs', type=Path, required=True)
    parser.add_argument('--work', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--csv', type=Path, required=True)
    args = parser.parse_args()
    build(args.compiler, args.kernel_build, args.inputs, args.work)
    run(args.inputs, args.image, args.output, args.csv)
