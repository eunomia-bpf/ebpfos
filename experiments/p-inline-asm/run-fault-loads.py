#!/usr/bin/env python3
"""Compare Linux faulting MOV macros in separate native and eBPF KVM guests.

The native test image has fault_load_driver.c built in with NATIVE_ORACLE.
The admission image has only the single-instruction L1 descriptors. Compile
both using the configured kernel's flags; no canonical artifacts are copied.
"""
import argparse
import base64
import gzip
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import time
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'tools'))
from kvm_guest import GuestProcess

ROOT = Path(__file__).resolve().parents[2]
parser = argparse.ArgumentParser(description=__doc__)
for name in ('kernel-build', 'native-image', 'plugin', 'bindings', 'build', 'out'):
    parser.add_argument('--'+name, type=Path, required=True)
parser.add_argument('--admission-build', type=Path,
                    help='matching generated image/BTF; defaults to kernel-build')
args = parser.parse_args()
args = argparse.Namespace(**{name: value.resolve() if isinstance(value, Path) else value
                            for name, value in vars(args).items()})
args.admission_build = args.admission_build or args.kernel_build
args.build.mkdir(parents=True, exist_ok=True)
args.out.mkdir(parents=True, exist_ok=True)
commands = []


def command(name, argv, cwd=ROOT, env=None):
    argv = list(map(str, argv))
    commands.append(dict(name=name, argv=argv, cwd=str(cwd)))
    (args.out/'commands.json').write_text(json.dumps(commands, indent=2)+'\n')
    with (args.out/(name+'.log')).open('wb') as log:
        subprocess.run(argv, cwd=cwd, env=env, stdout=log, stderr=subprocess.STDOUT, check=True)


def guest(name, image, object_path=None, rejected=None):
    fs = args.build/('rootfs-'+name)
    for directory in ('bin', 'dev', 'proc', 'sys'):
        (fs/directory).mkdir(parents=True, exist_ok=True)
    shutil.copy2('/bin/busybox', fs/'bin/busybox')
    native = name == 'native'
    if not native:
        shutil.copy2(args.build/'runner', fs/'run')
        shutil.copy2(object_path or args.build/'closure.o', fs/'closure.o')
    script = '''#!/bin/busybox sh
/bin/busybox mount -t devtmpfs devtmpfs /dev
/bin/busybox mount -t proc proc /proc
/bin/busybox mount -t sysfs sysfs /sys
/bin/busybox uname -a
/bin/busybox dmesg -n 1
'''
    if not native:
        script += '/run '+('--load-only' if rejected is not None else '')+' > /execution.log 2>&1\nstatus=$?\n'
        for kind in ('execution', 'verifier'):
            script += f'echo {kind.upper()}_BEGIN\n/bin/busybox gzip -c /{kind}.log | /bin/busybox base64\necho {kind.upper()}_END\n'
        script += 'echo ASM_RC=$status\n'
    script += 'echo GUEST_DONE\n/bin/busybox sync\n/bin/busybox sleep 1\n/bin/busybox poweroff -f\n'
    (fs/'init').write_text(script)
    (fs/'init').chmod(0o755)
    listing = subprocess.check_output(['find', '.', '-print0'], cwd=fs)
    archive = subprocess.run(['cpio', '--null', '-o', '-H', 'newc', '--quiet'], input=listing,
                             cwd=fs, capture_output=True, check=True).stdout
    initrd = args.build/(name+'-initramfs.gz')
    initrd.write_bytes(gzip.compress(archive, compresslevel=1))
    argv = list(map(str, ['qemu-system-x86_64', '-enable-kvm', '-cpu', 'host', '-smp', '4',
        '-m', '2048', '-kernel', image, '-initrd', initrd, '-append',
        'console=ttyS0 loglevel=7 panic=-1 kunit.enable=0 init=/init', '-nographic', '-no-reboot']))
    commands.append(dict(name=name+'-kvm', argv=argv))
    (args.out/'commands.json').write_text(json.dumps(commands, indent=2)+'\n')
    path = args.out/(name+'-kvm.log')
    with path.open('w') as log:
        process = GuestProcess(argv, timeout=300, stdout=log, stderr=subprocess.STDOUT)
        try:
            deadline = time.monotonic()+300
            while process.poll() is None and time.monotonic()<deadline:
                if 'GUEST_DONE' in path.read_text():
                    process.shutdown()
                    break
                time.sleep(.2)
        finally:
            process.terminate()
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
    text = path.read_text()
    if native:
        lines = ['CASE '+line.split('FAULT_CASE ', 1)[1].strip()
                 for line in text.splitlines() if 'FAULT_CASE ' in line]
        (args.out/'native-cases.log').write_text('\n'.join(lines)+'\n')
        if 'GUEST_DONE' not in text:
            raise RuntimeError('native guest did not finish')
        return lines
    for kind in ('execution', 'verifier'):
        begin, end = kind.upper()+'_BEGIN', kind.upper()+'_END'
        if end in text:
            data = gzip.decompress(base64.b64decode(text.split(begin, 1)[1].split(end, 1)[0]))
            (args.out/(name+'-'+kind+'.log')).write_bytes(data)
    verdict = (args.out/(name+'-verifier.log')).read_text()
    if rejected is not None:
        if 'ASM_RC=1' not in text or rejected not in verdict:
            raise RuntimeError('expected stock rejection: '+name)
        return []
    if 'ASM_RC=0' not in text:
        raise RuntimeError('eBPF load or execution failed: '+name)
    return [line for line in (args.out/(name+'-execution.log')).read_text().splitlines()
            if line.startswith('CASE ')]


try:
    saved = (args.kernel_build/'kernel/ebpfos/.fault_loads.o.cmd').read_text().splitlines()[0]
    flags = shlex.split(saved.split(':=', 1)[1])
    flags[flags.index('-o')+1] = str(args.build/'driver.bc')
    flags[-1] = str(ROOT/'experiments/p-inline-asm/fault_load_driver.c')
    command('driver', flags, cwd=args.kernel_build)
    environment = dict(os.environ, EBPFOS_TYPE_BTF=str(args.admission_build/'vmlinux'))
    command('lift', ['opt-18', '-load-pass-plugin='+str(args.bindings),
        '-load-pass-plugin='+str(args.plugin),
        '-passes=ebpfos-koperation-bindings,p-x86-lower,default<O2>,p-x86-memory-lower,p-x86-require-lowered,verify',
        args.build/'driver.bc', '-o', args.build/'lifted.bc'], env=environment)
    command('lifted-ir', ['opt-18', '-S', args.build/'lifted.bc', '-o', args.out/'lifted.ll'])
    command('codegen', ['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj',
        args.build/'lifted.bc', '-o', args.build/'closure.o'])
    command('runner', ['clang-18', '-O2', '-static', '-I', ROOT/'kernel/tools/lib',
        '-I', ROOT/'kernel/tools/include', ROOT/'experiments/u-imports/write_closure_runner.c',
        '/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a', '-lelf', '-lz', '-lzstd',
        '-o', args.build/'runner'])
    native = guest('native', args.native_image)
    bpf = guest('bpf', args.admission_build/'arch/x86/boot/bzImage')
    # A seven-byte map cannot establish an eight-byte source footprint.
    source = '''#include <asm/word-at-a-time.h>
#define SEC(name) __attribute__((section(name),used))
struct request { unsigned function,seed; };
struct answer { int result; unsigned untouched; unsigned long values[4]; };
struct answer closure_answer SEC(".bss.answer");
unsigned char short_source[7] SEC(".data.short")={1,2,3,4,5,6,7};
SEC("syscall") int write_closure_driver(const struct request *request) {
 closure_answer.values[0]=load_unaligned_zeropad(short_source); return 0;
}
char closure_license[] SEC("license")="GPL";
'''
    (args.out/'short-source.c').write_text(source)
    short_flags = flags.copy()
    short_flags[short_flags.index('-o')+1] = str(args.build/'short.bc')
    short_flags[-1] = str(args.out/'short-source.c')
    command('short-driver', short_flags, cwd=args.kernel_build)
    command('short-lift', ['opt-18', '-load-pass-plugin='+str(args.bindings),
        '-load-pass-plugin='+str(args.plugin),
        '-passes=ebpfos-koperation-bindings,p-x86-lower,default<O2>,p-x86-memory-lower,p-x86-require-lowered,verify',
        args.build/'short.bc', '-o', args.build/'short-lifted.bc'], env=environment)
    command('short-codegen', ['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj',
        args.build/'short-lifted.bc', '-o', args.build/'short.o'])
    guest('short-source', args.admission_build/'arch/x86/boot/bzImage', args.build/'short.o',
          rejected='invalid access to map value')
    # Native supervisor MOVs cannot safely read userspace/null with SMAP.
    # The typed proof must reject this rather than borrowing probe-read's
    # more permissive failure behavior.
    null_source = source.replace(
        'unsigned char short_source[7] SEC(".data.short")={1,2,3,4,5,6,7};',
        'static void *const short_source=(void *)0;')
    (args.out/'null-source.c').write_text(null_source)
    null_flags = flags.copy()
    null_flags[null_flags.index('-o')+1] = str(args.build/'null.bc')
    null_flags[-1] = str(args.out/'null-source.c')
    command('null-driver', null_flags, cwd=args.kernel_build)
    command('null-lift', ['opt-18', '-load-pass-plugin='+str(args.bindings),
        '-load-pass-plugin='+str(args.plugin),
        '-passes=ebpfos-koperation-bindings,p-x86-lower,default<O2>,p-x86-memory-lower,p-x86-require-lowered,verify',
        args.build/'null.bc', '-o', args.build/'null-lifted.bc'], env=environment)
    command('null-codegen', ['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj',
        args.build/'null-lifted.bc', '-o', args.build/'null.o'])
    guest('null-source', args.admission_build/'arch/x86/boot/bzImage', args.build/'null.o',
          rejected='Possibly NULL pointer passed to trusted arg0')
    differences = [(a,b) for a,b in zip(native,bpf) if a != b]
    summary = dict(native_cases=len(native), bpf_cases=len(bpf), differences=len(differences),
        codegen_opt_level='default', ir_optimization='default<O2>',
        native_faults=sum(line.split()[3]=='1' for line in native),
        short_source='stock verifier rejected the eight-byte access to a seven-byte map',
        null_source='stock verifier rejected the numerical null source',
        scope='typed readable sources; type-3 and page-crossing type-20 recovery not exercised')
    (args.out/'summary.json').write_text(json.dumps(summary, indent=2)+'\n')
    (args.out/'differences.json').write_text(json.dumps(differences, indent=2)+'\n')
    for name in ('driver.bc', 'lifted.bc', 'closure.o'):
        shutil.copy2(args.build/name, args.out/name)
    if len(native)!=1024 or len(bpf)!=1024 or differences:
        raise RuntimeError('differential failed: '+str(summary))
    print(json.dumps(summary))
except Exception as error:
    (args.out/'failure.txt').write_text(str(error)+'\n')
    raise
