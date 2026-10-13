#!/usr/bin/env python3
"""Scoped constant-caller lowering and separate KVM/native measurements.

Restore compiler-and-selected-inputs.tar.gz under .build/u-loop-caller-ranges.
Rebuild the plugin from its compiler/ headers with LLVM 18, keeping archive
layout. Canonical IR/BTF/images stay at their existing paths.
"""
import argparse,gzip,importlib.util,json,os,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
s=importlib.util.spec_from_file_location('u_base',ROOT/'experiments/u-imports/bounded-loop-callbacks-20261013.py')
h=importlib.util.module_from_spec(s);s.loader.exec_module(h)
B=ROOT/'.build/u-loop-caller-ranges';R=ROOT/'results/u-loop-caller-ranges-20261013'
h.BUILD=B;h.RAW=R
PRODUCTS=B/'frozen-products'
ENV=dict(os.environ,P_X86_TABLE='/workspaces/canonical/20261006-2d3e88d9f/p-source-table.tsv',EBPFOS_TYPE_BTF=str(h.KERNEL/'vmlinux'))
PLUGIN=B/'loop-counts.so'
SIX=['ktime_get_coarse_real_ts64_mg','pcpu_chunk_refresh_hint','__lookup_mnt','_find_next_zero_bit','_find_last_bit','strcmp']
def command(label,args):return h.command(label,args,ENV)
def fixture():
 t=ROOT/'tests/typed-kernel-memory'
 command('original-link',['llvm-link-18',B/'selected/next-bit.bc',B/'selected/next-zero.bc','-o',B/'original.bc'])
 command('entry',['clang-18','-O2','-g','-fshort-wchar','-emit-llvm','-c',t/'finite_loop_call_entry.c','-o',B/'entry.bc'])
 command('source-link',['llvm-link-18',B/'original.bc',B/'entry.bc','-o',B/'fixture-source.bc'])
 command('call-inline',['opt-18','-load-pass-plugin='+str(PLUGIN),'-passes=ebpfos-finite-loop-calls,verify',B/'fixture-source.bc','-o',B/'fixture-inline.bc'])
 command('source-private',['opt-18','-passes=internalize,globaldce,verify','-internalize-public-api-list=finite_call_entry,finite_call_input,finite_call_license',B/'fixture-inline.bc','-o',B/'fixture-private.bc'])
 identity=json.loads(gzip.decompress((ROOT/'results/wk-20261013T025513Z/identity.json.gz').read_bytes()))
 current=B/'fixture-private.bc'
 for stage,plugins,passes in identity['lowering_stages']:
  if stage=='types':break
  if stage=='refine':passes=passes.replace('ebpfos-scalar-shift-counts','ebpfos-finite-loop-call-bounds,ebpfos-scalar-shift-counts')
  paths=[PLUGIN if name=='loop-counts' else PRODUCTS/(name+'.so') for name in plugins]
  output=B/('fixture-'+stage+'.bc')
  _,diag=command('fixture-'+stage,['opt-18',*['-load-pass-plugin='+str(path) for path in paths],'-passes='+passes,current,'-o',output]);print(diag,flush=True);current=output
 command('fixture-abi',['opt-18','-load-pass-plugin='+str(PRODUCTS/'abi.so'),'-passes=ebpfos-abi-debug,verify',current,'-o',B/'fixture-abi.bc'])
 command('fixture-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',B/'fixture-abi.bc','-o',B/'fixture.o'])
 command('native-object',['clang-18','-O2','-c',B/'fixture-source.bc','-o',B/'native.o'])
 command('native-executor',['clang++-18','-O2','-static','-DNATIVE',t/'finite_loop_call_execute.cpp',B/'native.o','-o',B/'native'])
 includes=['-I'+str(ROOT/'kernel'/p) for p in ['tools/lib','tools/include','tools/include/uapi']]
 command('bpf-executor',['clang++-18','-O2','-static',*includes,t/'finite_loop_call_execute.cpp','/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a','-lelf','-lz','-lzstd','-o',B/'bpf'])
def execution(native):
 files=[(B/('native' if native else 'bpf'),'execute')]
 if not native:files += [(B/'fixture.o','program.o')]
 image=Path('/workspaces/canonical/20261006-2d3e88d9f/image.bzImage') if native else h.KERNEL/'arch/x86/boot/bzImage'
 out=h.guest('native-fixed-callers' if native else 'bpf-fixed-callers',image,files,['/bin/busybox mkdir -p /sys','/bin/busybox mount -t sysfs sysfs /sys','/execute '+('original' if native else '/program.o')+' > /output/records 2>&1','echo $? > /output/rc'])
 print(out['rc'].decode(),out['records'].decode()[-500:],flush=True)
 if out['rc'].strip()!=b'0':raise RuntimeError('guest execution failed')
 if not native:
  rows=lambda data:[line for line in data.splitlines() if line.startswith((b'RESULT,',b'COMPLETED,'))]
  original=gzip.decompress((R/'native-fixed-callers-records.gz').read_bytes())
  if len(rows(original))!=2049 or rows(original)!=rows(out['records']):raise RuntimeError('native mismatch')
def group_prepare():
 for name in SIX:
  d=B/name;d.mkdir(exist_ok=True)
  original=B/'selected'/(name+'.bc')
  _,diag=command(name+'-calls',['opt-18','-load-pass-plugin='+str(PLUGIN),'-passes=ebpfos-finite-loop-calls,ebpfos-finite-loop-call-bounds,ebpfos-bounded-loop-callbacks,ebpfos-scalar-computations,verify',original,'-o',d/'refine.bc']);print(name,diag,flush=True)
  identity=json.loads(gzip.decompress((ROOT/'results/wk-20261013T025513Z/identity.json.gz').read_bytes()))
  for stage,plugins,passes in identity['lowering_stages']:
   if stage!='types':continue
   command(name+'-types',['opt-18',*['-load-pass-plugin='+str(PRODUCTS/(p+'.so')) for p in plugins],'-passes='+passes,d/'refine.bc','-o',d/'types.bc'])
  command(name+'-driver',[PRODUCTS/'driver','--input',d/'types.bc','--entry',name,'--btf',h.KERNEL/'vmlinux','--out',d/'driver.bc'])
  command(name+'-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',d/'driver.bc','-o',d/'program.o'])
  command(name+'-fields',[PRODUCTS/'field-tool','--input',d/'driver.bc','--btf',h.KERNEL/'vmlinux','--table',d/'scalar.table','--load-table',d/'fields.table','--report',d/'sites'])
def group():
 s=importlib.util.spec_from_file_location('u_guest',ROOT/'experiments/u-imports/atomic-retry-20261011.py');g=importlib.util.module_from_spec(s);sys.modules[s.name]=g;s.loader.exec_module(g)
 g.BUILD=B/'group-guest';g.BUILD.mkdir(exist_ok=True);g.RAW=R
 Original=g.GuestProcess
 class Larger(Original):
  def __init__(self,argv,**kwargs):
   argv=list(argv);argv[argv.index('-m')+1]='4096';super().__init__(argv,**kwargs)
 g.GuestProcess=Larger
 files=[(ROOT/'.build/u-log-quiet/loader','loader')]
 commands=['/bin/busybox mkdir -p /sys','/bin/busybox mount -t sysfs sysfs /sys']
 for name in SIX:
  files += [(B/name/'program.o',name+'.o'),(B/name/'fields.table',name+'.fields')]
  commands += ['/loader /'+name+'.o /output/'+name+' /'+name+'.fields > /output/'+name+'.load.log 2>&1','echo $? > /output/'+name+'.rc']
 out=g.guest('six-fixed-callers',h.KERNEL/'arch/x86/boot/bzImage','\n'.join(commands),files)
 for name,data in out.items():
  (R/('six-fixed-callers-'+name+'.gz')).write_bytes(gzip.compress(data))
  if name.endswith('.json'):print(name,data.decode()[-1600:],flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('action',choices=['fixture','native','bpf','group_prepare','group']);a=p.parse_args();B.mkdir(exist_ok=True);R.mkdir(exist_ok=True)
 if a.action in ('native','bpf'):execution(a.action=='native')
 else:globals()[a.action]()
