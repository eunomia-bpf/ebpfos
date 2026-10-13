#!/usr/bin/env python3
"""Only the two BusyBox cores and their original direct callers."""
import argparse,gzip,importlib.util,json,os,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];B=ROOT/'.build/u-core-loop-progress';R=ROOT/'results/u-core-loop-progress-20261013';P=B/'frozen-products' if (B/'frozen-products').exists() else ROOT/'.build/u-callback-debug/frozen-products'
K=ROOT/'.build/p-native-source-prototypes-20261013/image'
IDENTITY=json.load(gzip.open(B/'identity.json.gz' if (B/'identity.json.gz').exists() else ROOT/'results/wk-20261013T084455Z/identity.json.gz','rt'))
CASES=[('_find_next_bit',ROOT/'.build/u-nested-callbacks/source/15234.bc'),('pcpu_next_md_free_region',ROOT/'.build/u-nested-callbacks/source/11675.bc'),('find_next_clump8',ROOT/'.build/u-returning-calls/find/source-joined.bc'),('pcpu_chunk_refresh_hint',ROOT/'.build/u-returning-calls/pcpu/source-joined.bc')]
if (B/'selected').exists():
 CASES=[(name,B/'selected'/file) for (name,_),file in zip(CASES,['next-bit.bc','allocator.bc','bitmap-caller.bc','allocator-caller.bc'])]
def run(label,args,expected=0):
 env={k:v for k,v in os.environ.items() if k not in ['EBPFOS_NATIVE_SET','EBPFOS_NATIVE_INLINE_IR']}
 env.update(EBPFOS_TYPE_BTF=str(K/'vmlinux'),EBPFOS_STATIC_CALL_BTF='/workspaces/canonical/20261006-2d3e88d9f/vmlinux.btf',EBPFOS_ASM_FILES_FEATURES='/workspaces/canonical/20261006-2d3e88d9f/feature-bits.tsv',P_X86_TABLE='/workspaces/canonical/20261006-2d3e88d9f/p-source-table.tsv')
 args=list(map(str,args));p=subprocess.run(args,capture_output=True,env=env)
 target=R/(label+'.gz');attempt=1
 while target.exists():
  target=R/(label+'.attempt'+str(attempt)+'.gz');attempt+=1
 target.write_bytes(gzip.compress((json.dumps(dict(argv=args,rc=p.returncode))+'\n').encode()+p.stdout+p.stderr))
 if expected is not None:assert p.returncode==expected,p.stderr.decode(errors='replace')[-2000:]
 return p.stderr.decode(errors='replace')
def prepare():
 for name,input in CASES:
  d=B/name;d.mkdir(exist_ok=True);current=input
  for stage,plugins,passes in IDENTITY['lowering_stages']:
   if stage=='refine':break
   output=d/(stage+'.bc');run(name+'-'+stage,['opt-18',*['-load-pass-plugin='+str(P/(p+'.so')) for p in plugins],'-passes='+passes,current,'-o',output]);current=output
  for arm,plugin in [('before',B/'before.so' if (B/'before.so').exists() else ROOT/'.build/u-callback-debug/loop-counts.so'),('after',B/'loop-counts.so')]:
   stage,plugins,passes=next(x for x in IDENTITY['lowering_stages'] if x[0]=='refine');out=d/(arm+'.bc')
   text=run(name+'-'+arm,['opt-18',*['-load-pass-plugin='+str(plugin if p=='loop-counts' else P/(p+'.so')) for p in plugins],'-passes='+passes,current,'-o',out]);print(name,arm,text[-1400:],flush=True)
   stage,plugins,passes=next(x for x in IDENTITY['lowering_stages'] if x[0]=='types')
   typed=d/(arm+'-types.bc');run(name+'-'+arm+'-types',['opt-18',*['-load-pass-plugin='+str(P/(p+'.so')) for p in plugins],'-passes='+passes,out,'-o',typed])
   driver=d/(arm+'-driver.bc');run(name+'-'+arm+'-driver',[P/'driver','--input',typed,'--entry',name,'--btf',K/'vmlinux','--out',driver])
   run(name+'-'+arm+'-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',driver,'-o',d/(arm+'.o')])
   run(name+'-'+arm+'-fields',[P/'field-tool','--input',driver,'--btf',K/'vmlinux','--table',d/(arm+'.scalar'),'--load-table',d/(arm+'.fields'),'--report',d/(arm+'.sites')])
def scope():
 s=importlib.util.spec_from_file_location('core_progress_guest',ROOT/'experiments/u-imports/atomic-retry-20261011.py');g=importlib.util.module_from_spec(s);sys.modules[s.name]=g;s.loader.exec_module(g);g.BUILD=B/'guests';g.BUILD.mkdir(exist_ok=True);g.RAW=R;old=g.GuestProcess
 class Larger(old):
  def __init__(self,args,**kw):
   args=list(args);args[args.index('-m')+1]='4096';super().__init__(args,**kw)
 g.GuestProcess=Larger
 files=[(B/'loader' if (B/'loader').exists() else ROOT/'.build/u-callback-debug/loader','loader')];commands=['/bin/busybox mkdir -p /sys','/bin/busybox mount -t sysfs sysfs /sys']
 for name,_ in CASES:
  for arm in ['before','after']:
   label=name+'-'+arm;d=B/name;files.extend([(d/(arm+'.o'),label+'.o'),(d/(arm+'.fields'),label+'.fields')]);commands.append('/loader /'+label+'.o /output/'+label+' /'+label+'.fields > /output/'+label+'.load.log 2>&1')
 commands.append('for file in /output/*; do /bin/busybox gzip "$file"; done')
 out=g.guest('cores-with-real-callers',K/'arch/x86/boot/bzImage','\n'.join(commands),files)
 for name,data in out.items():(R/('cores-with-real-callers-'+name)).write_bytes(data)
def fixture():
 t=ROOT/'tests/typed-kernel-memory'
 run('fixture-entry',['clang-18','-O2','-g','-fshort-wchar','-fno-builtin','-emit-llvm','-c',t/'periodic_bitmap_entry.c','-o',B/'entry.bc'])
 run('fixture-source-link',['llvm-link-18',CASES[2][1],B/'entry.bc','-o',B/'fixture-linked.bc'])
 run('fixture-convention',[B/'fixture-link' if (B/'fixture-link').exists() else ROOT/'.build/u-short-source-loops/fixture-link',B/'fixture-linked.bc',B/'fixture-source.bc'])
 run('native-object',['clang-18','-O2','-c',B/'fixture-source.bc','-o',B/'native.o'])
 run('native-executor',['clang++-18','-O2','-static','-DNATIVE',t/'periodic_bitmap_execute.cpp',B/'native.o','-o',B/'native'])
 inc=['-I'+str(ROOT/'kernel'/p) for p in ['tools/lib','tools/include','tools/include/uapi']]
 run('bpf-executor',['clang++-18','-O2','-static',*inc,t/'periodic_bitmap_execute.cpp','/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a','-lelf','-lz','-lzstd','-o',B/'bpf'])
 current=B/'fixture-source.bc'
 for stage,plugins,passes in IDENTITY['lowering_stages']:
  out=B/('fixture-'+stage+'.bc');run('fixture-'+stage,['opt-18',*['-load-pass-plugin='+str(B/'loop-counts.so' if p=='loop-counts' else P/(p+'.so')) for p in plugins],'-passes='+passes,current,'-o',out]);current=out
 run('fixture-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',current,'-o',B/'fixture.o'])
def execution(native):
 s=importlib.util.spec_from_file_location('progress_execution_guest',ROOT/'experiments/u-imports/bounded-loop-callbacks-20261013.py');g=importlib.util.module_from_spec(s);sys.modules[s.name]=g;s.loader.exec_module(g);g.BUILD=B;g.RAW=R
 mode='native' if native else 'bpf';files=[(B/mode,'execute')]
 if not native:files.append((B/'fixture.o','fixture.o'))
 image=Path('/workspaces/canonical/20261006-2d3e88d9f/image.bzImage') if native else K/'arch/x86/boot/bzImage'
 out=g.guest(mode+'-periodic-bitmap',image,files,['/bin/busybox mkdir -p /sys','/bin/busybox mount -t sysfs sysfs /sys','/execute '+('original' if native else '/fixture.o')+' > /output/records 2>&1','echo $? > /output/rc']);assert out['rc'].strip()==b'0'
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('action',choices=['prepare','scope','fixture','native','bpf']);x=a.parse_args();B.mkdir(exist_ok=True);R.mkdir(exist_ok=True)
 if x.action in ['native','bpf']:execution(x.action=='native')
 else:globals()[x.action]()
