#!/usr/bin/env python3
"""Scoped source-bound lowering and separate-native nested-callback execution."""
import argparse
import gzip
import importlib.util
import json
import os
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2]
s=importlib.util.spec_from_file_location('u_bounded_base', ROOT/'experiments/u-imports/bounded-loop-callbacks-20261013.py')
m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
m.BUILD=ROOT/'.build/u-nested-callbacks'
m.RAW=ROOT/'results/u-nested-callbacks-20261013'
SELECTED=((11675,'pcpu_next_md_free_region'),(15239,'_find_last_bit'),(15234,'_find_next_bit'))


def build(): m.build()


def extract():
    m.command('selected-source-extraction',[m.PRODUCTS/'units','--input',
        m.PRODUCTS/'prepared/linked.bc','--out',m.BUILD/'source',
        *['--select-function='+name for _,name in SELECTED]])


def controls():
    m.command('host-and-source-controls',['python3',ROOT/'tools/componentizer/idioms/test_bounded_loop_callbacks.py',
        '--plugin',m.BUILD/'loop-counts.so','--out',m.BUILD/'controls'])


def prepare():
    identity=json.loads(gzip.decompress((ROOT/'results/wk-20261013T025513Z/identity.json.gz').read_bytes()))
    env={k:v for k,v in os.environ.items() if k not in ('EBPFOS_NATIVE_SET','EBPFOS_NATIVE_INLINE_IR')}
    env.update(EBPFOS_TYPE_BTF=str(m.KERNEL/'vmlinux'),EBPFOS_NATIVE_SET=str(m.PRODUCTS/'inputs/native-set.def'),EBPFOS_STATIC_CALL_BTF='/workspaces/canonical/20261006-2d3e88d9f/vmlinux.btf',EBPFOS_ASM_FILES_FEATURES='/workspaces/canonical/20261006-2d3e88d9f/feature-bits.tsv',P_X86_TABLE='/workspaces/canonical/20261006-2d3e88d9f/p-source-table.tsv')
    for index,name in SELECTED:
        target=m.BUILD/name;target.mkdir(exist_ok=True);current=m.BUILD/'source'/f'{index}.bc'
        for stage,plugins,passes in [('native',['types'],'ebpfos-native-set,verify')]+identity['lowering_stages']:
            if stage=='types':break
            output=target/(stage+'.bc')
            m.command(name+'-'+stage,['opt-18',*['-load-pass-plugin='+str(m.PRODUCTS/(p+'.so')) for p in plugins],'-passes='+passes,current,'-o',output],env);current=output
        m.command(name+'-evolution',['opt-18','-passes=print<scalar-evolution>','-disable-output',current],env)
        for arm in ('before','after'):
            selected=current
            if arm=='after':
                selected=target/'callback.bc';out,diag=m.command(name+'-callback',['opt-18','-load-pass-plugin='+str(m.BUILD/'loop-counts.so'),'-passes=ebpfos-bounded-loop-callbacks,verify',current,'-o',selected],env);print(name,diag,flush=True)
            unit=target/(arm+'-types.bc')
            for stage,plugins,passes in identity['lowering_stages']:
                if stage!='types':continue
                m.command(name+'-'+arm+'-types',['opt-18',*['-load-pass-plugin='+str(m.PRODUCTS/(p+'.so')) for p in plugins],'-passes='+passes,selected,'-o',unit],env)
            driver=target/(arm+'-driver.bc')
            m.command(name+'-'+arm+'-driver',[m.PRODUCTS/'driver','--input',unit,'--entry',name,'--btf',m.KERNEL/'vmlinux','--out',driver],env)
            m.command(name+'-'+arm+'-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',driver,'-o',target/(arm+'.o')])
            m.command(name+'-'+arm+'-fields',[m.PRODUCTS/'field-tool','--input',driver,'--btf',m.KERNEL/'vmlinux','--table',target/(arm+'.scalar'),'--load-table',target/(arm+'.fields'),'--report',target/(arm+'.sites')],env)


def scope():
    files=[(ROOT/'.build/u-log-quiet/loader','loader')];commands=['/bin/busybox mkdir -p /sys','/bin/busybox mount -t sysfs sysfs /sys']
    for name in ('pcpu_next_md_free_region','_find_last_bit','_find_next_bit'):
        for arm in ('before','after'):
            key=name+'-'+arm;target=m.BUILD/name
            files += [(target/(arm+'.o'),key+'.o'),(target/(arm+'.fields'),key+'.fields')]
            commands.append('/loader /'+key+'.o /output/'+key+' /'+key+'.fields > /output/'+key+'.load.log 2>&1')
    outputs=m.guest('selected-three-core-scans',m.KERNEL/'arch/x86/boot/bzImage',files,commands)
    for name,data in outputs.items():
        if name.endswith('.json'):print(name,data.decode(),flush=True)


def fixture(a):
    b=m.BUILD;t=ROOT/'tests/typed-kernel-memory';cmd=m.command
    if a=='prepare':
        cmd('fixture-source',['clang-18','-O2','-g','-fno-unroll-loops','-emit-llvm','-c',t/'nested_loop_source.c','-o',b/'fixture-original.bc'])
        _,diag=cmd('fixture-lowering',['opt-18','-load-pass-plugin='+str(b/'loop-counts.so'),'-passes=ebpfos-bounded-loop-callbacks,verify',b/'fixture-original.bc','-o',b/'fixture-lowered.bc']);print(diag,flush=True)
        cmd('fixture-entry',['clang-18','-O2','-g','-emit-llvm','-c',t/'nested_loop_entry.c','-o',b/'fixture-entry.bc'])
        cmd('fixture-link',['llvm-link-18',b/'fixture-lowered.bc',b/'fixture-entry.bc','-o',b/'fixture-linked.bc'])
        cmd('fixture-private',['opt-18','-passes=internalize,verify','-internalize-public-api-list=bounded_entry,bounded_input,bounded_license',b/'fixture-linked.bc','-o',b/'fixture-bpf.bc'])
        cmd('fixture-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',b/'fixture-bpf.bc','-o',b/'fixture-bpf.o'])
        cmd('fixture-native-object',['clang-18','-O2','-c',b/'fixture-original.bc','-o',b/'fixture-native.o'])
        source=ROOT/'.build/u-core-cpu/kernel-source';includes=['-I'+str(source/'tools/lib'),'-I'+str(source/'tools/include'),'-I'+str(source/'tools/include/uapi')]
        cmd('fixture-native-executor',['clang++-18','-O2','-static','-DNATIVE','-DNESTED',t/'bounded_loop_execute.cpp',b/'fixture-native.o','-o',b/'fixture-native'])
        cmd('fixture-bpf-executor',['clang++-18','-O2','-static','-DNESTED',*includes,t/'bounded_loop_execute.cpp',source/'tools/lib/bpf/libbpf.a','-lelf','-lz','-lzstd','-o',b/'fixture-bpf'])
    else:
        native=a=='native';files=[(b/('fixture-native' if native else 'fixture-bpf'),'execute')]
        if not native:files+=[(b/'fixture-bpf.o','program.o')]
        commands=['/bin/busybox mkdir -p /sys','/bin/busybox mount -t sysfs sysfs /sys','/execute '+('original' if native else '/program.o')+' > /output/records 2>&1','echo $? > /output/rc']
        image=Path('/workspaces/canonical/20261006-2d3e88d9f/image.bzImage') if native else m.KERNEL/'arch/x86/boot/bzImage'
        outputs=m.guest(a+'-nested-fixture',image,files,commands)
        print(outputs['rc'].decode(),outputs['records'].decode().splitlines()[-1],flush=True)
        if outputs['rc'].strip()!=b'0':raise RuntimeError(a+' failed')
        if not native:
            rows=lambda data:[l for l in data.splitlines() if l.startswith((b'RESULT,',b'COMPLETED,'))]
            original=gzip.decompress((m.RAW/'native-nested-fixture-records.gz').read_bytes())
            if len(rows(outputs['records']))!=149 or rows(outputs['records'])!=rows(original):raise RuntimeError('native mismatch')


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('action',choices=['build','extract','controls','prepare','scope','fixture_prepare','native','bpf'])
    args=parser.parse_args();m.BUILD.mkdir(exist_ok=True);m.RAW.mkdir(exist_ok=True)
    if args.action=='fixture_prepare':fixture('prepare')
    elif args.action in ('native','bpf'):fixture(args.action)
    else:globals()[args.action]()
