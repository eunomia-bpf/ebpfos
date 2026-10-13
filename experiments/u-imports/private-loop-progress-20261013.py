#!/usr/bin/env python3
"""One original division body; scoped KVM admission and separate native oracle."""
import argparse
import gzip
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[2]
BUILD=ROOT/'.build/u-private-loop-progress'
RAW=ROOT/'results/u-private-loop-progress-20261013'
SOURCE=ROOT/'.build/u-subtractive-division/source/15413.bc'
KERNEL=ROOT/'.build/u-image-nonnull/image'
def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path);value=importlib.util.module_from_spec(spec);sys.modules[name]=value;spec.loader.exec_module(value);return value
def command(label,args,env=None):
    result=subprocess.run(list(map(str,args)),capture_output=True,env=env)
    (RAW/(label+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=list(map(str,args)),rc=result.returncode)).encode()+b'\n'+result.stdout+result.stderr))
    result.check_returncode();return result.stdout.decode()
def prepare():
    frozen=ROOT/'.build/u-cpu-pointer-stores/snapshot/experiments/wk-whole-kernel'
    sys.path.insert(0,str(frozen));wk=module('private_progress_wk',frozen/'run.py');wk.KERNEL_BUILD=KERNEL
    env=os.environ.copy();env['EBPFOS_TYPE_BTF']=str(KERNEL/'vmlinux')
    for arm in ['before','after']:
        products=BUILD/('products-'+arm);products.mkdir(exist_ok=True)
        for path in (ROOT/'.build/u-clock-regression/products').iterdir():
            target=BUILD/'loop-counts.so' if arm=='after' and path.name=='loop-counts.so' else path.resolve()
            link=products/path.name
            if not link.exists():link.symlink_to(target)
        out=BUILD/arm;out.mkdir(exist_ok=True)
        stages=wk.stages(products,SOURCE,out);name,plugins,passes=stages[0]
        stages[0]=(name,[*plugins,'loop-counts'],'ebpfos-source-loop-progress,'+passes)
        stage,diagnostic,obj=wk.lower(products,SOURCE,out,RAW/(arm+'-lower'),stages)
        assert obj,(stage,diagnostic)
        command(arm+'-driver',[products/'driver','--input',out/'types.bc','--entry','iter_div_u64_rem','--btf',KERNEL/'vmlinux','--out',out/'driver.bc'],env)
        command(arm+'-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',out/'driver.bc','-o',out/'driver.o'])
        command(arm+'-fields',[products/'field-tool','--input',out/'driver.bc','--btf',KERNEL/'vmlinux','--table',out/'scalar','--load-table',out/'fields','--report',out/'sites'],env)
def guest(label,image,files,commands):
    helper=module('private_progress_guest',ROOT/'experiments/u-imports/atomic-retry-20261011.py')
    helper.BUILD=BUILD/'guests';helper.BUILD.mkdir(exist_ok=True);helper.RAW=RAW
    outputs=helper.guest(label,image,commands,files)
    for name,data in outputs.items():(RAW/(label+'-'+name+'.gz')).write_bytes(gzip.compress(data))
    return outputs
def scope():
    files=[(ROOT/'.build/u-log-quiet/loader','loader')]
    commands=['/bin/busybox mkdir -p /sys','/bin/busybox mount -t sysfs sysfs /sys']
    for arm in ['before','after']:
        out=BUILD/arm;files.extend([(out/'driver.o',arm+'.o'),(out/'fields',arm+'.fields')])
        commands.append(f'/loader /{arm}.o /output/{arm} /{arm}.fields > /output/{arm}-load.log 2>&1')
    outputs=guest('scope',KERNEL/'arch/x86/boot/bzImage',files,'\n'.join(commands))
    for name,data in outputs.items():
        if name.endswith('.json'):print(name,data,flush=True)
def differential_prepare():
    command('diff-entry',['clang-18','-O2','-g','-target','bpf','-fshort-wchar','-emit-llvm','-c',ROOT/'tests/subtraction-loops/division_entry.c','-o',BUILD/'entry.bc'])
    command('diff-link',['llvm-link-18',BUILD/'after/types.bc',BUILD/'entry.bc','-o',BUILD/'differential.bc'])
    command('diff-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',BUILD/'differential.bc','-o',BUILD/'differential.o'])
    command('native-object',['llc-18','-filetype=obj',SOURCE,'-o',BUILD/'native.o'])
    executor=ROOT/'tests/subtraction-loops/division_execute.cpp';base=ROOT/'.build/u-core-cpu/kernel-source/tools'
    command('native-executor',['clang++-18','-O2','-static','-DNATIVE',executor,BUILD/'native.o','-o',BUILD/'native'])
    command('bpf-executor',['clang++-18','-O2','-static','-I',base/'lib','-I',base/'include','-I',base/'include/uapi',executor,base/'lib/bpf/libbpf.a','-lelf','-lz','-lzstd','-o',BUILD/'bpf'])
def differential(arm):
    image=Path('/workspaces/canonical/20261006-2d3e88d9f/image.bzImage') if arm=='native' else KERNEL/'arch/x86/boot/bzImage'
    files=[(BUILD/arm,'executor')];commands=''
    if arm=='bpf':
        files.append((BUILD/'differential.o','program.o'))
        commands='/bin/busybox mkdir -p /sys\n/bin/busybox mount -t sysfs sysfs /sys\n'
    outputs=guest('diff-'+arm,image,files,commands+'/executor /program.o > /output/execute.log 2>&1\necho $? > /output/rc')
    print(arm,outputs['rc'],outputs['execute.log'][-400:],flush=True);assert outputs['rc'].strip()==b'0'
if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('phase',choices=['prepare','scope','diff-prepare','native','bpf']);args=parser.parse_args();BUILD.mkdir(exist_ok=True);RAW.mkdir(exist_ok=True)
    actions={'prepare':prepare,'scope':scope,'diff-prepare':differential_prepare}
    actions[args.phase]() if args.phase in actions else differential(args.phase)
