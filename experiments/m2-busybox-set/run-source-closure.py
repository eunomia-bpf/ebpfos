#!/usr/bin/env python3
"""Orchestrate an original-source closure test with existing C++ LLVM tools.

The fixture is C test code supplied explicitly; this script produces no IR,
source bodies, contracts or product entries. The current loader has two slots.
"""
import argparse
import base64
import gzip
import json
from pathlib import Path
import shlex
import shutil
import subprocess
import time
from canonical import digest,selection
from closure_evidence import cases

ROOT=Path(__file__).resolve().parents[2]
V=ROOT/'experiments/v-verifier'

def compare_runs(native,bpf,counts,state):
    expected={(i,seed) for i,count in enumerate(counts) for seed in range(count)}
    actual=cases(native); other=cases(bpf)
    if set(actual)!=expected or actual!=other:
        raise ValueError('missing/different paired source cases')
    if state:
        a=cases(native,'STATE',16); b=cases(bpf,'STATE',16)
        if set(a)!=expected or a!=b or any(len(words)!=40 for words in a.values()):
            raise ValueError('missing/different full-width forty-word source post-state')
    return len(expected)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root',action='append',required=True)
    p.add_argument('--source-global',action='append',default=[])
    p.add_argument('--type',action='append',default=[])
    p.add_argument('--fixture',type=Path,required=True)
    p.add_argument('--entry',required=True)
    p.add_argument('--cases',type=int,action='append',required=True)
    p.add_argument('--state',action='store_true')
    p.add_argument('--image',type=Path,required=True)
    p.add_argument('--image-source',type=Path,required=True,help='recorded build-source metadata for the execution image')
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--build',type=Path,default=ROOT/'.build/m2-source-closure')
    p.add_argument('--guest-memory',default='3072')
    args=p.parse_args();manifest,_=selection()
    if not 1<=len(args.root)<=2 or len(args.root)!=len(args.cases) or any(n<=0 for n in args.cases):
        p.error('one or two roots with a positive case count each required by this test loader')
    run=args.out.resolve();build=args.build.resolve();run.mkdir(parents=True,exist_ok=True);build.mkdir(parents=True,exist_ok=True)
    image=args.image.resolve();fixture=args.fixture.resolve();counts=args.cases+[0]*(2-len(args.cases))
    image_source=json.loads(args.image_source.read_text())
    if digest(image)!=image_source['image_sha256']:raise ValueError('execution image differs from recorded build')
    for key in ('ir','btf','image','config'):
        if digest(Path(manifest[key]))!=manifest[key+'_sha256']:raise ValueError('saved canonical input changed: '+key)
    commands=[]
    def command(label,argv):
        argv=list(map(str,argv));commands.append({'label':label,'argv':argv})
        (run/'commands.json').write_text(json.dumps(commands,indent=2)+'\n')
        with (run/(label+'.log')).open('w') as log:subprocess.run(argv,stdout=log,stderr=subprocess.STDOUT,check=True)
    def flags(*libs):
        return shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs',*libs],text=True))
    library=manifest['libbpf_static'];includes=['-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include']
    command('build-extractor',['clang++-18','-O2',*flags('core','irreader','bitwriter','transformutils'),'-std=c++17',*includes,V/'closure_tool.cpp',library,'-lelf','-lz','-lzstd','-o',build/'closure-tool'])
    command('build-mc',['clang++-18','-O2','-shared','-fPIC',*flags('core','passes','mc','mcparser','x86'),'-std=c++17',V/'closure_asm_pass.cpp','-Wl,-z,defs','-o',build/'closure_asm.so'])
    command('build-abi-debug',['clang++-18','-O2','-shared','-fPIC',*flags('core','passes'),'-std=c++17',ROOT/'tools/componentizer/abi_debug_pass.cpp','-Wl,-z,defs','-o',build/'abi_debug.so'])
    command('extract-source',['llvm-extract-18','--recursive',*['--func='+n for n in args.root],*['--glob='+n for n in args.source_global],manifest['ir'],'-o',build/'extracted.bc'])
    command('closure-and-types',[build/'closure-tool','--input',build/'extracted.bc',*[v for n in args.root for v in ('--root',n)],'--retain-members','--out',build/'closure.bc','--graph',run/'source-closure.tsv','--btf',manifest['btf'],'--header',build/'types.h',*[v for n in args.type for v in ('--type',n)]])
    command('lower-mc',['opt-18','-load-pass-plugin',build/'closure_asm.so','-passes=v-closure-asm,verify',build/'closure.bc','-o',build/'closure-bpf.bc'])
    command('build-driver',['clang-18','-target','bpf','-O2','-g','-fshort-wchar','-emit-llvm','-c','-I',build,fixture,'-o',build/'driver.bc'])
    command('link-driver',['llvm-link-18',build/'closure-bpf.bc',build/'driver.bc','-o',build/'linked.bc'])
    command('optimize',['opt-18','-passes=internalize,globaldce,default<O2>,verify','-internalize-public-api-list='+args.entry+',closure_license',build/'linked.bc','-o',build/'optimized.bc'])
    command('describe-final-abi',['opt-18','-load-pass-plugin',build/'abi_debug.so','-passes=ebpfos-abi-debug,verify',build/'optimized.bc','-o',build/'final.bc'])
    command('audit-final-closure',[build/'closure-tool','--input',build/'final.bc','--root',args.entry,'--out',build/'audit.bc','--graph',run/'final-closure.tsv'])
    command('emit-bpf',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',build/'final.bc','-o',build/'closure.o'])
    command('build-native-driver',['clang-18','-O2','-g','-fshort-wchar','-DNATIVE_ORACLE','-I',build,'-c',fixture,'-o',build/'oracle-driver.o'])
    command('build-native-closure',['clang-18','-O2','-c',build/'closure.bc','-o',build/'oracle-closure.o'])
    command('link-native',['clang-18','-static',build/'oracle-driver.o',build/'oracle-closure.o','-o',build/'oracle'])
    command('build-loader',['cc','-O2','-static',*includes,V/'list_closure_runner.c',library,'-lelf','-lz','-lzstd','-o',build/'runner'])
    for name in ('extracted.bc','closure.bc','closure-bpf.bc','final.bc','closure.o','types.h','oracle','runner'):
        shutil.copyfile(build/name,run/name)
    sources=[V/'closure_tool.cpp',V/'closure_asm_pass.cpp',V/'list_closure_runner.c',fixture,Path(__file__),ROOT/'tools/componentizer/abi_debug_pass.cpp',ROOT/'tools/componentizer/debug_linkage.h',ROOT/'tools/componentizer/plan/asm_lifter.h',ROOT/'tools/componentizer/plan/mc_bit_update.h']
    for path in sources:shutil.copyfile(path,run/path.name)
    identities={str(path):digest(path) for path in [*[Path(manifest[k]) for k in ('ir','btf','image','config','libbpf_static')],image,ROOT/'kernel/kernel/bpf/verifier.c',*sources]}
    (run/'input-identities.json').write_text(json.dumps(identities,indent=2)+'\n')
    image_source.update(image=str(image),canonical_load_separate=True)
    (run/'test-image-source.json').write_text(json.dumps(image_source,indent=2)+'\n')
    def guest(mode):
        fs=build/'rootfs'
        if fs.exists():shutil.rmtree(fs)
        for directory in ('bin','dev','proc','sys'):(fs/directory).mkdir(parents=True,exist_ok=True)
        shutil.copy2('/bin/busybox',fs/'bin/busybox');shutil.copyfile(build/('oracle' if mode=='native' else 'runner'),fs/'run');(fs/'run').chmod(0o755)
        if mode=='bpf':shutil.copyfile(build/'closure.o',fs/'closure.o')
        invocation='/run' if mode=='native' else '/run '+args.entry+' '+' '.join(map(str,counts))+(' --state' if args.state else '')
        init=fs/'init';init.write_text('''#!/bin/busybox sh
/bin/busybox mount -t devtmpfs devtmpfs /dev
/bin/busybox mount -t proc proc /proc
/bin/busybox uname -a
echo M2_SOURCE_CPUS=$(/bin/busybox nproc)
'''+invocation+'''
status=$?
if [ -f /verifier.log ]; then
 echo VERIFIER_BEGIN
 /bin/busybox gzip -c /verifier.log | /bin/busybox base64
 echo VERIFIER_END
fi
echo M2_SOURCE_RC=$status
while true; do /bin/busybox sleep 60; done
''');init.chmod(0o755)
        listing=subprocess.check_output(['find','.','-print0'],cwd=fs)
        cpio=subprocess.run(['cpio','--null','-o','-H','newc','--quiet'],input=listing,cwd=fs,stdout=subprocess.PIPE,stderr=subprocess.PIPE,check=True).stdout
        with (build/'initramfs.gz').open('wb') as out:subprocess.run(['gzip','-1'],input=cpio,stdout=out,check=True)
        argv=list(map(str,['qemu-system-x86_64','-enable-kvm','-cpu','host','-smp','4','-m',args.guest_memory,'-kernel',image,'-initrd',build/'initramfs.gz','-append','console=ttyS0 loglevel=3 panic=-1 kunit.enable=0 init=/init','-nographic','-no-reboot']))
        commands.append({'label':mode+'-kvm','argv':argv});(run/'commands.json').write_text(json.dumps(commands,indent=2)+'\n')
        log_path=run/(mode+'-kvm.log')
        with log_path.open('w') as log:
            process=subprocess.Popen(argv,stdout=log,stderr=subprocess.STDOUT);deadline=time.monotonic()+180
            try:
                while process.poll() is None and time.monotonic()<deadline:
                    if 'M2_SOURCE_RC=' in log_path.read_text():break
                    time.sleep(.2)
            finally:
                if process.poll() is None:
                    process.terminate()
                    try:process.wait(timeout=10)
                    except subprocess.TimeoutExpired:process.kill();process.wait()
        text=log_path.read_text()
        if mode=='bpf' and 'VERIFIER_BEGIN' in text and 'VERIFIER_END' in text:
            encoded=text.split('VERIFIER_BEGIN',1)[1].split('VERIFIER_END',1)[0]
            (run/'stock-verifier.log').write_bytes(gzip.decompress(base64.b64decode(encoded)))
        if 'M2_SOURCE_CPUS=4' not in text or 'M2_SOURCE_RC=0' not in text:raise ValueError(mode+' KVM test did not complete; raw failures retained')
        return text
    native=guest('native');bpf=guest('bpf');paired=compare_runs(native,bpf,counts,args.state)
    summary={'functions':args.root,'compiled':len(args.root),'admitted':len(args.root),'running':len(args.root),'cases':paired,'differences':0,'external_source_dependencies':0,'scope':'Private compiled caller and linked source globals; no concurrency, arbitrary caller, complete subsystem or switching claim.'}
    if args.state:summary.update(state_rows=paired,state_words_per_row=40,state_differences=0)
    (run/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    shutil.rmtree(build/'rootfs');(build/'initramfs.gz').unlink();print(json.dumps(summary),flush=True)

if __name__=='__main__':main()
