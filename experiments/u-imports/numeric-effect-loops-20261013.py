#!/usr/bin/env python3
"""Four scoped originals; ordinary source effects through stock iterators."""
import argparse,csv,gzip,hashlib,importlib.util,json,os,re,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];B=ROOT/'.build/u-numeric-effect-loops';R=ROOT/'results/u-numeric-effect-loops-20261013'
CORE=ROOT/'.build/u-core-loop-progress';P=CORE/'frozen-products';IMAGE=ROOT/'.build/p-native-source-prototypes-20261013/image'
IDENTITY=json.load(gzip.open(CORE/'identity.json.gz','rt'))
CORES=['_find_next_bit','find_next_clump8','pcpu_next_md_free_region','pcpu_chunk_refresh_hint']
def run(label,args):
 env={k:v for k,v in os.environ.items() if k not in ['EBPFOS_NATIVE_SET','EBPFOS_NATIVE_INLINE_IR']}
 env.update(EBPFOS_TYPE_BTF=str(IMAGE/'vmlinux'),EBPFOS_STATIC_CALL_BTF='/workspaces/canonical/20261006-2d3e88d9f/vmlinux.btf',
  EBPFOS_ASM_FILES_FEATURES='/workspaces/canonical/20261006-2d3e88d9f/feature-bits.tsv',P_X86_TABLE='/workspaces/canonical/20261006-2d3e88d9f/p-source-table.tsv')
 args=list(map(str,args));p=subprocess.run(args,capture_output=True,env=env);path=R/(label+'.log.gz');attempt=1
 while path.exists():path=R/(label+'.attempt'+str(attempt)+'.log.gz');attempt+=1
 path.write_bytes(gzip.compress((json.dumps(dict(argv=args,rc=p.returncode))+'\n').encode()+p.stdout+p.stderr))
 p.check_returncode();return p.stdout.decode()
def prepare():
 receipts=[]
 for name in CORES:
  source=CORE/name/'memory-lowering.bc';directory=B/name;directory.mkdir(exist_ok=True)
  receipts.append(dict(name=name,path=str(source),sha256=hashlib.sha256(source.read_bytes()).hexdigest()))
  for arm,plugin in [('before',B/'before.so'),('after',B/'loop-counts.so')]:
   stage,plugins,passes=next(x for x in IDENTITY['lowering_stages'] if x[0]=='refine');output=directory/(arm+'.bc')
   run(name+'-'+arm,['opt-18',*['-load-pass-plugin='+str(plugin if p=='loop-counts' else P/(p+'.so')) for p in plugins],'-passes='+passes,source,'-o',output])
   stage,plugins,passes=next(x for x in IDENTITY['lowering_stages'] if x[0]=='types');typed=directory/(arm+'-types.bc')
   run(name+'-'+arm+'-types',['opt-18',*['-load-pass-plugin='+str(P/(p+'.so')) for p in plugins],'-passes='+passes,output,'-o',typed])
   driver=directory/(arm+'-driver.bc');run(name+'-'+arm+'-driver',[P/'driver','--input',typed,'--entry',name,'--btf',IMAGE/'vmlinux','--out',driver])
   run(name+'-'+arm+'-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',driver,'-o',directory/(arm+'.o')])
   run(name+'-'+arm+'-fields',[P/'field-tool','--input',driver,'--btf',IMAGE/'vmlinux','--table',directory/(arm+'.scalar'),
    '--load-table',directory/(arm+'.fields'),'--report',directory/(arm+'.sites')])
 (R/'scope-inputs.json.gz').write_bytes(gzip.compress(json.dumps(receipts).encode()))
def guest(label,image,files,commands):
 spec=importlib.util.spec_from_file_location('numeric_guest',ROOT/'experiments/u-imports/atomic-retry-20261011.py')
 helper=importlib.util.module_from_spec(spec);sys.modules[spec.name]=helper;spec.loader.exec_module(helper)
 helper.BUILD=B/'guests';helper.BUILD.mkdir(exist_ok=True);helper.RAW=R
 result=helper.guest(label,image,commands,files)
 for name,data in result.items():(R/(label+'-'+name+'.gz')).write_bytes(gzip.compress(data))
 return result
def scoped(quiet=False):
 files=[(B/'quiet-loader' if quiet else CORE/'loader','loader')];commands=['/bin/busybox mkdir -p /sys','/bin/busybox mount -t sysfs sysfs /sys']
 for name in CORES:
  for arm in ['before','after']:
   label=name+'-'+arm;directory=B/name
   files.extend([(directory/(arm+'.o'),label+'.o'),(directory/(arm+'.fields'),label+'.fields')])
   command='/loader /'+label+'.o /output/'+label+' /'+label+'.fields > /output/'+label+'.load.log 2>&1'
   if not quiet:command='/bin/busybox timeout -s 9 90 '+command
   commands.extend(['echo BEGIN '+label,command,
    'echo END '+label+' $?'])
 guest('originals-quiet' if quiet else 'originals-labeled',IMAGE/'arch/x86/boot/bzImage',files,'\n'.join(commands))
def scope():scoped()
def quiet_scope():scoped(True)
def fixture():
 run('fixture-source',['clang-18','-O1','-g','-fno-builtin','-target','bpf','-emit-llvm','-c',
  ROOT/'tests/typed-kernel-memory/numeric_effect_entry.c','-o',B/'effect-source.bc'])
 for arm,plugin in [('before',B/'before.so'),('after',B/'loop-counts.so')]:
  run('fixture-'+arm,['opt-18','-load-pass-plugin='+str(plugin),'-passes=ebpfos-bounded-loop-callbacks,verify',B/'effect-source.bc','-o',B/('effect-'+arm+'.bc')])
  run('fixture-'+arm+'-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',B/('effect-'+arm+'.bc'),'-o',B/('effect-'+arm+'.o')])
 run('native-object',['clang-18','-O1','-g','-fno-builtin','-DNATIVE','-c',ROOT/'tests/typed-kernel-memory/numeric_effect_entry.c','-o',B/'native.o'])
 run('native-executor',['clang++-18','-O2','-static','-DNATIVE',ROOT/'tests/typed-kernel-memory/returned_object_execute.cpp',B/'native.o','-o',B/'native'])
 run('fixture-small-source',[B/'controls',B/'effect-source.bc',B/'effect-small-source.bc','byte_scan','3'])
 run('fixture-small',['opt-18','-load-pass-plugin='+str(B/'loop-counts.so'),'-passes=ebpfos-bounded-loop-callbacks,verify',B/'effect-small-source.bc','-o',B/'effect-small.bc'])
 run('fixture-small-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',B/'effect-small.bc','-o',B/'effect-small.o'])
def execution(arm):
 native=arm=='native';files=[(B/'native' if native else ROOT/'.build/u-private-construction/bpf','execute')]
 if not native:files.append((B/('effect-'+arm+'.o'),'fixture.o'))
 image=Path('/workspaces/canonical/20261006-2d3e88d9f/image.bzImage') if native else IMAGE/'arch/x86/boot/bzImage'
 return guest('final-'+arm,image,files,'/bin/busybox mkdir -p /sys\n/bin/busybox mount -t sysfs sysfs /sys\n/execute '+
  ('original' if native else '/fixture.o')+' > /output/records 2>&1\necho $? > /output/rc')
if __name__=='__main__':
 parser=argparse.ArgumentParser();parser.add_argument('phase',choices=['prepare','scope','quiet_scope','fixture','native','before','after','small']);args=parser.parse_args()
 if args.phase in ['native','before','after','small']:execution(args.phase)
 else:globals()[args.phase]()
