"""Load A1 objects through Linux's real alternatives/static-key/static-call patchers."""
import argparse
import csv
import gzip
import io
from pathlib import Path
import re
import shutil
import struct
import subprocess
import tempfile

from tools.aot.elf import ELF, RELA
from tools.aot.jit import finish, objtool
from tools.aot.replace import replace_functions
from tools.kvm_guest import guest

ROOT = Path(__file__).resolve().parents[2]


def offsets(image):
    data = next(s.data for s in image.sections if s.name == '.bpf.aot.offsets')
    return list(struct.unpack('<'+'I'*(len(data)//4), data))


def run(args):
    work, output = args.work.resolve(), args.run.resolve()
    work.mkdir(parents=True, exist_ok=True)
    output.mkdir(parents=True, exist_ok=True)
    raw = args.smoke_run/'aot-smoke/run'
    rows = csv.DictReader(io.StringIO(gzip.decompress((raw/'patchable/objects.csv.gz').read_bytes()).decode()))
    objects = {}
    for row in rows:
        if row['function'] not in ['smoke', 'aot_smoke', 'aot_branch', 'aot_frame']:
            continue
        path = work/('raw-'+row['function']+'.o')
        path.write_bytes(gzip.decompress((raw/('patchable/'+row['file']+'.gz')).read_bytes()))
        objects[row['function']] = path
    feature = (args.kernel_source/'arch/x86/include/asm/cpufeatures.h').read_text()
    match = re.search(r'#define\s+X86_FEATURE_ALWAYS\s+\(\s*(\d+)\*32\+\s*(\d+)\)', feature)
    if not match:
        raise ValueError('native X86_FEATURE_ALWAYS encoding is unavailable')
    always = int(match[1])*32 + int(match[2])
    checked = {}
    for name, path in objects.items():
        image = ELF(path)
        points = offsets(image)
        function = next(image.functions())
        text = image.sections[function[2]].data
        sites = []
        if name == 'aot_smoke':
            sites.append(dict(kind='alternative', insn=0, byte_offset=4-points[0],
                              ft_flags=always, replacement='0faee89090'))
        elif name == 'aot_branch':
            begin = next(i for i, (a, b) in enumerate(zip(points, points[1:]))
                         if b-a == 5 and text[a] == 0xe9)
            address = points[begin]
            target = address+5+struct.unpack_from('<i', text, address+1)[0]
            sites.append(dict(kind='jump_label', insn=begin, target_insn=points.index(target),
                              key='aot_probe_key'))
        elif name == 'smoke':
            calls = []
            for section in image.sections:
                if section.header[1] != 4 or section.header[7] != function[2]:
                    continue
                for at in range(0, len(section.data), RELA.size):
                    address, info, _ = RELA.unpack_from(section.data, at)
                    if image.symbol_name(image.symbols[info >> 32]) == 'aot_smoke':
                        calls.append(address-1)
            if len(calls) != 1:
                raise ValueError('fixture must call its original arithmetic function once')
            sites.append(dict(kind='static_call', insn=points.index(calls[0]),
                              key='__SCK__aot_probe_call'))
        destination = work/('jit-'+name+'.o')
        finish(path, destination, sites)
        objtool(destination, args.kernel_build/'tools/objtool/objtool',
                args.kernel_build/'.config', output/(name+'.objtool.json'))
        checked[name] = destination
    # Use the production replacement path, including native entry padding and
    # regeneration of objtool tables over the combined module.
    config = (args.kernel_build/'.config').read_text()
    padding = re.search(r'^CONFIG_FUNCTION_PADDING_BYTES=(\d+)$', config, re.M)
    prefix = int(padding[1]) if padding and 'CONFIG_CALL_PADDING=y\n' in config else 0
    assembly = work/'native.S'
    undefined = {image.symbol_name(sym) for path in checked.values()
                 for image in [ELF(path)] for sym, section in zip(image.symbols, image.symbol_sections)
                 if section == 0 and image.symbol_name(sym)}
    assembly.write_text('\n'.join(f'''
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
''' for name in checked) + '\n.section .rodata.aot_probe_bindings,"a",@progbits\n' +
                        '\n'.join('.quad '+name for name in sorted(undefined)))
    subprocess.run(['clang-18', '-c', assembly, '-o', work/'native.o'], check=True)
    native = ELF(work/'native.o')
    replace_functions(native, checked)
    native.write(work/'jit.o')
    shutil.copyfile(ROOT/'runtime/aot/patch_probe.c', work/'patch_probe.c')
    (work/'Makefile').write_text('obj-m := aot_patch_probe.o\naot_patch_probe-y := patch_probe.o jit.o\n')
    make = ['make', '-C', str(args.kernel_source.resolve()),
            'O='+str(args.kernel_build.resolve()), 'LLVM=-18', '-j2']
    subprocess.run([*make, 'modules_prepare'], check=True)
    subprocess.run([*make, 'M='+str(work),
                    'KBUILD_EXTRA_SYMBOLS='+str(args.kernel_build.resolve()/'vmlinux.symvers'),
                    'modules'], check=True)
    files = {'aot_patch_probe.ko': work/'aot_patch_probe.ko'}
    launch = '''set -e
/bin/busybox insmod /aot_patch_probe.ko
/bin/busybox cat /sys/module/aot_patch_probe/parameters/checks > /output/checks
/bin/busybox rmmod aot_patch_probe
'''
    with tempfile.TemporaryDirectory(prefix='aot-patches-', dir='/var/tmp') as temporary:
        guest(Path(temporary), output, args.kernel_image, files, launch, 'patches',
              memory_mib=2048, timeout_seconds=180, retire_staging=True)
    checks = gzip.decompress((output/'patches/checks.gz').read_bytes()).strip()
    if checks != b'127':
        raise RuntimeError('native patcher control failed: '+repr(checks))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['kernel-source', 'kernel-build', 'kernel-image', 'smoke-run', 'work', 'run']:
        parser.add_argument('--'+name, type=Path, required=True)
    run(parser.parse_args())


if __name__ == '__main__':
    main()
