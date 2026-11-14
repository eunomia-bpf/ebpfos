"""Focused native/BPF comparisons using shared C and LLVM assembly inputs."""
from tools import toolchain
import argparse
import csv
from datetime import datetime, timezone
import gzip
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

from tools.aot.elf import ELF
from tools.aot.frames import frames
from tools.aot.jit import finish
from tools.aot.replace import replace_functions
from tools.aot.x86 import build_decoder
from tools.kvm_guest import guest

ROOT = Path(__file__).resolve().parents[3]


def retarget(source, lowered, work):
    work.mkdir(parents=True, exist_ok=True)
    fixture = ROOT / 'runtime/tests/fixtures'
    adapter = work / 'retarget'
    toolchain.install('inlineasm-retarget', adapter)
    subprocess.run([adapter, source, lowered], check=True)


def build(compiler, kernel_build, output, work, libbpf=None):
    output.mkdir(parents=True, exist_ok=True)
    work.mkdir(parents=True, exist_ok=True)
    shutil.copy2(kernel_build / '.config', output / 'kernel.config')
    fixture = ROOT / 'runtime/tests/fixtures'
    source, lowered = output / 'native.bc', output / 'bpf.bc'
    c_source = output / 'native-c.bc'
    subprocess.run(['clang-18', '-x', 'c', '-O2', '-g', '-mstack-alignment=8', '-fno-stack-protector', '-fno-omit-frame-pointer',
                    '-fno-asynchronous-unwind-tables', '-emit-llvm', '-c',
                    fixture / 'inlineasm_cases.h', '-o', c_source], check=True)
    subprocess.run(['llvm-link-18', c_source, fixture / 'inlineasm_alignstack.ll',
                    '-o', source], check=True)
    retarget(source, lowered, work)
    obj = output / 'compiled.bpf.o'
    subprocess.run([compiler, '--source-invariants', '-stack-size-section', lowered, '-o', obj], check=True)
    image, sizes = ELF(obj, machine=247), frames(obj)
    (output / 'records').write_bytes(next(s.data for s in image.sections if s.name == '.bpf.native'))
    entries = []
    for _, name, section, start, size in image.functions():
        name = name.removeprefix('inlineasm_case_')
        (output / (name + '.insns')).write_bytes(image.sections[section].data[start:start + size])
        entries.append((name, sizes['inlineasm_case_' + name]))
    (output / 'entries').write_text(''.join(f'{name} {size}\n' for name, size in sorted(entries)))
    module = work / 'control_impl.c'
    if not module.exists():
        module.symlink_to(ROOT / 'runtime/tests/inlineasm_codegen_control.c')
    subprocess.run(['clang-18', '-O2', '-fno-pic', '-fno-pie', '-mcmodel=kernel',
                    '-mstack-alignment=8', '-c', fixture / 'inlineasm_alignstack.ll',
                    '-o', work / 'alignstack.o'], check=True)
    shutil.copy2(work / 'alignstack.o', output / 'alignstack.o')
    (work / 'Makefile').write_text('obj-m += inlineasm_codegen_control.o\n'
        'inlineasm_codegen_control-y := control_impl.o alignstack.o\n'
        f'ccflags-y += -I{ROOT / "runtime/tests"} -fno-omit-frame-pointer -m80387\n')
    make = ['make', '-C', kernel_build, 'LLVM=-18', f'-j{len(os.sched_getaffinity(0))}']
    # A vmlinux-only Native build has not generated the external-module linker script.
    subprocess.run([*make, 'modules_prepare'], check=True)
    subprocess.run([*make, 'M=' + str(work),
                    'KBUILD_EXTRA_SYMBOLS=' + str(kernel_build / 'vmlinux.symvers'),
                    'modules'], check=True)
    shutil.copy2(work / 'inlineasm_codegen_control.ko', output / 'control.ko')
    shutil.copy2(work / 'Module.symvers', output / 'Module.symvers')
    for name, source in [('check', 'inlineasm_codegen_check.c'),
]:
        subprocess.run(['cc', '-O2', '-static', '-include',
                        kernel_build / 'include/generated/autoconf.h',
                        '-I' + str(ROOT / 'kernel/tools/lib'),
                        '-I' + str(ROOT / 'kernel/tools/include/uapi'),
                        ROOT / 'runtime/tests' / source,
                        libbpf or kernel_build / 'asmjit-libbpf/libbpf.a', '-lelf', '-lz', '-lzstd',
                        '-o', output / name], check=True)


def build_aot(inputs, kernel_build, exported, work):
    """Replace the shared control's actual bodies with their upstream JIT ELF."""
    work.mkdir(parents=True, exist_ok=True)
    module = work / 'aot_control.c'
    if not module.exists():
        module.symlink_to(ROOT / 'runtime/tests/inlineasm_codegen_control.c')
    flags = f'ccflags-y += -I{ROOT / "runtime/tests"} -fno-omit-frame-pointer -m80387 -DINLINEASM_AOT\n'
    makefile = work / 'Makefile'
    makefile.write_text('obj-m += inlineasm_codegen_aot.o\n'
        'inlineasm_codegen_aot-y := aot_control.o alignstack.o\n' + flags)
    command = ['make', '-C', kernel_build, 'LLVM=-18', 'M=' + str(work),
               'KBUILD_EXTRA_SYMBOLS=' + str(kernel_build / 'vmlinux.symvers') + ' ' +
               str(inputs / 'Module.symvers')]
    subprocess.run([*command, 'aot_control.o'], check=True)
    shutil.copy2(inputs / 'alignstack.o', work / 'alignstack.o')
    subprocess.run(['ld.lld-18', '-r', work / 'aot_control.o', work / 'alignstack.o',
                    '-o', work / 'native.o'], check=True)
    rows = csv.reader(gzip.decompress((exported / 'run/exports.csv.gz').read_bytes()).decode().splitlines())
    objects = {}
    for program, index, function, tier, error, filename, size in rows:
        if error != '0':
            raise RuntimeError(f'upstream JIT export failed for {function}: {error}')
        raw, final = work / filename, work / (filename + '.finished.o')
        raw.write_bytes(gzip.decompress((exported / 'run' / (filename + '.gz')).read_bytes()))
        finish(raw, final)
        objects[function] = final
    native = ELF(work / 'native.o')
    decoder = work / 'decoder.so'
    build_decoder(ROOT / 'kernel', kernel_build, decoder)
    # The compiler's complete manifest supplies the replacement request.
    # A missing export must not silently leave an oracle body in the AOT path.
    requested = {'inlineasm_case_' + line.split()[0]: objects['inlineasm_case_' + line.split()[0]]
                 for line in (inputs / 'entries').read_text().splitlines()}
    replace_functions(native, requested, decoder=decoder)
    native.write(work / 'joined.o')
    makefile.write_text('obj-m += inlineasm_codegen_aot.o\n'
        'inlineasm_codegen_aot-y := joined.o\n' + flags)
    subprocess.run([*command, 'modules'], check=True)
    return work / 'inlineasm_codegen_aot.ko'


def run(inputs, image, output, table, *, aot=None, fidelity=False, claims=False, kernel_args=''):
    if claims and aot:
        raise ValueError('claims require normal verifier loads, not exported AOT bodies')
    fidelity = fidelity or claims
    memory = subprocess.check_output(['free', '-g'], text=True)
    if int(memory.splitlines()[1].split()[-1]) < 6:
        raise RuntimeError('less than 6 GiB available before KVM')
    output.mkdir(parents=True, exist_ok=True)
    (output / 'memory.txt').write_text(memory)
    files = {'check': inputs / 'check', 'control.ko': inputs / 'control.ko',
             'inputs/compiled.bpf.o': inputs / 'compiled.bpf.o',
}
    if aot:
        files['aot.ko'] = aot
    for path in [inputs / 'entries', inputs / 'records', *inputs.glob('*.insns')]:
        files['inputs/' + path.name] = path
    launch = ('uname -a > /output/uname\n'
              'insmod /control.ko > /output/module.stdout 2> /output/module.stderr\n'
              'echo $? > /output/module.rc\n' +
              ('insmod /aot.ko > /output/aot-module.stdout 2> /output/aot-module.stderr\n'
               'echo $? > /output/aot-module.rc\n' if aot else '') +
              '/check /inputs' + (' --aot' if aot else '') + (' --fidelity' if fidelity else '') + (' --claims' if claims else '') + ' > /output/check.stdout 2> /output/check.stderr\n'
              'echo $? > /output/check.rc\n' +
              ('rmmod inlineasm_codegen_aot > /output/aot-unload.stdout 2> /output/aot-unload.stderr\n'
               'echo $? > /output/aot-unload.rc\n' if aot else '') +
              'unload_status=1\nattempts=0\n'
              'while test "$attempts" -lt 100; do\n'
              '  if rmmod inlineasm_codegen_control >> /output/unload.stdout 2>> /output/unload.stderr; then\n'
              '    unload_status=0\n    break\n  fi\n'
              '  attempts=$((attempts + 1))\n  sleep 0.1\ndone\n'
              'echo "$unload_status" > /output/unload.rc\n')
    with tempfile.TemporaryDirectory(prefix='inlineasm-kvm-', dir='/var/tmp') as scratch:
        try:
            guest(Path(scratch), output, image, files, launch, 'run', memory_mib=2048,
                  timeout_seconds=180, retire_staging=True,
                  kernel_args='noapic' + (' ' + kernel_args if kernel_args else ''))
        finally:
            table.parent.mkdir(parents=True, exist_ok=True)
            new = not table.exists()
            with table.open('a') as stream:
                writer = csv.writer(stream, lineterminator='\n')
                if new:
                    writer.writerow(['utc', 'test', 'observation', 'raw'])
                for label, filename in [('verified CPU claims' if claims else 'native AOT comparison' if aot else 'native comparison', 'check.stdout.gz'),
]:
                    raw = output / 'run' / filename
                    lines = gzip.decompress(raw.read_bytes()).decode().splitlines() if raw.exists() else []
                    if fidelity and not claims:
                        lines=[line for line in lines if line.startswith('fidelity-summary ')]
                    for line in lines or ['no comparison output']:
                        writer.writerow([datetime.now(timezone.utc).isoformat(), label, line, str(output)])
    statuses = ['module.rc', 'check.rc']
    configuration = inputs / 'kernel.config'
    unload_supported = (not configuration.is_file() or
                        'CONFIG_MODULE_UNLOAD=y' in configuration.read_text().splitlines())
    if unload_supported:
        statuses.append('unload.rc')
    else:
        (output / 'unload-unsupported.txt').write_text(
            'CONFIG_MODULE_UNLOAD=n: module deletion is unavailable; the disposable guest shuts down.\n')
    if aot:
        statuses.append('aot-module.rc')
        if unload_supported:
            statuses.append('aot-unload.rc')
    for name in statuses:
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
    parser.add_argument('--exported', type=Path, help='run AOT bodies from this prior JIT export')
    parser.add_argument('--fidelity', action='store_true', help='128 boundary and 896 random states per source form')
    parser.add_argument('--claims', action='store_true', help='record normal verifier states and each CPU result without exporting code')
    parser.add_argument('--kernel-args', default='', help='additional boot parameters for CPU alternatives')
    parser.add_argument('--libbpf', type=Path, help='reuse the shared kernel build library')
    args = parser.parse_args()
    if args.claims and args.exported:
        parser.error('--claims cannot be combined with --exported')
    if args.exported:
        aot = build_aot(args.inputs, args.kernel_build, args.exported, args.work)
        run(args.inputs, args.image, args.output, args.csv, aot=aot, fidelity=args.fidelity, claims=args.claims,
            kernel_args=args.kernel_args)
    else:
        build(args.compiler, args.kernel_build, args.inputs, args.work, args.libbpf)
        run(args.inputs, args.image, args.output, args.csv, fidelity=args.fidelity, claims=args.claims,
            kernel_args=args.kernel_args)
