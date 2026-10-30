"""Build and run the small C6 native-sequence differential fixture in KVM."""
import argparse
import gzip
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile
import re
import csv
from datetime import datetime, timezone

from tools.aot.elf import ELF
from tools.aot.jit import finish, objtool
from tools.aot.replace import replace_functions
from tools.kvm_guest import guest

ROOT = Path(__file__).resolve().parents[2]


def record_run(output, stage):
    rows = []
    raw = output / 'run/check.stdout.gz'
    if not raw.exists():
        raw = output / 'run/kernel.log.gz'
    if raw.exists():
        text = gzip.decompress(raw.read_bytes()).decode(errors='replace')
        for line in text.splitlines():
            if 'ASMJIT AOT pattern=' in line:
                line = line[line.index('pattern='):]
            elif not line.startswith('compare '):
                continue
            values = dict(re.findall(r'(\w+)=([^ ]+)', line))
            rows.append([values.get(k, '') for k in ('pattern', 'enabled', 'native', 'actual', 'match')])
    if not rows:
        rows = [['', '', '', '', '']]
    table = ROOT / 'experiments/asmjit/c6/runs.csv'
    new = not table.exists()
    with table.open('a') as file:
        writer = csv.writer(file, lineterminator='\n')
        if new:
            writer.writerow(['utc', 'stage', 'pattern', 'enabled', 'native', 'actual', 'match', 'status', 'raw'])
        status = 'missing'
        rc = output / 'run/check.rc.gz'
        checks = output / 'run/checks.gz'
        if rc.exists():
            status = 'rc=' + gzip.decompress(rc.read_bytes()).decode().strip()
            unload = output / 'run/unload.rc.gz'
            if unload.exists():
                status += ';unload=' + gzip.decompress(unload.read_bytes()).decode().strip()
        elif (output / 'run/launch.rc.gz').exists() and not checks.exists():
            status = 'launch=' + gzip.decompress((output / 'run/launch.rc.gz').read_bytes()).decode().strip()
        elif checks.exists():
            status = 'checks=' + gzip.decompress(checks.read_bytes()).decode().strip()
        for row in rows:
            writer.writerow([datetime.now(timezone.utc).isoformat(), stage, *row, status, str(output)])

from runtime.tests.fixtures.asmjit import ASSEMBLY, GENERIC_ASSEMBLY, make_records, make_generic_records


def rejection_fixture(inputs, work):
    """Ask the JIT itself to reject a relocation form outside version 1."""
    record = bytearray((inputs / '0.records').read_bytes())
    header = struct.unpack_from('<IIHH7I4H4I', record)
    elf = ELF(bytes(record[header[5]:header[5] + header[6]]))
    index = next(i for i, section in enumerate(elf.sections)
                 if section.header[1] == 4 and elf.sections[section.header[7]].header[2] & 2)
    struct.pack_into('<I', record, header[5] + elf.header[6] + index * 64 + 4, 9)
    destination = work / 'reject.records'
    destination.write_bytes(record)
    return {'reject/0.records': destination, 'reject/0.insns': inputs / '0.insns'}


def compile_records(compiler, output):
    """Use INLINEASM's production backend for the same differential inputs."""
    lines = ['target triple = "bpf"',
             'target datalayout = "e-m:e-p:64:64-i64:64-i128:128-n32:64-S128"']
    for pattern, assembly in enumerate(ASSEMBLY):
        body = assembly.replace('$', '$$').replace('__bpf_native_goto_0', '${0:l}')
        body = body.replace('"', '\\22').replace('\n', '\\0A')
        lines.append(f'define i64 @asmjit_pattern{pattern}(i64 %input) {{')
        if pattern == 0:
            lines.extend([f'callbr void asm sideeffect "{body}", "!i,~{{r12}},~{{memory}},~{{flags}}"() '
                          'to label %no [label %yes]',
                          'no:', 'ret i64 11', 'yes:', 'ret i64 22'])
        else:
            arguments = 'i64 %input' if pattern in (2, 4) else ''
            constraints = '={ax}' + (',{di}' if arguments else '')
            constraints += ',~{cx}' if pattern == 3 else ''
            constraints += ',~{memory},~{flags}'
            lines.extend([f'%value = call i64 asm sideeffect "{body}", "{constraints}"({arguments})',
                          'ret i64 %value'])
        lines.append('}')
    lines.append('define i64 @asmjit_pattern5(i64 %input) {')
    for index, assembly in enumerate(GENERIC_ASSEMBLY):
        body = assembly.replace('$', '$$').replace('"', '\\22').replace('\n', '\\0A')
        if index == 0:
            lines.append(f'call void asm sideeffect "{body}", "~{{memory}},~{{flags}}"()')
        else:
            lines.append(f'%value = call i64 asm sideeffect "{body}", "={{ax}},{{di}},~{{memory}},~{{flags}}"(i64 %input)')
    lines.extend(['ret i64 %value', '}'])
    source, compiled = output / 'compiled.ll', output / 'compiled.bpf.o'
    source.write_text('\n'.join(lines) + '\n')
    subprocess.run([str(compiler), '-mtriple=bpf', '-mcpu=v3', '-filetype=obj',
                    str(source), '-o', str(compiled)], check=True)
    image = ELF(compiled, machine=247)
    records = next(s.data for s in image.sections if s.name == '.bpf.native')
    for _, name, section, start, size in image.functions():
        pattern = int(name.removeprefix('asmjit_pattern'))
        (output / f'{pattern}.records').write_bytes(records)
        (output / f'{pattern}.insns').write_bytes(image.sections[section].data[start:start + size])
    object_fixture(output)


def object_fixture(inputs):
    image = ELF.empty()
    image.header[2] = 247
    code = (inputs / '2.insns').read_bytes()
    section = image.add_section('raw_tp/asmjit', code, flags=6, align=8)
    image.add_global('asmjit_object', section, size=len(code))
    image.symbols[-1][1] = 0x12
    image.add_section('license', b'GPL\0', flags=2)
    image.add_section('.bpf.native', (inputs / '2.records').read_bytes(), flags=0, align=8)
    image.write(inputs / 'object.bpf.o')


def build(inputs, build, work):
    inputs.mkdir(parents=True, exist_ok=True)
    work.mkdir(parents=True, exist_ok=True)
    make_records(inputs)
    make_generic_records(inputs)
    object_fixture(inputs)
    shutil.copy2(ROOT / 'runtime/tests/native_sequence_control.c', work / 'native_sequence_control.c')
    (work / 'Makefile').write_text('obj-m += native_sequence_control.o\n')
    subprocess.run(['make', '-C', str(build), 'LLVM=-18', f'M={work}',
                    'KBUILD_EXTRA_SYMBOLS=' + str(build / 'vmlinux.symvers'), 'modules'], check=True)
    shutil.copy2(work / 'native_sequence_control.ko', inputs / 'native_sequence_control.ko')
    shutil.copy2(work / 'Module.symvers', inputs / 'Module.symvers')
    subprocess.run(['cc', '-O2', '-static', '-I' + str(ROOT / 'kernel/tools/lib'),
                    '-I' + str(ROOT / 'kernel/tools/include/uapi'),
                    str(ROOT / 'runtime/tests/native_sequence_check.c'),
                    str(build / 'asmjit-libbpf/libbpf.a'), '-lelf', '-lz', '-lzstd',
                    '-o', str(inputs / 'check')], check=True)


def run(inputs, image, output):
    memory = subprocess.check_output(['free', '-g'], text=True)
    if int(memory.splitlines()[1].split()[-1]) < 6:
        raise RuntimeError('less than 6 GiB available before the KVM run')
    output.mkdir(parents=True, exist_ok=True)
    (output / 'memory.txt').write_text(memory)
    files = {'check': inputs / 'check', 'control.ko': inputs / 'native_sequence_control.ko',
             'inputs/object.bpf.o': inputs / 'object.bpf.o'}
    for pattern in range(6):
        for suffix in ('records', 'insns'):
            files[f'inputs/{pattern}.{suffix}'] = inputs / f'{pattern}.{suffix}'
    launch = ('uname -a > /output/uname\n'
              'insmod /control.ko > /output/module.stdout 2> /output/module.stderr\n'
              'echo $? > /output/module.rc\n'
              '/check /inputs > /output/check.stdout 2> /output/check.stderr\n'
              'echo $? > /output/check.rc\n'
              'unload_status=1\nattempts=0\n'
              'while test "$attempts" -lt 100; do\n'
              '  if rmmod native_sequence_control >> /output/unload.stdout 2>> /output/unload.stderr; then\n'
              '    unload_status=0\n    break\n  fi\n'
              '  attempts=$((attempts + 1))\n  sleep 0.1\ndone\n'
              'echo "$unload_status" > /output/unload.rc\n'
              'echo "$attempts" > /output/unload.attempts\n')
    with tempfile.TemporaryDirectory(prefix='asmjit-guest-', dir='/var/tmp') as scratch:
        try:
            guest(Path(scratch), output, image, files, launch, 'run',
                  memory_mib=2048, timeout_seconds=180, retire_staging=True,
                  kernel_args='noapic')
        finally:
            record_run(output, 'runtime')
    for name in ('module.rc', 'check.rc', 'unload.rc'):
        value = gzip.decompress((output / 'run' / (name + '.gz')).read_bytes()).strip()
        if value != b'0':
            raise RuntimeError(f'{name}: {value!r}; raw output is in {output}')
    for pattern in range(6):
        raw = output / f'pattern{pattern}.o'
        raw.write_bytes(gzip.decompress((output / 'run' / f'pattern{pattern}-0.o.gz').read_bytes()))
        finish(raw, output / f'pattern{pattern}.finished.o')


def aot_probe(inputs, build, image, exported, output, work):
    work.mkdir(parents=True, exist_ok=True)
    output.mkdir(parents=True, exist_ok=True)
    objects = {}
    for pattern in range(6):
        path = exported / f'pattern{pattern}.finished.o'
        finish(exported / f'pattern{pattern}.o', path)
        objtool(path, build / 'tools/objtool/objtool', build / '.config',
                output / f'pattern{pattern}.objtool.json')
        objects[f'asmjit_pattern{pattern}'] = path
    config = (build / '.config').read_text()
    padding = re.search(r'^CONFIG_FUNCTION_PADDING_BYTES=(\d+)$', config, re.M)
    prefix = int(padding[1]) if padding and 'CONFIG_CALL_PADDING=y\n' in config else 0
    undefined = {elf.symbol_name(sym) for path in objects.values() for elf in [ELF(path)]
                 for sym, section in zip(elf.symbols, elf.symbol_sections)
                 if section == 0 and elf.symbol_name(sym)}
    assembly = '\n'.join(f'''
.section .text.{name},"ax",@progbits
.p2align 4
.rept {prefix}
int3
.endr
.globl {name}
.type {name},@function
{name}: endbr64
ret
.size {name},.-{name}
''' for name in objects)
    assembly += '\n.section .rodata.asmjit_bindings,"a",@progbits\n'
    assembly += '\n'.join('.quad ' + name for name in sorted(undefined)) + '\n'
    (work / 'native.S').write_text(assembly)
    subprocess.run(['clang-18', '-c', work / 'native.S', '-o', work / 'native.o'], check=True)
    native = ELF(work / 'native.o')
    replace_functions(native, objects)
    native.write(work / 'jit.o')
    shutil.copy2(ROOT / 'runtime/tests/native_sequence_aot_control.c', work / 'aot_control.c')
    (work / 'Makefile').write_text('obj-m := asmjit_aot.o\nasmjit_aot-y := aot_control.o jit.o\n')
    subprocess.run(['make', '-C', str(build), 'LLVM=-18', f'M={work}',
                    'KBUILD_EXTRA_SYMBOLS=' + str(build / 'vmlinux.symvers') + ' ' +
                    str(inputs / 'Module.symvers'), 'modules'], check=True)
    files = {'control.ko': inputs / 'native_sequence_control.ko', 'aot.ko': work / 'asmjit_aot.ko'}
    launch = ('set -e\ninsmod /control.ko\ninsmod /aot.ko\n'
              'cat /sys/module/asmjit_aot/parameters/checks > /output/checks\n'
              'rmmod asmjit_aot\nrmmod native_sequence_control\n')
    memory = subprocess.check_output(['free', '-g'], text=True)
    if int(memory.splitlines()[1].split()[-1]) < 6:
        raise RuntimeError('less than 6 GiB available before the KVM run')
    with tempfile.TemporaryDirectory(prefix='asmjit-aot-guest-', dir='/var/tmp') as temporary:
        try:
            guest(Path(temporary), output, image, files, launch, 'run',
                  memory_mib=2048, timeout_seconds=180, retire_staging=True,
                  kernel_args='noapic')
        finally:
            record_run(output, 'aot-module')
    checks = gzip.decompress((output / 'run/checks.gz').read_bytes()).strip()
    if checks != b'1023':
        raise RuntimeError(f'AOT differential comparison failed: {checks!r}')


def boot_probe(inputs, build, image, exported, output, work, *, reuse_native=False):
    """Relink the retained kernel with focused AOT bodies; reuse its LTO object."""
    import shlex

    output.mkdir(parents=True, exist_ok=True)
    work.mkdir(parents=True, exist_ok=True)
    memory = subprocess.check_output(['free', '-g'], text=True)
    if int(memory.splitlines()[1].split()[-1]) < 6:
        raise RuntimeError('less than 6 GiB available before the KVM run')
    command = ['make', '--no-print-directory', '-C', str(build), '-f',
               str(ROOT / 'kernel/Makefile'), 'O=' + str(build), 'LLVM=-18', '-j4']
    if not reuse_native and not (build / 'vmlinux.o').exists():
        with (output / 'prepare.log').open('w') as log:
            subprocess.run([*command, 'vmlinux_o'], stdout=log, stderr=subprocess.STDOUT, check=True)
    if not reuse_native:
        for name in ('native_sequence_boot.c', 'native_sequence_control.c', 'native_sequence_aot_control.c'):
            shutil.copy2(ROOT / 'runtime/tests' / name, work / name)
        saved = (build / 'asmjit-control/.native_sequence_control.o.cmd').read_text().splitlines()[0]
        lexer = shlex.shlex(saved.split(':=', 1)[1], posix=True, punctuation_chars=';')
        lexer.whitespace_split = True
        native_commands = list(lexer)
        command = native_commands
        if ';' in command:
            command = command[:command.index(';')]
        compile = []
        skip = False
        for argument in command:
            if skip:
                skip = False
                continue
            if argument == '-o':
                skip = True
                continue
            if argument.startswith(('-Wp,-MMD,', '-flto', '-fsplit-lto', '-DKBUILD_BASENAME=', '-DKBUILD_MODNAME=')):
                continue
            if argument.endswith('native_sequence_control.c'):
                continue
            compile.append(argument)
        compile += ['-fno-lto', '-DKBUILD_BASENAME="asmjit_boot"', '-DKBUILD_MODNAME="asmjit_boot"', '-DKBUILD_MODFILE="asmjit_boot"',
                    '-o', str(work / 'boot.o'), str(work / 'native_sequence_boot.c')]
        subprocess.run(compile, cwd=build, check=True)
        subprocess.run(['ld.lld-18', '-r', work / 'boot.o', exported / 'jit.o',
                        '-o', work / 'boot-image.o'], check=True)
        # This joined image includes ordinary native C. Use its real Kbuild
        # validation flags (including ORC), rather than the BPF frame validator.
        import json
        start = next(i for i, argument in enumerate(native_commands)
                     if Path(argument).name == 'objtool')
        validate = [str(build / 'tools/objtool/objtool')]
        validate += [argument for argument in native_commands[start + 1:-1]
                     if argument != '--module']
        validate += ['--werror', str(work / 'boot-image.o')]
        result = subprocess.run(validate, capture_output=True, text=True)
        (output / 'objtool.json').write_text(json.dumps(dict(argv=validate, rc=result.returncode,
                                    stdout=result.stdout, stderr=result.stderr), indent=2) + '\n')
        result.check_returncode()
        saved = next(p.read_text().splitlines()[0] for p in build.glob('.vmlinux*.cmd')
                     if 'scripts/link-vmlinux.sh' in p.read_text().splitlines()[0])
        previous = shlex.split(saved.split(':=', 1)[1])
        link = next(i for i, argument in enumerate(previous) if argument.endswith('scripts/link-vmlinux.sh'))
        flags = previous[link + 3]
        if str(work / 'boot-image.o') not in shlex.split(flags):
            flags += ' ' + str(work / 'boot-image.o')
    command = ['make', '--no-print-directory', '-C', str(build), '-f',
               str(ROOT / 'kernel/Makefile'), 'O=' + str(build), 'LLVM=-18', '-j4']
    # Inject only into native vmlinux. The decompressor has a separate link
    # using the same variable name and must receive its ordinary flags.
    if not reuse_native:
        (build / 'vmlinux.unstripped').unlink(missing_ok=True)
    with (output / 'link.log').open('w') as log:
        if not reuse_native:
            subprocess.run([*command, '-o', '.', '-o', 'vmlinux.o', '-o', 'modpost',
                            'LD=' + str(ROOT / 'tools/aot/ld.py'),
                            'LDFLAGS_vmlinux=' + flags, 'vmlinux'],
                           stdout=log, stderr=subprocess.STDOUT, check=True)
        subprocess.run([*command, '-o', 'vmlinux', 'bzImage'],
                       stdout=log, stderr=subprocess.STDOUT, check=True)
    shutil.copy2(build / 'arch/x86/boot/bzImage', image)
    files = {'check': inputs / 'check', 'inputs/object.bpf.o': inputs / 'object.bpf.o'}
    files.update(rejection_fixture(inputs, work))
    for pattern in range(6):
        for suffix in ('records', 'insns'):
            files[f'inputs/{pattern}.{suffix}'] = inputs / f'{pattern}.{suffix}'
    launch = ('dmesg > /output/check.stdout\n'
              'grep -q "ASMJIT boot status=0" /output/check.stdout\n'
              'boot_status=$?\n'
              '/check /inputs >> /output/check.stdout 2> /output/check.stderr\n'
              'runtime_status=$?\n'
              '/check /reject --jit-reject > /output/reject.stdout 2> /output/reject.stderr\n'
              'reject_status=$?\n'
              'dmesg > /output/reject.kernel\n'
              'grep -q "native sequence needs explicit RELA addends" /output/reject.kernel\n'
              'diagnostic_status=$?\n'
              'test "$boot_status" -eq 0 && test "$runtime_status" -eq 0 && '
              'test "$reject_status" -eq 0 && test "$diagnostic_status" -eq 0\n'
              'echo $? > /output/check.rc\n')
    memory = subprocess.check_output(['free', '-g'], text=True)
    if int(memory.splitlines()[1].split()[-1]) < 6:
        raise RuntimeError('less than 6 GiB available before the KVM run')
    with tempfile.TemporaryDirectory(prefix='asmjit-boot-guest-', dir='/var/tmp') as temporary:
        try:
            guest(Path(temporary), output, image, files, launch, 'run', memory_mib=2048,
                  timeout_seconds=180, retire_staging=True, kernel_args='noapic')
        finally:
            record_run(output, 'aot-boot')
    status = gzip.decompress((output / 'run/check.rc.gz').read_bytes()).strip()
    if status != b'0':
        raise RuntimeError(f'AOT boot differential comparison failed: {status!r}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--inputs', type=Path, required=True)
    parser.add_argument('--build', type=Path)
    parser.add_argument('--work', type=Path)
    parser.add_argument('--image', type=Path)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--aot', action='store_true')
    parser.add_argument('--boot', action='store_true')
    parser.add_argument('--reuse-native', action='store_true', help='compress the retained native boot-control vmlinux')
    parser.add_argument('--exported', type=Path)
    parser.add_argument('--compiler', type=Path)
    args = parser.parse_args()
    if args.boot:
        boot_probe(args.inputs, args.build, args.image, args.exported, args.output, args.work,
                   reuse_native=args.reuse_native)
        return
    if args.aot:
        aot_probe(args.inputs, args.build, args.image, args.exported, args.output, args.work)
        return
    if args.build:
        build(args.inputs, args.build, args.work)
    if args.compiler:
        compile_records(args.compiler, args.inputs)
    if args.image:
        object_fixture(args.inputs)
        run(args.inputs, args.image, args.output)


if __name__ == '__main__':
    main()
