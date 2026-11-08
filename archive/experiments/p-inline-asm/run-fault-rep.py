#!/usr/bin/env python3
"""One decoded memory-instruction family in separate native/eBPF KVM guests."""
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

ROOT=Path(__file__).resolve().parents[2]


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--family',choices=('rep','store','stream','rdmsr','wrmsr','msr-default'),default='rep')
    for name in ('kernel-build','admission-build','native-image','plugin','bindings','lifter','build','out'):
        parser.add_argument('--'+name,type=Path,required=True)
    parser.add_argument('--compile-only',action='store_true',help='prepare only this family test object')
    parser.add_argument('--immediate-stores',action='store_true',help='store family: compare both signed immediate extremes at each width')
    args=argparse.Namespace(**{k:v.resolve() if isinstance(v,Path) else v
                              for k,v in vars(parser.parse_args()).items()})
    args.build.mkdir(parents=True,exist_ok=True);args.out.mkdir(parents=True,exist_ok=True)
    rdmsr=args.family=='rdmsr'
    wrmsr=args.family=='wrmsr'
    msr_default=args.family=='msr-default'
    msr=rdmsr or wrmsr or msr_default
    store=args.family in ('store','stream')
    streaming=args.family=='stream'
    if args.immediate_stores and args.family!='store':
        parser.error('--immediate-stores requires --family store')
    commands=[]

    def command(name,argv):
        argv=list(map(str,argv));commands.append(dict(name=name,argv=argv,cwd=str(args.kernel_build)))
        (args.out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n')
        with (args.out/(name+'.log')).open('wb') as log:
            subprocess.run(argv,cwd=args.kernel_build,env=dict(os.environ,
                EBPFOS_TYPE_BTF=str(args.admission_build/'vmlinux')),stdout=log,
                stderr=subprocess.STDOUT,check=True)

    def guest(name,image,object=None):
        fs=args.build/('rootfs-'+name)
        for directory in ('bin','dev','proc','sys'): (fs/directory).mkdir(parents=True,exist_ok=True)
        shutil.copyfile('/bin/busybox',fs/'bin/busybox');(fs/'bin/busybox').chmod(0o755)
        native=name=='native'
        if not native:
            shutil.copyfile(args.build/'runner',fs/'run');(fs/'run').chmod(0o755)
            shutil.copyfile(object or args.build/'closure.o',fs/'closure.o')
        script='''#!/bin/busybox sh
/bin/busybox mount -t devtmpfs devtmpfs /dev
/bin/busybox mount -t proc proc /proc
/bin/busybox mount -t sysfs sysfs /sys
/bin/busybox uname -a
/bin/busybox dmesg -n 1
'''
        if not native:
            script+='/run '+('--load-only' if object else '')+' > /execution.log 2>&1\nstatus=$?\n'
            for kind in ('execution','verifier'):
                script+=f'echo {kind.upper()}_BEGIN\n/bin/busybox gzip -c /{kind}.log | /bin/busybox base64\necho {kind.upper()}_END\n'
            script+='echo REP_RC=$status\n'
        script+='echo GUEST_DONE\n/bin/busybox sync\n/bin/busybox sleep 1\n/bin/busybox poweroff -f\n'
        (fs/'init').write_text(script);(fs/'init').chmod(0o755)
        listing=subprocess.check_output(['find','.','-print0'],cwd=fs)
        cpio=subprocess.run(['cpio','--null','-o','-H','newc','--quiet'],cwd=fs,
            input=listing,capture_output=True,check=True).stdout
        initrd=args.build/(name+'-initramfs.gz');initrd.write_bytes(gzip.compress(cpio,compresslevel=1))
        argv=list(map(str,['qemu-system-x86_64','-enable-kvm','-cpu','host','-smp','1' if wrmsr or msr_default else '2','-m','2048',
            '-kernel',image,'-initrd',initrd,'-append',
            'console=ttyS0 loglevel=7 panic=-1 kunit.enable=0 init=/init'+
            (' msr_default_native' if native and msr_default else ' wrmsr_native' if native and wrmsr else ' rdmsr_native' if native and rdmsr else ' fault_store_native' if native and store else ''),'-nographic','-no-reboot']))
        commands.append(dict(name=name+'-kvm',argv=argv))
        (args.out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n')
        path=args.out/(name+'-kvm.log')
        with path.open('w') as log:
            process=GuestProcess(argv, timeout=300,stdout=log,stderr=subprocess.STDOUT)
            try:
                deadline=time.monotonic()+300
                while process.poll() is None and time.monotonic()<deadline:
                    if 'GUEST_DONE' in path.read_text():process.shutdown(); break
                    time.sleep(.2)
            finally:
                process.terminate()
                try:process.wait(timeout=10)
                except subprocess.TimeoutExpired:process.kill();process.wait()
        text=path.read_text()
        if 'GUEST_DONE' not in text:raise RuntimeError(name+' did not finish')
        if native:
            prefix='MSR_DEFAULT_CASE ' if msr_default else 'WRMSR_CASE ' if wrmsr else 'RDMSR_CASE ' if rdmsr else 'STORE_CASE ' if store else 'REP_CASE '
            cases=['CASE '+line.split(prefix,1)[1].strip() for line in text.splitlines() if prefix in line]
            (args.out/'native-cases.log').write_text('\n'.join(cases)+'\n');return cases
        for kind in ('execution','verifier'):
            begin,end=kind.upper()+'_BEGIN',kind.upper()+'_END'
            data=gzip.decompress(base64.b64decode(text.split(begin,1)[1].split(end,1)[0]))
            (args.out/(name+'-'+kind+'.log')).write_bytes(data)
        if object:
            failure=(args.out/(name+'-verifier.log')).read_text()
            if 'REP_RC=1' not in text or not any(x in failure for x in ('invalid access to map value','type=scalar expected=','Possibly NULL pointer passed to trusted arg0','Possibly NULL pointer passed to trusted arg1')):
                raise RuntimeError('expected typed footprint rejection: '+name)
            return []
        if 'REP_RC=0' not in text:raise RuntimeError('eBPF load/execution failed')
        return [line for line in (args.out/(name+'-execution.log')).read_text().splitlines() if line.startswith('CASE ')]

    saved=(args.kernel_build/('kernel/ebpfos/.fault_stores.o.cmd' if store else 'kernel/ebpfos/.fault_rep.o.cmd')).read_text().splitlines()[0]
    flags=shlex.split(saved.split(':=',1)[1]);flags[flags.index('-o')+1]=str(args.build/'driver.bc')
    flags[-1]=str(ROOT/'experiments/p-inline-asm'/('msr_default_driver.c' if msr_default else 'wrmsr_driver.c' if wrmsr else 'rdmsr_driver.c' if rdmsr else 'fault_store_driver.c' if store else 'fault_rep_driver.c'))
    if streaming:flags.insert(1,'-DSTREAMING_STORES')
    if args.immediate_stores:flags.insert(1,'-DIMMEDIATE_STORES')
    command('driver',flags)
    command('bind',['opt-18','-load-pass-plugin='+str(args.bindings),
        '-passes=ebpfos-koperation-bindings,verify',args.build/'driver.bc','-o',args.build/'bound.bc'])
    (args.build/'symbols.txt').write_text('copy_mc_enhanced_fast_string\n')
    if not store and not msr:
        command('file-lift',[args.lifter,args.build/'bound.bc',args.kernel_build/'arch/x86/lib/copy_mc_64.o',
            args.build/'symbols.txt',args.build/'file.bc',args.out/'file-report.json',
            '--features','/workspaces/canonical/20261006-2d3e88d9f/feature-bits.tsv'])
    else:shutil.copyfile(args.build/'bound.bc',args.build/'file.bc')
    passes='p-x86-lower,default<O2>,p-x86-memory-lower,p-x86-require-lowered,verify'
    command('lift',['opt-18','-load-pass-plugin='+str(args.plugin),
        '-internalize-public-api-list=write_closure_driver,closure_license,closure_answer',
        '-passes=internalize,'+passes,
        args.build/'file.bc','-o',args.build/'lifted.bc'])
    command('ir',['opt-18','-S',args.build/'lifted.bc','-o',args.out/'lifted.ll'])
    command('codegen',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',
        args.build/'lifted.bc','-o',args.build/'closure.o'])
    command('runner',['clang-18','-O2','-static','-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include',
        ROOT/'experiments/u-imports/write_closure_runner.c',
        '/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a','-lelf','-lz','-lzstd','-o',args.build/'runner'])
    if args.compile_only:
        print(args.family+' family object compiled; admission and execution unmeasured')
        return
    native=guest('native',args.native_image)
    bpf=guest('bpf',args.admission_build/'arch/x86/boot/bzImage')
    for short in (() if store or msr else ('source','destination')):
        source=fr'''#include <asm/asm.h>
#define SEC(name) __attribute__((section(name),used))
unsigned char source[{7 if short=='source' else 8}] SEC(".data.source")={{1}};
unsigned char destination[{7 if short=='destination' else 8}] SEC(".data.destination")={{0}};
SEC("syscall") int write_closure_driver(void *context) {{
 void *dest=destination; const void *src=source; unsigned long count=8;
 asm volatile("1: rep movsb\n2:\n" _ASM_EXTABLE_TYPE(1b,2b,EX_TYPE_UACCESS)
 : "+D"(dest), "+S"(src), "+c"(count) : : "memory"); return count;
}}
char closure_license[] SEC("license")="GPL";
'''
        name='short-'+short;(args.out/(name+'.c')).write_text(source)
        cflags=flags.copy();cflags[cflags.index('-o')+1]=str(args.build/(name+'.bc'));cflags[-1]=str(args.out/(name+'.c'))
        command(name+'-compile',cflags)
        command(name+'-lift',['opt-18','-load-pass-plugin='+str(args.bindings),'-load-pass-plugin='+str(args.plugin),
            '-passes=ebpfos-koperation-bindings,'+passes,args.build/(name+'.bc'),'-o',args.build/(name+'-lifted.bc')])
        command(name+'-codegen',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',
            args.build/(name+'-lifted.bc'),'-o',args.build/(name+'.o')])
        guest(name,args.admission_build/'arch/x86/boot/bzImage',args.build/(name+'.o'))
    if store:
        for width,suffix,part,null in (((32,'l','k',False),(64,'q','q',False),(64,'q','q',True)) if streaming else
                                     ((16,'w','w',False),(32,'l','k',False),(64,'q','q',False),(8,'b','b',True))):
            name=('null-' if null else 'short-')+'destination-'+str(width)
            source=fr'''#include <asm/asm.h>
#define SEC(name) __attribute__((section(name),used))
unsigned char destination[{width//8-1 if width!=8 else 1}] SEC(".data.destination")={{0}};
SEC("syscall") int write_closure_driver(void *context) {{
 unsigned long value=1; void *target={'0' if width==8 or null else 'destination'};
 asm goto volatile("1:{'movnti' if streaming else 'mov'+suffix} {'$17' if args.immediate_stores else '%'+part+'1'},%0\n" _ASM_EXTABLE_TYPE(1b,%l{1 if args.immediate_stores else 2},3)
 : "=m"(*((unsigned {'char' if width==8 else 'short' if width==16 else 'int' if width==32 else 'long'} *)target)) : {'' if args.immediate_stores else '"r"(value)'} : "memory" : failed);
 return 0;
failed:return 0;
}}
char closure_license[] SEC("license")="GPL";
'''
            (args.out/(name+'.c')).write_text(source)
            cflags=flags.copy();cflags[cflags.index('-o')+1]=str(args.build/(name+'.bc'));cflags[-1]=str(args.out/(name+'.c'))
            command(name+'-compile',cflags)
            command(name+'-lift',['opt-18','-load-pass-plugin='+str(args.bindings),'-load-pass-plugin='+str(args.plugin),
                '-passes=ebpfos-koperation-bindings,'+passes,args.build/(name+'.bc'),'-o',args.build/(name+'-lifted.bc')])
            command(name+'-codegen',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',
                args.build/(name+'-lifted.bc'),'-o',args.build/(name+'.o')])
            guest(name,args.admission_build/'arch/x86/boot/bzImage',args.build/(name+'.o'))
        for width,suffix,part in (() if streaming or args.immediate_stores else ((16,'w','w'),(32,'l','k'),(64,'q','q'),(8,'b','b'))):
            name='short-source-'+str(width)
            source=fr'''#include <asm/asm.h>
#define SEC(name) __attribute__((section(name),used))
unsigned char source[{width//8-1 if width!=8 else 1}] SEC(".data.source")={{1}};
SEC("syscall") int write_closure_driver(void *context) {{
 unsigned long value=1; unsigned char carry;
 void *target={'0' if width==8 else 'source'};
 asm goto volatile("stc;1:mov{suffix} %2,%{part}1\n" _ASM_EXTABLE_TYPE(1b,%l4,3)
 : "=@ccc"(carry), "+r"(value)
 : "m"(*((unsigned {'char' if width==8 else 'short' if width==16 else 'int' if width==32 else 'long'} *)target)) : "memory" : failed);
 return carry;
failed:return value;
}}
char closure_license[] SEC("license")="GPL";
'''
            (args.out/(name+'.c')).write_text(source)
            cflags=flags.copy();cflags[cflags.index('-o')+1]=str(args.build/(name+'.bc'));cflags[-1]=str(args.out/(name+'.c'))
            command(name+'-compile',cflags)
            command(name+'-lift',['opt-18','-load-pass-plugin='+str(args.bindings),'-load-pass-plugin='+str(args.plugin),
                '-passes=ebpfos-koperation-bindings,'+passes,args.build/(name+'.bc'),'-o',args.build/(name+'-lifted.bc')])
            command(name+'-codegen',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',
                args.build/(name+'-lifted.bc'),'-o',args.build/(name+'.o')])
            guest(name,args.admission_build/'arch/x86/boot/bzImage',args.build/(name+'.o'))
    differences=[(a,b) for a,b in zip(native,bpf) if a!=b]
    if wrmsr:
        for line in native+bpf:
            _,function,seed,carry,flags,low,high,error,index=line.split()
            function,seed,carry,flags,low,high,error,index=map(int,(function,seed,carry,flags,low,high,error,index))
            fault=seed&1
            expected_error=(1<<64)-5 if fault else 0 if function else 0xa5a5ffff00000000^seed
            if (flags&~1 or error!=expected_error or
                    carry!=int(bool(fault or not function)) or (flags&1)!=int(not fault)):
                raise RuntimeError('safe WRMSR state mismatch: '+line)
    if msr_default:
        for line in native+bpf:
            _,function,seed,carry,flags,low,high,error,index=line.split()
            function,seed,carry,flags,low,high,error,index=map(int,(function,seed,carry,flags,low,high,error,index))
            fault=seed&1
            if (flags&~1 or error!=(0xfffffffb if fault else 0) or carry!=fault or
                    (flags&1)!=(int(not(seed&2)) if fault else 1)):
                raise RuntimeError('default MSR state mismatch: '+line)
    summary=dict(native_cases=len(native),bpf_cases=len(bpf),differences=len(differences),
        scope='RDMSR/WRMSR default recovery, full AX/DX preserved on fault, original 32-bit error fixup and flags; TSC_AUX restored, stable reads and invalid MSR faults, one guest CPU' if msr_default else 'safe WRMSR success/fault, original register/error and flags; TSC_AUX restored, invalid MSR faults, one guest CPU' if wrmsr else 'safe RDMSR success/fault, full result/error registers and preserved source flags; stable MSRs only' if rdmsr else 'MOVNTI32/64 + SFENCE, typed destinations; faults and concurrent ordering untested' if streaming else 'valid typed MOV sources/destinations; recovery untested' if store else 'valid typed sources/destinations; partial fault and MCE recovery untested',
        controls='MC controls for handler data, register overlap and missing image descriptor' if msr else 'stock undersized/null destination rejection' if streaming or args.immediate_stores else 'stock undersized/null source and destination rejection' if store else 'stock source and destination bounds rejection',image_admission_delta='unmeasured')
    if args.immediate_stores:
        summary['scope']='MOV immediate stores: exact byte spans, imm32 sign-extension to 64 bits, preserved carry and source value; recovery untested'
    (args.out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    (args.out/'differences.json').write_text(json.dumps(differences,indent=2)+'\n')
    for name in ('driver.bc','file.bc','lifted.bc','closure.o'):shutil.copyfile(args.build/name,args.out/name)
    if len(native)!=1024 or len(bpf)!=1024 or differences:raise RuntimeError('REP differential mismatch')
    print(json.dumps(summary))


if __name__=='__main__':main()
