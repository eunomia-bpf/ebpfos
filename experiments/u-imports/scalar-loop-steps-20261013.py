#!/usr/bin/env python3
"""Six-function feedback, independent scalar state, and separate native tests.

Restore compiler-and-selected-inputs-final.tar.gz under .build/u-scalar-computations
when the completed selected inputs have been retired. Never copy image/BTF/IR.
"""
import argparse
import gzip
import importlib.util
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tarfile
ROOT=Path(__file__).resolve().parents[2]
s=importlib.util.spec_from_file_location('u_scalar_base',ROOT/'experiments/u-imports/bounded-loop-callbacks-20261013.py')
m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
m.BUILD=ROOT/'.build/u-scalar-computations';m.RAW=ROOT/'results/u-scalar-computations-20261013'


def build():
    source=m.BUILD/'compiler';source.mkdir(exist_ok=True)
    archive=subprocess.check_output(['git','archive','c6925b715','tools/componentizer'])
    with tarfile.open(fileobj=io.BytesIO(archive)) as saved:saved.extractall(source,filter='data')
    for name in ['constant_loop_counts.cpp','bounded_loop_callbacks.h','returning_step_debug.h','scalar_shift_counts.h']:
        path=Path('tools/componentizer/idioms')/name;(source/path).write_bytes((ROOT/path).read_bytes())
    flags=subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','all'],text=True).split()
    m.command('build-final',['clang++-18','-O2','-shared','-fPIC',*flags,'-std=c++17',source/'tools/componentizer/idioms/constant_loop_counts.cpp','-o',m.BUILD/'loop-counts.so'])


def controls():
    for label,argv in [('bounded',['python3',ROOT/'tools/componentizer/idioms/test_bounded_loop_callbacks.py','--plugin',m.BUILD/'loop-counts.so','--out',m.BUILD/'final-bounded-controls']),
                       ('scalar',['python3',ROOT/'tools/componentizer/idioms/test_scalar_shift_counts.py'])]:
        m.command('final-'+label+'-controls',argv)


def prepare():
    previous=Path('.build/u-busybox-next-group').resolve()
    identity=json.loads(gzip.decompress(Path('results/wk-20261013T025513Z/identity.json.gz').read_bytes()))
    env={k:v for k,v in os.environ.items() if k not in ('EBPFOS_NATIVE_SET','EBPFOS_NATIVE_INLINE_IR')}
    env.update(EBPFOS_TYPE_BTF=str(m.KERNEL/'vmlinux'),EBPFOS_STATIC_CALL_BTF='/workspaces/canonical/20261006-2d3e88d9f/vmlinux.btf',EBPFOS_ASM_FILES_FEATURES='/workspaces/canonical/20261006-2d3e88d9f/feature-bits.tsv',P_X86_TABLE='/workspaces/canonical/20261006-2d3e88d9f/p-source-table.tsv')
    for name in ['ktime_get_coarse_real_ts64_mg','pcpu_chunk_refresh_hint','__lookup_mnt','_find_next_zero_bit','_find_last_bit','strcmp']:
     target=m.BUILD/name;target.mkdir(exist_ok=True)
     selected=previous/name/'refine.bc'
     if name=='pcpu_chunk_refresh_hint':
      selected=target/'refine.bc' # retained input contains both real child bodies
     bounded=target/'bounded.bc'
     _,diag=m.command(name+'-bounded',['opt-18','-load-pass-plugin='+str(m.BUILD/'loop-counts.so'),'-passes=ebpfos-bounded-loop-callbacks,verify',selected,'-o',bounded],env)
     print(diag,flush=True);selected=bounded
     after=target/'scalar.bc'
     _,diag=m.command(name+'-scalar',['opt-18','-load-pass-plugin='+str(m.BUILD/'loop-counts.so'),'-passes=ebpfos-scalar-computations,verify',selected,'-o',after],env);print(name,diag,flush=True)
     unit=target/'types.bc'
     for stage,plugins,passes in identity['lowering_stages']:
      if stage!='types':continue
      m.command(name+'-types',['opt-18',*['-load-pass-plugin='+str((m.BUILD/'frozen-products')/(p+'.so')) for p in plugins],'-passes='+passes,after,'-o',unit],env)
     driver=target/'driver.bc'
     m.command(name+'-driver',[(m.BUILD/'frozen-products')/'driver','--input',unit,'--entry',name,'--btf',m.KERNEL/'vmlinux','--out',driver],env)
     m.command(name+'-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',driver,'-o',target/'program.o'])
     m.command(name+'-fields',[(m.BUILD/'frozen-products')/'field-tool','--input',driver,'--btf',m.KERNEL/'vmlinux','--table',target/'scalar.table','--load-table',target/'fields.table','--report',target/'sites'],env)


def scope():
    s=importlib.util.spec_from_file_location('helper','experiments/u-imports/atomic-retry-20261011.py');h=importlib.util.module_from_spec(s);sys.modules[s.name]=h;s.loader.exec_module(h)
    h.BUILD=m.BUILD/'guests';h.BUILD.mkdir(exist_ok=True);h.RAW=m.RAW
    Original=h.GuestProcess
    class LargerGuest(Original):
     def __init__(self,argv,**kwargs):
      argv=list(argv);argv[argv.index('-m')+1]='4096';super().__init__(argv,**kwargs)
    h.GuestProcess=LargerGuest
    files=[(ROOT/'.build/u-log-quiet/loader','loader')];commands=['/bin/busybox mkdir -p /sys','/bin/busybox mount -t sysfs sysfs /sys']
    for name in ['ktime_get_coarse_real_ts64_mg','pcpu_chunk_refresh_hint','__lookup_mnt','_find_next_zero_bit','_find_last_bit','strcmp']:
     b=m.BUILD/name
     files += [(b/'program.o',name+'.o'),(b/'fields.table',name+'.fields')]
     commands += ['echo checking_'+name,'/loader /'+name+'.o /output/'+name+' /'+name+'.fields > /output/'+name+'.load.log 2>&1','echo $? > /output/'+name+'.process-rc']
    out=h.guest('six-independent-state',Path('/var/tmp/sc-global-scalar-20261013-final-image/arch/x86/boot/bzImage'),'\n'.join(commands),files)
    for name,data in out.items():
     (h.RAW/('six-independent-state-'+name+'.gz')).write_bytes(gzip.compress(data))
     if name.endswith(('.json','.process-rc')):print(name,data.decode()[-1800:],flush=True)


def fixture(a):
    b=m.BUILD;t=ROOT/'tests/typed-kernel-memory';cmd=m.command
    if a=='prepare':
     cmd('fixture-source',['clang-18','-O2','-g','-emit-llvm','-c',t/'scalar_computation_source.c','-o',b/'fixture-original.bc'])
     _,diag=cmd('fixture-lowering',['opt-18','-load-pass-plugin='+str(b/'loop-counts.so'),'-passes=ebpfos-scalar-computations,verify',b/'fixture-original.bc','-o',b/'fixture-lowered.bc']);print(diag,flush=True)
     cmd('fixture-entry',['clang-18','-O2','-g','-emit-llvm','-c',t/'scalar_computation_entry.c','-o',b/'fixture-entry.bc'])
     cmd('fixture-link',['llvm-link-18',b/'fixture-lowered.bc',b/'fixture-entry.bc','-o',b/'fixture-linked.bc'])
     cmd('fixture-private',['opt-18','-passes=internalize,verify','-internalize-public-api-list=scalar_entry,scalar_input,scalar_license',b/'fixture-linked.bc','-o',b/'fixture-bpf.bc'])
     cmd('fixture-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',b/'fixture-bpf.bc','-o',b/'fixture-bpf.o'])
     cmd('fixture-native-object',['clang-18','-O2','-c',b/'fixture-original.bc','-o',b/'fixture-native.o'])
     source=ROOT/'kernel';includes=['-I'+str(source/'tools/lib'),'-I'+str(source/'tools/include'),'-I'+str(source/'tools/include/uapi')]
     cmd('fixture-native-executor',['clang++-18','-O2','-static','-DNATIVE',t/'scalar_computation_execute.cpp',b/'fixture-native.o','-o',b/'fixture-native'])
     cmd('fixture-bpf-executor',['clang++-18','-O2','-static',*includes,t/'scalar_computation_execute.cpp',Path('/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a'),'-lelf','-lz','-lzstd','-o',b/'fixture-bpf'])
    else:
     native=a=='native';files=[(b/('fixture-native' if native else 'fixture-bpf'),'execute')]
     if not native:files+=[(b/'fixture-bpf.o','program.o')]
     commands=['/bin/busybox mkdir -p /sys','/bin/busybox mount -t sysfs sysfs /sys','/execute '+('original' if native else '/program.o')+' > /output/records 2>&1','echo $? > /output/rc']
     image=Path('/workspaces/canonical/20261006-2d3e88d9f/image.bzImage') if native else m.KERNEL/'arch/x86/boot/bzImage'
     out=m.guest(a+'-pure-scalars',image,files,commands)
     print(out['rc'].decode(),out['records'].decode().splitlines()[-1],flush=True)
     if out['rc'].strip()!=b'0':raise RuntimeError(a+' failed')
     if not native:
      rows=lambda data:[l for l in data.splitlines() if l.startswith((b'RESULT,',b'COMPLETED,'))]
      original=gzip.decompress((m.RAW/'native-pure-scalars-records.gz').read_bytes())
      if len(rows(out['records']))!=1220 or rows(out['records'])!=rows(original):raise RuntimeError('native mismatch')


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('action',choices=['build','controls','prepare','scope','fixture_prepare','native','bpf'])
    args=parser.parse_args();m.BUILD.mkdir(exist_ok=True);m.RAW.mkdir(exist_ok=True)
    if args.action=='fixture_prepare':fixture('prepare')
    elif args.action in ('native','bpf'):fixture(args.action)
    else:globals()[args.action]()
