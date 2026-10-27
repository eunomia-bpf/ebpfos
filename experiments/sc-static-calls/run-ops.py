#!/usr/bin/env python3
"""Build an ops dispatch closure and compare separate native/eBPF KVM runs."""
import argparse
import base64
import csv
import gzip
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
from kvm_guest import GuestProcess
HERE = Path(__file__).resolve().parent


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--image', type=Path, required=True)
    p.add_argument('--plugin', type=Path)
    p.add_argument('--subprograms', type=Path)
    p.add_argument('--canonical', type=Path, default=Path('/workspaces/canonical/20261006-2d3e88d9f'))
    args = p.parse_args()
    run = args.out.resolve()
    build = run/'build'
    build.mkdir(parents=True, exist_ok=True)
    commands = []
    def command(label, argv, **kwargs):
        argv = list(map(str,argv))
        commands.append({'label': label, 'argv': argv})
        (run/'commands.json').write_text(json.dumps(commands,indent=2)+'\n')
        with (run/(label+'.log')).open('w') as log:
            subprocess.run(argv,cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,check=True,**kwargs)
    for compiler in ('clang','clang++','opt','llc'):
        command(compiler+'-version',[compiler,'--version'])
    fixture = ROOT/'tools/componentizer/indirect_calls/fixture.c'
    plugin = args.plugin.resolve() if args.plugin else build/'indirect.so'
    if not args.plugin: command('plugin',['python3', ROOT/'tools/compiler.py', 'static-calls', 'build',plugin])
    # Keep interprocedural immutable-object resolution for the product pass.
    # Ordinary function cleanup retains the source loops and memory effects.
    command('source-ir',['clang','-O1','-g','-Xclang','-disable-llvm-passes',
                         '-emit-llvm','-c',fixture,'-o',build/'source-initial.bc'])
    command('source-cleanup',['opt','-passes=function(sroa,early-cse,instcombine,simplifycfg),verify',
                              build/'source-initial.bc','-o',build/'source.bc'])
    command('source-btf',['clang','-target','bpf','-O1','-g','-c',fixture,'-o',build/'types.o'])
    env = {**os.environ,'EBPFOS_STATIC_CALL_BTF':str(build/'types.o'),
           'EBPFOS_FIELD_BINDINGS_OUT':str(run/'bindings.json')}
    command('lower',['opt','-load-pass-plugin='+str(plugin),'-passes=ebpfos-indirect-lower,verify',
                     build/'source.bc','-o',build/'lowered.bc'],env=env)
    command('driver',['clang','-target','bpf','-mcpu=v3','-O2','-g','-emit-llvm','-c',HERE/'ops_driver.c',
                      '-o',build/'driver.bc'])
    command('link',['llvm-link',build/'lowered.bc',build/'driver.bc','-o',build/'joined.bc'])
    command('splitter',['python3', str(ROOT / 'tools/compiler.py'), 'whole-kernel', 'build',build/'split'])
    command('split',[build/'split','--input',build/'joined.bc','--closure','--out',build/'units'])
    with (build/'units/functions.tsv').open() as stream:
        row = next(r for r in csv.DictReader(stream,delimiter='\t') if r['function']=='ops_driver')
    # The product unit retains source data. Internalize and eliminate unrelated
    # objects with LLVM; function-only extraction would drop mutable ops data.
    command('private',['opt','-passes=internalize,globaldce,verify','-internalize-public-api-list=ops_driver',
                       row['unit'],'-o',build/'private.bc'])
    flags = subprocess.check_output(['llvm-config','--cxxflags','--ldflags','--libs','core','passes'],text=True).split()
    subprograms = args.subprograms.resolve() if args.subprograms else build/'subprograms.so'
    if not args.subprograms:
        command('subprograms',['clang++','-shared','-fPIC',ROOT/'tools/componentizer/component_link/subprograms.cpp',
                           '-o',subprograms,*flags,'-Wl,-z,defs'])
    command('caller-context',['opt','-load-pass-plugin='+str(subprograms),
                              '-passes=ebpfos-component-subprograms,verify',build/'private.bc','-o',build/'ready.bc'])
    command('bpf',['llc','-mtriple=bpf','-mcpu=v3','-filetype=obj',build/'ready.bc','-o',build/'closure.o'])
    command('native',['clang','-O2','-static','-DNATIVE_ORACLE',fixture,HERE/'ops_driver.c','-o',build/'oracle'])
    command('runner',['clang++','-O2','-static','-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include',
                      HERE/'ops_runner.cpp',args.canonical/'libbpf-current-cc0b.a','-lelf','-lz','-lzstd','-o',build/'runner'])
    images = {'execution': args.image.resolve(), 'canonical_admission': args.canonical/'image.bzImage'}
    (run/'images.json').write_text(json.dumps({k:{'path':str(v),'sha256':hashlib.sha256(v.read_bytes()).hexdigest()}
                                             for k,v in images.items()},indent=2)+'\n')
    def guest(mode,image):
        fs = build/('rootfs-'+mode)
        for directory in ('bin','dev','proc','sys'):
            (fs/directory).mkdir(parents=True,exist_ok=True)
        shutil.copy2('/bin/busybox',fs/'bin/busybox')
        shutil.copy2(build/('oracle' if mode=='native' else 'runner'),fs/'run')
        if mode!='native': shutil.copy2(build/'closure.o',fs/'closure.o')
        (fs/'init').write_text('''#!/bin/busybox sh
/bin/busybox mount -t devtmpfs devtmpfs /dev
/bin/busybox mount -t proc proc /proc
/bin/busybox mount -t sysfs sysfs /sys
/bin/busybox uname -a
/run RUN_ARGUMENT
status=$?
if [ -f /verifier.log ]; then
  echo OPS_VERIFIER_BEGIN
  /bin/busybox gzip -c /verifier.log | /bin/busybox base64
  echo OPS_VERIFIER_END
fi
echo OPS_RC=$status
/bin/busybox sync
/bin/busybox sleep 1
/bin/busybox poweroff -f
'''.replace('RUN_ARGUMENT','--load-only' if mode=='canonical' else ''))
        (fs/'init').chmod(0o755)
        listing = subprocess.check_output(['find','.','-print0'],cwd=fs)
        archive = subprocess.run(['cpio','--null','-o','-H','newc','--quiet'],cwd=fs,
                                 input=listing,capture_output=True,check=True).stdout
        initramfs = build/(mode+'.cpio.gz')
        initramfs.write_bytes(gzip.compress(archive,compresslevel=1))
        argv = list(map(str,['qemu-system-x86_64','-enable-kvm','-cpu','host','-smp','4','-m','1024',
                            '-kernel',image,'-initrd',initramfs,'-append',
                            'console=ttyS0 loglevel=3 panic=-1 kunit.enable=0 init=/init','-nographic','-no-reboot']))
        commands.append({'label':mode+'-kvm','argv':argv})
        (run/'commands.json').write_text(json.dumps(commands,indent=2)+'\n')
        path = run/(mode+'-kvm.log')
        with path.open('w') as log:
            process = GuestProcess(argv,timeout=180,stdout=log,stderr=subprocess.STDOUT)
            deadline = time.monotonic()+180
            try:
                while process.poll() is None and time.monotonic()<deadline:
                    if 'OPS_RC=' in path.read_text(): break
                    time.sleep(.2)
            finally:
                process.shutdown()
        text = path.read_text()
        if 'OPS_VERIFIER_BEGIN' in text:
            encoded = text.split('OPS_VERIFIER_BEGIN',1)[1].split('OPS_VERIFIER_END',1)[0]
            (run/(mode+'-verifier.log')).write_bytes(gzip.decompress(base64.b64decode(encoded)))
        if 'OPS_RC=0' not in text: raise RuntimeError(f'{mode} failed: {path}')
        return [line.strip() for line in text.splitlines() if line.startswith('CASE ')]
    native = guest('native',images['execution'])
    bpf = guest('bpf',images['execution'])
    if len(native)!=9216 or native!=bpf: raise RuntimeError('ops observations differ or are missing')
    for line in bpf:
        _,function,seed,x,result,add,xor = line.split()
        function,seed,x,result,add,xor = map(int,(function,seed,x,result,add,xor))
        assert x==seed-256 and add==x+7 and xor==x^85
        if function==17:
            assert result==3*add
        elif function>=14:
            weighted=[x,3*(x+1),5*(x+2),7*(x+3),11*(x+4)]
            expected=sum(weighted) if function==14 else weighted[0]^weighted[1]^weighted[2]^weighted[3]^weighted[4]
            assert result==(-99 if function==16 else expected+500000)
        else:
            choice=0 if function==13 else function-10 if function>=10 else function-7 if function>=7 else function%3
            assert result==(3*xor if function==6 else -99 if choice==2 else 3*(xor if choice else add))
    guest('canonical',images['canonical_admission'])
    summary = {'fixture':'synthetic source ops-table closure','paired_cases':len(bpf),'differences':0,
               'choices':['immutable add','immutable xor','immutable NULL guard',
                          'stored add','stored xor','stored NULL guard','stack-initialized xor',
                          'callback argument add','callback argument xor','callback argument NULL guard',
                          'copied field add','copied field xor','copied field NULL guard',
                          'copy from known add object','five arguments add with effects',
                          'five arguments xor with effects','five arguments NULL guard',
                          'immutable callback through a real getter'],
               'canonical_stock_admission':True,'configured_source_credit_added':0,
               'live_component_republication_tested':False}
    (run/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps(summary,indent=2))


if __name__=='__main__': main()
