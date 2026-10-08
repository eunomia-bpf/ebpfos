#!/usr/bin/env python3
"""Instruction descriptor discovery: real BTF checks and separate KVM oracles."""
import argparse
import base64
import gzip
import hashlib
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import tarfile
import time

ROOT = Path(__file__).resolve().parents[2]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--assembly', type=Path, required=True)
parser.add_argument('--bindings', type=Path, required=True)
parser.add_argument('--build', type=Path, required=True)
parser.add_argument('--out', type=Path, required=True)
parser.add_argument('--test-kernel', type=Path, required=True)
parser.add_argument('--admission-kernel', type=Path,
    help='Use this kernel build for admission when testing newly added L1 descriptors; the native oracle remains canonical')
parser.add_argument('--canonical', type=Path, default=Path('/workspaces/canonical/20261006-2d3e88d9f'))
parser.add_argument('--source', type=Path, default=ROOT/'tools/componentizer/idioms/fixtures/x86_descriptor_bindings.c')
parser.add_argument('--value-words', type=int, default=5)
parser.add_argument('--cpu-instances', type=int, default=1)
parser.add_argument('--passes', default='ebpfos-koperation-bindings,p-x86-lower,default<O2>,verify')
parser.add_argument('--plugin', type=Path, action='append', default=[])
parser.add_argument('--source-cc-arg', action='append', default=[])
parser.add_argument('--link-bitcode', type=Path, action='append', default=[])
parser.add_argument('--family', default='CPUID and PUSHF64 IF/fixed-bit reads')
parser.add_argument('--readonly-control', type=Path,
    help='Optional source control whose memory effect must reject a read-only map')
parser.add_argument('--scalar-control', type=Path,
    help='Optional source control whose raw address must not become a memory capability')
args = parser.parse_args()
build, out = args.build.resolve(), args.out.resolve()
build.mkdir(parents=True, exist_ok=True)
out.mkdir(parents=True, exist_ok=True)
commands = []

def run(label, argv, **kwargs):
    argv = list(map(str, argv))
    commands.append(dict(label=label, argv=argv))
    (out/'commands.json').write_text(json.dumps(commands, indent=2)+'\n')
    with (out/(label+'.log')).open('wb') as log:
        subprocess.run(argv, stdout=log, stderr=subprocess.STDOUT, check=True, **kwargs)

def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1 << 20), b''): h.update(block)
    return h.hexdigest()

def guest(mode, image, readonly_rejection=False, scalar_rejection=False):
    fs = build/('fs-'+mode)
    for directory in ('bin','dev','proc','sys'): (fs/directory).mkdir(parents=True, exist_ok=True)
    shutil.copy2('/bin/busybox', fs/'bin/busybox')
    shutil.copy2(build/('oracle' if mode=='native' else 'runner'), fs/'run')
    if mode!='native': shutil.copy2(build/(mode+'.o'), fs/'closure.o')
    command = '/run --load-only' if mode in ('canonical','readonly') else '/run'
    (fs/'init').write_text('''#!/bin/busybox sh
/bin/busybox mount -t devtmpfs devtmpfs /dev
/bin/busybox mount -t proc proc /proc
/bin/busybox mount -t sysfs sysfs /sys
/bin/busybox uname -a
echo U_CPUS=$(/bin/busybox nproc)
COMMAND > /execution.log 2>&1
status=$?
echo EXECUTION_BEGIN
/bin/busybox gzip -c /execution.log | /bin/busybox base64
echo EXECUTION_END
if [ -f /verifier.log ]; then
 echo VERIFIER_BEGIN
 /bin/busybox gzip -c /verifier.log | /bin/busybox base64
 echo VERIFIER_END
fi
echo U_DIFF_RC=$status
while true; do /bin/busybox sleep 60; done
'''.replace('COMMAND', command))
    (fs/'init').chmod(0o755)
    listing = subprocess.check_output(['find','.','-print0'], cwd=fs)
    archive = subprocess.run(['cpio','--null','-o','-H','newc','--quiet'],
        cwd=fs, input=listing, capture_output=True, check=True).stdout
    initrd = build/(mode+'-initramfs.gz')
    initrd.write_bytes(gzip.compress(archive, compresslevel=1))
    argv = list(map(str, ['qemu-system-x86_64','-enable-kvm','-cpu','host','-smp','4',
        '-m','2048','-kernel',image,'-initrd',initrd,'-append',
        'console=ttyS0 loglevel=3 panic=-1 kunit.enable=0 init=/init','-nographic','-no-reboot']))
    commands.append(dict(label=mode+'-kvm', argv=argv))
    (out/'commands.json').write_text(json.dumps(commands, indent=2)+'\n')
    path = out/(mode+'-kvm.log')
    with path.open('w') as log:
        process = subprocess.Popen(argv, stdout=log, stderr=subprocess.STDOUT)
        try:
            deadline = time.monotonic()+180
            while process.poll() is None and time.monotonic()<deadline:
                if 'U_DIFF_RC=' in path.read_text(): break
                time.sleep(.2)
        finally:
            if process.poll() is None: process.terminate()
            try: process.wait(timeout=10)
            except subprocess.TimeoutExpired: process.kill(); process.wait()
    text = path.read_text()
    for kind in ('EXECUTION','VERIFIER'):
        if kind+'_END' in text:
            data = gzip.decompress(base64.b64decode(text.split(kind+'_BEGIN',1)[1].split(kind+'_END',1)[0]))
            (out/(mode+'-'+kind.lower()+'.log')).write_bytes(data)
    if readonly_rejection or scalar_rejection:
        verdict = (out/(mode+'-verifier.log')).read_text()
        expected = "invalid mem access 'scalar'" if scalar_rejection else 'write into map forbidden'
        if 'U_CPUS=4' not in text or 'U_DIFF_RC=1' not in text or expected not in verdict:
            raise RuntimeError('memory capability control did not reject as expected: '+str(path))
        return []
    if 'U_CPUS=4' not in text or 'U_DIFF_RC=0' not in text:
        raise RuntimeError(mode+' guest failed: '+str(path))
    return [line for line in (out/(mode+'-execution.log')).read_text().splitlines() if line.startswith('CASE ')]

source = args.source.resolve()
try:
    run('driver', ['clang-18','-O2','-g','-emit-llvm','-c',*args.source_cc_arg,source,'-o',build/'driver.bc'])
    if args.link_bitcode:
        linked = build/'linked-driver.bc'
        run('original-bodies', ['llvm-link-18',build/'driver.bc',
            *['--override='+str(unit.resolve()) for unit in args.link_bitcode],'-o',linked])
        shutil.move(linked, build/'driver.bc')
    if args.link_bitcode:
        run('native-driver', ['clang-18','-O2','-g','-DNATIVE_ORACLE','-emit-llvm','-c',*args.source_cc_arg,source,'-o',build/'native-driver.bc'])
        run('native-bodies', ['llvm-link-18',build/'native-driver.bc',
            *['--override='+str(unit.resolve()) for unit in args.link_bitcode],'-o',build/'native-linked.bc'])
        run('native', ['clang-18','-O2','-static',build/'native-linked.bc','-o',build/'oracle'])
    else:
        run('native', ['clang-18','-O2','-g','-static','-DNATIVE_ORACLE',*args.source_cc_arg,source,'-o',build/'oracle'])
    run('runner', ['clang-18','-O2','-static','-DWRITE_VALUE_WORDS='+str(args.value_words),
        '-DWRITE_CPU_INSTANCES='+str(args.cpu_instances),
        '-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include',
        ROOT/'experiments/u-imports/write_closure_runner.c',args.canonical/'libbpf-current-cc0b.a',
        '-lelf','-lz','-lzstd','-o',build/'runner'])
    admission_btf = args.admission_kernel/'vmlinux' if args.admission_kernel else args.canonical/'vmlinux.btf'
    admission_image = args.admission_kernel/'arch/x86/boot/bzImage' if args.admission_kernel else args.canonical/'image.bzImage'
    for mode, btf in [('canonical',admission_btf),('bpf',args.test_kernel/'vmlinux')]:
        env = dict(os.environ, EBPFOS_TYPE_BTF=str(btf), P_X86_TABLE=str(args.canonical/'p-source-table.tsv'))
        run(mode+'-lift', ['opt-18','-load-pass-plugin='+str(args.bindings.resolve()),
            '-load-pass-plugin='+str(args.assembly.resolve()),
            *['-load-pass-plugin='+str(plugin.resolve()) for plugin in args.plugin],
            '-passes='+args.passes,
            build/'driver.bc','-o',build/(mode+'.bc')], env=env)
        run(mode+'-codegen', ['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',
            build/(mode+'.bc'),'-o',build/(mode+'.o')])
    native = guest('native', args.canonical/'image.bzImage')
    guest('canonical', admission_image)
    bpf = guest('bpf', args.test_kernel/'arch/x86/boot/bzImage')
    cases = 1024*args.cpu_instances
    if len(native)!=cases or native!=bpf: raise RuntimeError(args.family+' differential mismatch')
    if args.readonly_control or args.scalar_control:
        if args.readonly_control and args.scalar_control:
            raise ValueError('choose one memory capability control per invocation')
        control = args.readonly_control or args.scalar_control
        run('readonly-driver', ['clang-18','-O2','-g','-emit-llvm','-c',
            control.resolve(),'-o',build/'readonly.bc'])
        env = dict(os.environ, EBPFOS_TYPE_BTF=str(admission_btf),
            P_X86_TABLE=str(args.canonical/'p-source-table.tsv'))
        run('readonly-lift', ['opt-18','-load-pass-plugin='+str(args.bindings.resolve()),
            '-load-pass-plugin='+str(args.assembly.resolve()),
            *['-load-pass-plugin='+str(plugin.resolve()) for plugin in args.plugin],
            '-passes='+args.passes,build/'readonly.bc','-o',build/'readonly-lowered.bc'], env=env)
        run('readonly-codegen', ['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',
            build/'readonly-lowered.bc','-o',build/'readonly.o'])
        guest('readonly', admission_image, readonly_rejection=bool(args.readonly_control),
            scalar_rejection=bool(args.scalar_control))
        shutil.copy2(control, out/control.name)
        shutil.copy2(build/'readonly.o', out/'readonly.o')
    inputs = dict(canonical_btf=args.canonical/'vmlinux.btf', canonical_image=args.canonical/'image.bzImage',
        admission_btf=admission_btf, admission_image=admission_image,
        execution_btf=args.test_kernel/'vmlinux', execution_image=args.test_kernel/'arch/x86/boot/bzImage',
        verifier_source=ROOT/'kernel/kernel/bpf/verifier.c')
    (out/'summary.json').write_text(json.dumps(dict(paired_cases=cases, mismatches=0,
        family=args.family, kvm_cpus=4, canonical_stock_admission=not bool(args.admission_kernel),
        matching_image_stock_admission=True,
        readonly_write_rejected=bool(args.readonly_control),
        scalar_dereference_rejected=bool(args.scalar_control),
        whole_image_admission_delta=None,
        inputs={k:dict(path=str(v),sha256=digest(v)) for k,v in inputs.items()}), indent=2)+'\n')
    for path in (source, build/'canonical.o', build/'bpf.o'):
        shutil.copy2(path, out/path.name)
finally:
    with tarfile.open(str(out)+'.tar.gz','w:gz') as archive: archive.add(out, arcname=out.name)
    for mode in ('native','canonical','bpf','readonly'):
        shutil.rmtree(build/('fs-'+mode), ignore_errors=True)
        (build/(mode+'-initramfs.gz')).unlink(missing_ok=True)
