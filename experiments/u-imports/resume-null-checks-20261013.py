#!/usr/bin/env python3
"""Scoped source-NULL restoration and separate-native execution."""
import argparse
import gzip
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
ROOT=Path(__file__).resolve().parents[2]
BUILD=ROOT/'.build/u-resume-null-checks';RAW=ROOT/'results/u-resume-null-checks-20261013'
KERNEL=ROOT/'.build/u-image-nonnull/image'
def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path);value=importlib.util.module_from_spec(spec);sys.modules[name]=value;spec.loader.exec_module(value);return value
def command(label,args,env=None):
    result=subprocess.run(list(map(str,args)),capture_output=True,env=env)
    (RAW/(label+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=list(map(str,args)),rc=result.returncode)).encode()+b'\n'+result.stdout+result.stderr))
    result.check_returncode();return result.stdout.decode()
def prepare():
    source=module('resume_source',ROOT/'tools/componentizer/whole_kernel/test_resume_null_checks.py')
    (BUILD/'source.c').write_text(source.SOURCE)
    command('source',['clang-18','-O1','-g','-target','bpf','-ffreestanding','-emit-llvm','-c',BUILD/'source.c','-o',BUILD/'source.bc'])
    for arm,tool in [('before',ROOT/'.build/u-returning-calls/returning-steps'),('after',BUILD/'returning-steps')]:
        current=BUILD/'source.bc'
        for name in ['guarded','parent','joined','unchecked']:
            after=BUILD/(arm+'-'+name+'.bc');args=[tool,'--input',current,'--function',name,'--quantum',16,'--out',after]
            if name=='parent':args+=['--callee','guarded']
            print(command(arm+'-'+name,args),flush=True);current=after
        for variant,flags in [('positive',[]),('unchecked',['-DUNCHECKED_RESUME'])]:
            prefix=arm+'-'+variant
            command(prefix+'-entry',['clang-18','-O2','-g','-target','bpf',*flags,'-emit-llvm','-c',ROOT/'tests/typed-kernel-memory/resume_null_entry.c','-o',BUILD/(prefix+'-entry.bc')])
            command(prefix+'-link',['llvm-link-18',current,BUILD/(prefix+'-entry.bc'),'-o',BUILD/(prefix+'-linked.bc')])
            command(prefix+'-prune',['llvm-extract-18','--recursive','--func=resume_entry','--glob=resume_license','--glob=effects','--glob=capture','--glob=resume_input',BUILD/(prefix+'-linked.bc'),'-o',BUILD/(prefix+'.bc')])
            command(prefix+'-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',BUILD/(prefix+'.bc'),'-o',BUILD/(prefix+'.o')])
    command('native-source',['clang-18','-O1','-g','-emit-llvm','-c',BUILD/'source.c','-o',BUILD/'native.bc'])
    command('native-object',['llc-18','-filetype=obj',BUILD/'native.bc','-o',BUILD/'native.o'])
    executor=ROOT/'tests/typed-kernel-memory/resume_null_execute.cpp'
    command('native-executor',['clang++-18','-O2','-static','-DNATIVE',executor,BUILD/'native.o','-o',BUILD/'native'])
    base=ROOT/'.build/u-core-cpu/kernel-source/tools'
    command('bpf-executor',['clang++-18','-O2','-static','-I',base/'lib','-I',base/'include','-I',base/'include/uapi',executor,base/'lib/bpf/libbpf.a','-lelf','-lz','-lzstd','-o',BUILD/'bpf'])
def guest(arm):
    helper=module('resume_guest',ROOT/'experiments/u-imports/atomic-retry-20261011.py');helper.BUILD=BUILD/'guests';helper.BUILD.mkdir(exist_ok=True);helper.RAW=RAW
    image=Path('/workspaces/canonical/20261006-2d3e88d9f/image.bzImage') if arm=='native' else KERNEL/'arch/x86/boot/bzImage'
    files=[(BUILD/arm,'executor')];commands=''
    if arm=='bpf':
        files+=[(ROOT/'.build/u-log-quiet/loader','loader'),(BUILD/'after-positive.o','program.o')]
        commands='/bin/busybox mkdir -p /sys\n/bin/busybox mount -t sysfs sysfs /sys\n'
        for variant in ['before-positive','before-unchecked','after-unchecked']:
            files.append((BUILD/(variant+'.o'),variant+'.o'));commands+=f'/loader /{variant}.o /output/{variant} > /output/{variant}-load.log 2>&1\n'
    outputs=helper.guest('resume-'+arm,image,commands+'/executor /program.o > /output/execute.log 2>&1\necho $? > /output/rc',files)
    for name,data in outputs.items():(RAW/('resume-'+arm+'-'+name+'.gz')).write_bytes(gzip.compress(data))
    print(arm,outputs['rc'],outputs['execute.log'][-400:],flush=True);assert outputs['rc'].strip()==b'0'
    if arm=='bpf':
        for variant in ['before-positive','before-unchecked','after-unchecked']:assert json.loads(outputs[variant+'.json'])['rc']<0
def scope_prepare():
    frozen=ROOT/'.build/u-cpu-pointer-stores/snapshot/experiments/wk-whole-kernel'
    sys.path.insert(0,str(frozen));wk=module('resume_wk',frozen/'run.py');wk.KERNEL_BUILD=KERNEL
    products=ROOT/'.build/u-clock-regression/products'
    env=os.environ.copy();env['EBPFOS_TYPE_BTF']=str(KERNEL/'vmlinux')
    for name,ident,support in [('bpf_prog_array_length','8371','8372'),('count_strings_kernel','13045','3241')]:
        directory=BUILD/name;directory.mkdir(exist_ok=True)
        command(name+'-source-join',['llvm-link-18',BUILD/'canonical'/(ident+'.bc'),BUILD/'support'/(support+'.bc'),'--only-needed','-o',directory/'source-joined.bc'])
        stage,diagnostic,obj=wk.lower(products,directory/'source-joined.bc',directory,RAW/(name+'-lower-joined'))
        assert obj,(stage,diagnostic)
        for arm,tool in [('before',ROOT/'.build/u-returning-calls/returning-steps'),('after',BUILD/'returning-steps')]:
            print(command(name+'-'+arm+'-cut',[tool,'--input',directory/'types.bc','--function',name,'--quantum',16,'--out',directory/(arm+'-steps.bc')]),flush=True)
            for kind in ['step','group']:
                target=directory/(arm+'-'+kind);target.mkdir(exist_ok=True)
                label=name+'-'+arm+'-'+kind;entry=name+'.'+kind
                command(label+'-extract',['llvm-extract-18','--recursive','--func='+entry,directory/(arm+'-steps.bc'),'-o',target/'unit.bc'])
                command(label+'-driver',[products/'driver','--input',target/'unit.bc','--entry',entry,'--btf',KERNEL/'vmlinux','--out',target/'driver.bc'],env)
                command(label+'-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',target/'driver.bc','-o',target/'driver.o'])
                command(label+'-fields',[products/'field-tool','--input',target/'driver.bc','--btf',KERNEL/'vmlinux','--table',target/'scalar','--load-table',target/'fields','--report',target/'sites'],env)
def scope():
    helper=module('resume_scope_guest',ROOT/'experiments/u-imports/atomic-retry-20261011.py')
    helper.BUILD=BUILD/'guests';helper.BUILD.mkdir(exist_ok=True);helper.RAW=RAW
    files=[(ROOT/'.build/u-log-quiet/loader','loader')]
    commands=['/bin/busybox mkdir -p /sys','/bin/busybox mount -t sysfs sysfs /sys']
    for name in ['bpf_prog_array_length','count_strings_kernel']:
        for arm in ['before','after']:
            for kind in ['step','group']:
                label=name+'-'+arm+'-'+kind;target=BUILD/name/(arm+'-'+kind)
                files.extend([(target/'driver.o',label+'.o'),(target/'fields',label+'.fields')])
                commands.append(f'/loader /{label}.o /output/{label} /{label}.fields > /output/{label}-load.log 2>&1')
    outputs=helper.guest('resume-scope',KERNEL/'arch/x86/boot/bzImage', '\n'.join(commands),files)
    for name,data in outputs.items():
        (RAW/('resume-scope-'+name+'.gz')).write_bytes(gzip.compress(data))
        if name.endswith('.json'):print(name,data,flush=True)
def core_prepare():
    products=ROOT/'.build/u-clock-regression/products'
    env=os.environ.copy();env['EBPFOS_TYPE_BTF']=str(KERNEL/'vmlinux')
    for label,root,child in [('find','find_next_clump8','_find_next_bit'),('pcpu','pcpu_chunk_refresh_hint','pcpu_next_md_free_region')]:
        old=ROOT/'.build/u-returning-calls'/label;out=BUILD/('core-'+label);out.mkdir(exist_ok=True)
        print(command('core-'+label+'-cut',[BUILD/'returning-steps','--input',old/'types.bc','--function',root,'--callee',child,'--quantum',16,'--out',out/'steps.bc']),flush=True)
        for name in [root+'.step',root+'.group',child+'.step']:
            directory=out/name;directory.mkdir(exist_ok=True)
            command('core-'+name+'-extract',['llvm-extract-18','--recursive','--func='+name,out/'steps.bc','-o',directory/'unit.bc'])
            command('core-'+name+'-driver',[products/'driver','--input',directory/'unit.bc','--entry',name,'--btf',KERNEL/'vmlinux','--out',directory/'driver.bc'],env)
            command('core-'+name+'-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',directory/'driver.bc','-o',directory/'driver.o'])
            command('core-'+name+'-fields',[products/'field-tool','--input',directory/'driver.bc','--btf',KERNEL/'vmlinux','--table',directory/'scalar','--load-table',directory/'fields','--report',directory/'sites'],env)
            print('byte_identical,'+name+','+str(int((directory/'driver.o').read_bytes()==(old/name/'driver.o').read_bytes())),flush=True)
def core():
    helper=module('resume_core_guest',ROOT/'experiments/u-imports/atomic-retry-20261011.py')
    helper.BUILD=BUILD/'guests';helper.BUILD.mkdir(exist_ok=True);helper.RAW=RAW
    files=[(ROOT/'.build/u-log-quiet/loader','loader')]
    commands=['/bin/busybox mkdir -p /sys','/bin/busybox mount -t sysfs sysfs /sys']
    for label,names in [('find',['find_next_clump8.step','find_next_clump8.group','_find_next_bit.step']),('pcpu',['pcpu_chunk_refresh_hint.step','pcpu_chunk_refresh_hint.group','pcpu_next_md_free_region.step'])]:
        for name in names:
            item=label+'-'+name;directory=BUILD/('core-'+label)/name
            files.extend([(directory/'driver.o',item+'.o'),(directory/'fields',item+'.fields')])
            commands.append(f'/loader /{item}.o /output/{item} /{item}.fields > /output/{item}-load.log 2>&1')
    outputs=helper.guest('resume-core',KERNEL/'arch/x86/boot/bzImage','\n'.join(commands),files)
    for name,data in outputs.items():
        (RAW/('resume-core-'+name+'.gz')).write_bytes(gzip.compress(data))
        if name.endswith('.json'):print(name,data,flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('phase',choices=['prepare','native','bpf','scope-prepare','scope','core-prepare','core']);a=p.parse_args();BUILD.mkdir(exist_ok=True);RAW.mkdir(exist_ok=True)
    actions={'prepare':prepare,'scope-prepare':scope_prepare,'scope':scope,'core-prepare':core_prepare,'core':core}
    actions[a.phase]() if a.phase in actions else guest(a.phase)
