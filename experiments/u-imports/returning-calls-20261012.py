#!/usr/bin/env python3
"""Scoped returning-call compiler checks; native Linux is a separate guest."""
import argparse
import gzip
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[2]
BUILD=ROOT/'.build/u-returning-calls'
RAW=ROOT/'results/u-returning-calls-20261012'
KERNEL=ROOT/'.build/u-image-nonnull/image'
PRODUCTS=ROOT/'.build/u-clock-regression/products'

def command(label,argv,env=None):
    result=subprocess.run(list(map(str,argv)),capture_output=True,env=env)
    (RAW/(label+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=list(map(str,argv)),rc=result.returncode)).encode()+b'\n'+result.stdout+result.stderr))
    result.check_returncode();return result.stdout.decode()

def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path);value=importlib.util.module_from_spec(spec)
    sys.modules[name]=value;spec.loader.exec_module(value);return value

def guest(label,image,files,commands):
    helper=module('returning_call_guest',ROOT/'experiments/u-imports/atomic-retry-20261011.py')
    helper.BUILD=BUILD/'guests';helper.BUILD.mkdir(exist_ok=True);helper.RAW=RAW
    outputs=helper.guest(label,image,commands,files)
    for name,data in outputs.items():(RAW/(label+'-'+name+'.gz')).write_bytes(gzip.compress(data))
    return outputs

def prepare(reuse_source=False):
    out=BUILD/'differential';out.mkdir(exist_ok=True)
    fixture=module('returning_call_fixture',ROOT/'tools/componentizer/whole_kernel/test_returning_calls.py')
    if not reuse_source:
        (out/'source.c').write_text(fixture.SOURCE)
        command('diff-source',['clang-18','-O1','-g','-target','bpf','-ffreestanding','-emit-llvm','-c',out/'source.c','-o',out/'source.bc'])
    current=out/'source.bc';frame=None
    for name,children in [('outer',['middle','leaf','signed_leaf','void_leaf']),('once',['leaf']),('output_parent',['output_leaf'])]:
        after=out/(name+'.bc');arguments=[BUILD/'returning-steps','--input',current,'--function',name,'--quantum',16,'--out',after]
        for child in children:arguments+=['--callee',child]
        text=command('diff-cut-'+name,arguments);print(text,flush=True)
        if name=='once':frame=next(line.split(',') for line in text.splitlines() if line.startswith('call_frame,once,'))
        current=after
    command('diff-entry',['clang-18','-O2','-g','-target','bpf','-emit-llvm','-c',ROOT/'tests/typed-kernel-memory/returning_call_entry.c','-o',out/'entry.bc'])
    command('diff-link',['llvm-link-18',current,out/'entry.bc','-o',out/'linked.bc'])
    command('diff-prune',['llvm-extract-18','--recursive','--func=returning_entry','--glob=returning_license','--glob=effects','--glob=capture','--glob=returning_input',out/'linked.bc','-o',out/'program.bc'])
    command('diff-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',out/'program.bc','-o',out/'program.o'])
    command('negative-entry',['clang-18','-O2','-g','-target','bpf','-DRETURNING_BAD_NONNULL_CALL','-emit-llvm','-c',ROOT/'tests/typed-kernel-memory/returning_call_entry.c','-o',out/'negative-entry.bc'])
    command('negative-link',['llvm-link-18',current,out/'negative-entry.bc','-o',out/'negative-linked.bc'])
    command('negative-prune',['llvm-extract-18','--recursive','--func=returning_entry','--glob=returning_license','--glob=effects','--glob=capture','--glob=returning_input',out/'negative-linked.bc','-o',out/'negative-program.bc'])
    command('negative-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',out/'negative-program.bc','-o',out/'negative-program.o'])
    command('native-source',['clang-18','-O1','-g','-emit-llvm','-c',out/'source.c','-o',out/'native.bc'])
    command('native-object',['llc-18','-filetype=obj',out/'native.bc','-o',out/'native.o'])
    executor=ROOT/'tests/typed-kernel-memory/returning_loop_execute.cpp'
    command('native-executor',['clang++-18','-O2','-static','-DNATIVE','-DRETURNING_CALLS',executor,out/'native.o','-o',out/'native'])
    base=ROOT/'.build/u-core-cpu/kernel-source/tools'
    command('bpf-executor',['clang++-18','-O2','-static','-DRETURNING_CALLS','-DRETURNING_CHILD_OFFSET='+frame[3],
        '-DRETURNING_CHILD_BYTES='+frame[4],'-DRETURNING_PARENT_PHASE='+frame[5],'-I',base/'lib','-I',base/'include','-I',base/'include/uapi',
        executor,base/'lib/bpf/libbpf.a','-lelf','-lz','-lzstd','-o',out/'bpf'])

def differential(arm):
    out=BUILD/'differential'
    image=Path('/workspaces/canonical/20261006-2d3e88d9f/image.bzImage') if arm=='native' else KERNEL/'arch/x86/boot/bzImage'
    files=[(out/arm,'executor')]
    if arm=='bpf':files += [(out/'program.o','program.o'),(out/'negative-program.o','negative.o'),(ROOT/'.build/u-log-quiet/loader','loader')]
    commands='/bin/busybox mkdir -p /sys\n/bin/busybox mount -t sysfs sysfs /sys\n' if arm=='bpf' else ''
    if arm=='bpf':commands += '/loader /negative.o /output/negative > /output/negative-load.log 2>&1\n'
    outputs=guest('calls-'+arm,image,files,commands+'/executor /program.o > /output/execute.log 2>&1\necho $? > /output/rc')
    print(arm,outputs['rc'],outputs['execute.log'][-500:],flush=True)
    assert outputs['rc'].strip()==b'0'
    if arm=='bpf':assert json.loads(outputs['negative.json'])['rc']<0

def scope():
    frozen=ROOT/'.build/u-cpu-pointer-stores/snapshot/experiments/wk-whole-kernel'
    sys.path.insert(0,str(frozen));wk=module('returning_calls_wk',frozen/'run.py');wk.KERNEL_BUILD=KERNEL
    env=os.environ.copy();env['EBPFOS_TYPE_BTF']=str(KERNEL/'vmlinux')
    files=[(ROOT/'.build/u-log-quiet/loader','loader')];commands=['/bin/busybox mkdir -p /sys','/bin/busybox mount -t sysfs sysfs /sys']
    for label,source,root,child in [('find','15238','find_next_clump8','_find_next_bit'),('pcpu','11679','pcpu_chunk_refresh_hint','pcpu_next_md_free_region')]:
        directory=BUILD/label;directory.mkdir(exist_ok=True)
        calleeSource=ROOT/('.build/u-loop-candidates/units/15259.bc' if label=='find' else '.build/u-busybox-loop-source/units/11698.bc')
        inputs=[BUILD/'extracted'/(source+'.bc'),calleeSource]
        if label=='pcpu':inputs+=list((BUILD/'support').glob('*.bc'))
        command(label+'-source-link',['llvm-link-18',*inputs,'--only-needed','-o',directory/'source-joined.bc'])
        stage,diagnostic,obj=wk.lower(PRODUCTS,directory/'source-joined.bc',directory,RAW/(label+'-lower-joined'))
        assert obj,(stage,diagnostic)
        command(label+'-cut-joined',[BUILD/'returning-steps','--input',directory/'types.bc','--function',root,'--callee',child,'--quantum',16,'--out',directory/'steps.bc'])
        for name in [root+'.step',root+'.group',child+'.step']:
            target=directory/name;target.mkdir(exist_ok=True)
            command(label+'-'+name+'-extract',['llvm-extract-18','--recursive','--func='+name,directory/'steps.bc','-o',target/'unit.bc'])
            command(label+'-'+name+'-driver',[PRODUCTS/'driver','--input',target/'unit.bc','--entry',name,'--btf',KERNEL/'vmlinux','--out',target/'driver.bc'],env)
            command(label+'-'+name+'-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',target/'driver.bc','-o',target/'driver.o'])
            command(label+'-'+name+'-fields',[PRODUCTS/'field-tool','--input',target/'driver.bc','--btf',KERNEL/'vmlinux','--table',target/'scalar','--load-table',target/'fields','--report',target/'sites'],env)
            item=label+'-'+name;files.extend([(target/'driver.o',item+'.o'),(target/'fields',item+'.fields')])
            commands.append(f'/loader /{item}.o /output/{item} /{item}.fields > /output/{item}-load.log 2>&1')
    outputs=guest('calls-scope',KERNEL/'arch/x86/boot/bzImage',files,'\n'.join(commands))
    for name,data in outputs.items():
        if name.endswith('.json'):print(name,data,flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('phase',choices=['prepare','native','bpf','scope']);p.add_argument('--reuse-source',action='store_true');a=p.parse_args()
    BUILD.mkdir(exist_ok=True);RAW.mkdir(exist_ok=True)
    prepare(a.reuse_source) if a.phase=='prepare' else scope() if a.phase=='scope' else differential(a.phase)
