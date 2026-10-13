#!/usr/bin/env python3
"""Two scoped Linux cursor implementations and separate-native execution."""
import argparse
import csv
import gzip
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
ROOT=Path(__file__).resolve().parents[2];BUILD=ROOT/'.build/u-relative-cursors';RAW=ROOT/'results/u-relative-cursors-20261013'
KERNEL=ROOT/'.build/u-image-nonnull/image';PRODUCTS=ROOT/'.build/u-private-loop-progress/products-after'
def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path);value=importlib.util.module_from_spec(spec);sys.modules[name]=value;spec.loader.exec_module(value);return value
def command(label,args,env=None):
    result=subprocess.run(list(map(str,args)),capture_output=True,env=env)
    (RAW/(label+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=list(map(str,args)),rc=result.returncode)).encode()+b'\n'+result.stdout+result.stderr))
    result.check_returncode();return result.stdout.decode()
def sources():return list(csv.DictReader((BUILD/'source/functions-0.tsv').open(),delimiter='\t'))
def prepare():
    frozen=ROOT/'.build/u-cpu-pointer-stores/snapshot/experiments/wk-whole-kernel';sys.path.insert(0,str(frozen));wk=module('relative_wk',frozen/'run.py');wk.KERNEL_BUILD=KERNEL
    env=os.environ.copy();env['EBPFOS_TYPE_BTF']=str(KERNEL/'vmlinux')
    for row in sources():
        name=row['function'];source=BUILD/'source'/(row['id']+'.bc');out=BUILD/name;out.mkdir(exist_ok=True)
        stages=wk.stages(PRODUCTS,source,out);stage,plugins,passes=stages[0];stages[0]=(stage,[*plugins,'loop-counts'],'ebpfos-source-loop-progress,'+passes)
        stage,diagnostic,obj=wk.lower(PRODUCTS,source,out,RAW/(name+'-lower'),stages);assert obj,(stage,diagnostic)
        for arm,tool in [('before',ROOT/'.build/u-resume-null-checks/returning-steps'),('after',BUILD/'returning-steps')]:
            print(command(name+'-'+arm+'-cut',[tool,'--input',out/'types.bc','--function',name,'--quantum',16,'--out',out/(arm+'-steps.bc')]),flush=True)
            for kind in ['step','group']:
                target=out/(arm+'-'+kind);target.mkdir(exist_ok=True);label=name+'-'+arm+'-'+kind;entry=name+'.'+kind
                command(label+'-extract',['llvm-extract-18','--recursive','--func='+entry,out/(arm+'-steps.bc'),'-o',target/'unit.bc'])
                command(label+'-driver',[PRODUCTS/'driver','--input',target/'unit.bc','--entry',entry,'--btf',KERNEL/'vmlinux','--out',target/'driver.bc'],env)
                command(label+'-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',target/'driver.bc','-o',target/'driver.o'])
                command(label+'-fields',[PRODUCTS/'field-tool','--input',target/'driver.bc','--btf',KERNEL/'vmlinux','--table',target/'scalar','--load-table',target/'fields','--report',target/'sites'],env)
def guest(label,image,files,commands):
    helper=module('relative_guest',ROOT/'experiments/u-imports/atomic-retry-20261011.py');helper.BUILD=BUILD/'guests';helper.BUILD.mkdir(exist_ok=True);helper.RAW=RAW
    outputs=helper.guest(label,image,commands,files)
    for name,data in outputs.items():(RAW/(label+'-'+name+'.gz')).write_bytes(gzip.compress(data))
    return outputs
def scope():
    files=[(ROOT/'.build/u-log-quiet/loader','loader')];commands=['/bin/busybox mkdir -p /sys','/bin/busybox mount -t sysfs sysfs /sys']
    for name in ['strnlen','strcmp']:
        for arm in ['before','after']:
            for kind in ['step','group']:
                label=name+'-'+arm+'-'+kind;out=BUILD/name/(arm+'-'+kind)
                files.extend([(out/'driver.o',label+'.o'),(out/'fields',label+'.fields')]);commands.append(f'/loader /{label}.o /output/{label} /{label}.fields > /output/{label}-load.log 2>&1')
    outputs=guest('relative-scope',KERNEL/'arch/x86/boot/bzImage',files,'\n'.join(commands))
    for name,data in outputs.items():
        if name.endswith('.json'):print(name,data,flush=True)
def differential_prepare():
    command('diff-entry',['clang-18','-O2','-g','-target','bpf','-fshort-wchar','-emit-llvm','-c',ROOT/'tests/typed-kernel-memory/relative_cursor_entry.c','-o',BUILD/'entry.bc'])
    for arm in ['before','after']:
        command(arm+'-diff-link',['llvm-link-18',*[BUILD/name/(arm+'-steps.bc') for name in ['strnlen','strcmp']],BUILD/'entry.bc','-o',BUILD/(arm+'-linked.bc')])
        command(arm+'-diff-prune',['llvm-extract-18','--recursive','--func=relative_cursor_entry','--glob=relative_input','--glob=relative_license',BUILD/(arm+'-linked.bc'),'-o',BUILD/(arm+'-differential.bc')])
        command(arm+'-diff-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',BUILD/(arm+'-differential.bc'),'-o',BUILD/(arm+'-differential.o')])
    native=[]
    for row in sources():
        name=row['function'];path=BUILD/(name+'-native.o');renamed=BUILD/(name+'-native-renamed.o')
        command(name+'-native',['llc-18','-filetype=obj',BUILD/'source'/(row['id']+'.bc'),'-o',path])
        command(name+'-native-symbol',['llvm-objcopy-18','--redefine-sym',name+'=__u_native_'+name,path,renamed]);native.append(renamed)
    executor=ROOT/'tests/typed-kernel-memory/relative_cursor_execute.cpp';base=ROOT/'.build/u-core-cpu/kernel-source/tools'
    command('native-executor',['clang++-18','-O2','-static','-DNATIVE',executor,*native,'-o',BUILD/'native'])
    command('bpf-executor',['clang++-18','-O2','-static','-I',base/'lib','-I',base/'include','-I',base/'include/uapi',executor,base/'lib/bpf/libbpf.a','-lelf','-lz','-lzstd','-o',BUILD/'bpf'])
def differential(arm):
    image=Path('/workspaces/canonical/20261006-2d3e88d9f/image.bzImage') if arm=='native' else KERNEL/'arch/x86/boot/bzImage'
    files=[(BUILD/arm,'executor')]
    commands=[]
    if arm=='bpf':
        commands=['/bin/busybox mkdir -p /sys','/bin/busybox mount -t sysfs sysfs /sys']
        for variant in ['before','after']:
            files.append((BUILD/(variant+'-differential.o'),variant+'.o'))
            commands.extend([f'/executor /{variant}.o > /output/{variant}-execute.log 2>&1',f'echo $? > /output/{variant}-rc',f'/bin/busybox mv /output/verifier.log /output/{variant}-verifier.log'])
    else:commands=['/executor /program.o > /output/execute.log 2>&1','echo $? > /output/rc']
    outputs=guest('relative-'+arm,image,files,'\n'.join(commands))
    for variant in ['before','after'] if arm=='bpf' else ['']:
        prefix=variant+'-' if variant else '';print(arm,variant,outputs[prefix+'rc'],outputs[prefix+'execute.log'][-200:],flush=True);assert outputs[prefix+'rc'].strip()==b'0'
if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('phase',choices=['prepare','scope','diff-prepare','native','bpf']);args=parser.parse_args();BUILD.mkdir(exist_ok=True);RAW.mkdir(exist_ok=True)
    actions={'prepare':prepare,'scope':scope,'diff-prepare':differential_prepare};actions[args.phase]() if args.phase in actions else differential(args.phase)
