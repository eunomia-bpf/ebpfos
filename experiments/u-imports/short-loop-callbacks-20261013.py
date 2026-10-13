#!/usr/bin/env python3
"""Scoped short finite-loop checks and separate-native execution.

Restore compiler-and-selected-inputs.tar.gz under .build/u-short-source-loops.
Canonical IR/BTF/images stay in place. This runner never compiles the image.
"""
import argparse,csv,gzip,importlib.util,json,os,re,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('u_short_base',ROOT/'experiments/u-imports/multiple-loop-callbacks-20261013.py')
m=importlib.util.module_from_spec(spec);sys.modules[spec.name]=m;spec.loader.exec_module(m)
B=ROOT/'.build/u-short-source-loops';R=ROOT/'results/u-short-source-loops-20261013'
m.B=B;m.R=R;m.u.BUILD=B;m.u.RAW=R
m.products=m.PRODUCTS=m.P=B/'frozen-products';m.PLUGIN=B/'loop-counts.so'
m.identity=json.loads(gzip.decompress((B/'frozen-identity.json.gz').read_bytes())) if (B/'frozen-identity.json.gz').exists() else {}
def command(label,args):return m.command(label,args)
def build(frozen):
 m.build(frozen)
 source=B/'compiler' if frozen else ROOT
 flags=subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','all'],text=True).split()
 command('build-fixture-link',['clang++-18','-O2',*flags,'-std=c++17',source/'tests/typed-kernel-memory/link_source_calling_conventions.cpp','-o',B/'fixture-link'])
def controls():
 command('source-and-host-controls',['python3',ROOT/'tools/componentizer/idioms/test_bounded_loop_callbacks.py','--plugin',m.PLUGIN,'--out',B/'controls'])
def prepare():
 for index,name in [(11291,'inactive_is_low'),(15386,'int_sqrt')]:
  d=B/name;d.mkdir(exist_ok=True);current=B/'prepared-source'/f'{index}.bc'
  for stage,plugins,passes in m.identity['lowering_stages']:
   if stage=='types':break
   output=d/(stage+'.bc')
   command(name+'-'+stage,['opt-18',*['-load-pass-plugin='+str(m.P/(p+'.so')) for p in plugins],'-passes='+passes,current,'-o',output]);current=output
  for arm,plugin in [('before',B/'before.so'),('after',m.PLUGIN)]:
   refined=d/(arm+'.bc')
   command(name+'-'+arm,['opt-18','-load-pass-plugin='+str(plugin),'-passes=ebpfos-bounded-loop-callbacks,ebpfos-scalar-computations,verify',current,'-o',refined])
   for stage,plugins,passes in m.identity['lowering_stages']:
    if stage=='types':command(name+'-'+arm+'-types',['opt-18',*['-load-pass-plugin='+str(m.P/(p+'.so')) for p in plugins],'-passes='+passes,refined,'-o',d/(arm+'-types.bc')])
   driver=d/(arm+'-driver.bc')
   command(name+'-'+arm+'-driver',[m.P/'driver','--input',d/(arm+'-types.bc'),'--entry',name,'--btf',m.u.KERNEL/'vmlinux','--out',driver])
   command(name+'-'+arm+'-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',driver,'-o',d/(arm+'.o')])
   command(name+'-'+arm+'-fields',[m.P/'field-tool','--input',driver,'--btf',m.u.KERNEL/'vmlinux','--table',d/(arm+'.scalar'),'--load-table',d/(arm+'.fields'),'--report',d/(arm+'.sites')])
def fixture():
 t=ROOT/'tests/typed-kernel-memory'
 command('fixture-entry',['clang-18','-O2','-g','-fno-builtin','-fshort-wchar','-emit-llvm','-c',t/'short_loop_entry.c','-o',B/'entry.bc'])
 command('fixture-link',['llvm-link-18',B/'prepared-source/11291.bc',B/'entry.bc','-o',B/'fixture-linked.bc'])
 command('fixture-convention',[B/'fixture-link',B/'fixture-linked.bc',B/'fixture-source.bc'])
 command('fixture-native-object',['clang-18','-O2','-c',B/'fixture-source.bc','-o',B/'native.o'])
 command('fixture-native-executor',['clang++-18','-O2','-static','-DNATIVE',t/'short_loop_execute.cpp',B/'native.o','-o',B/'native'])
 includes=['-I'+str(ROOT/'kernel'/p) for p in ['tools/lib','tools/include','tools/include/uapi']]
 command('fixture-bpf-executor',['clang++-18','-O2','-static',*includes,t/'short_loop_execute.cpp','/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a','-lelf','-lz','-lzstd','-o',B/'bpf'])
 command('fixture-private',['opt-18','-passes=internalize,globaldce,verify','-internalize-public-api-list=short_loop_entry,short_loop_input,short_loop_license',B/'fixture-source.bc','-o',B/'fixture-private.bc'])
 current=B/'fixture-private.bc'
 for stage,plugins,passes in m.identity['lowering_stages']:
  if stage=='types':break
  output=B/('fixture-'+stage+'.bc')
  command('fixture-'+stage,['opt-18',*['-load-pass-plugin='+str(m.P/(p+'.so')) for p in plugins],'-passes='+passes,current,'-o',output]);current=output
 command('fixture-callbacks',['opt-18','-load-pass-plugin='+str(m.PLUGIN),'-passes=ebpfos-bounded-loop-callbacks,ebpfos-scalar-computations,verify',current,'-o',B/'fixture-callbacks.bc'])
 for stage,plugins,passes in m.identity['lowering_stages']:
  if stage=='types':command('fixture-types',['opt-18',*['-load-pass-plugin='+str(m.P/(p+'.so')) for p in plugins],'-passes='+passes,B/'fixture-callbacks.bc','-o',B/'fixture-types.bc'])
 command('fixture-abi',['opt-18','-load-pass-plugin='+str(m.P/'abi.so'),'-passes=ebpfos-abi-debug,verify',B/'fixture-types.bc','-o',B/'fixture-abi.bc'])
 command('fixture-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',B/'fixture-abi.bc','-o',B/'fixture.o'])
def execution(native):
 label=('native' if native else 'bpf')+'-matching-call-loops'
 files=[(B/('native' if native else 'bpf'),'execute')]
 if not native:files.append((B/'fixture.o','program.o'))
 image=Path('/workspaces/canonical/20261006-2d3e88d9f/image.bzImage') if native else m.u.KERNEL/'arch/x86/boot/bzImage'
 out=m.u.guest(label,image,files,['/bin/busybox mkdir -p /sys','/bin/busybox mount -t sysfs sysfs /sys','/execute '+('original' if native else '/program.o')+' > /output/records 2>&1','echo $? > /output/rc'])
 if out['rc'].strip()!=b'0':raise RuntimeError('execution failed: '+out['records'].decode()[-1000:])
 print(out['records'].decode()[-500:])
def scope():
 g=m.load('u_short_guest',ROOT/'experiments/u-imports/atomic-retry-20261011.py');g.BUILD=B/'guests';g.BUILD.mkdir(exist_ok=True);g.RAW=R
 original=g.GuestProcess
 class Larger(original):
  def __init__(self,argv,**kwargs):
   argv=list(argv);argv[argv.index('-m')+1]='4096';super().__init__(argv,**kwargs)
 g.GuestProcess=Larger
 objects=[(name+'-'+arm,B/name/(arm+'.o'),B/name/(arm+'.fields')) for name in ['inactive_is_low','int_sqrt'] for arm in ['before','after']]
 objects += [(name,B/name/'program.o',B/name/'fields.table') for name in m.SIX]
 files=[(B/'loader','loader')];commands=['/bin/busybox mkdir -p /sys','/bin/busybox mount -t sysfs sysfs /sys']
 for name,obj,fields in objects:
  files += [(obj,name+'.o'),(fields,name+'.fields')]
  commands += ['/loader /'+name+'.o /output/'+name+' /'+name+'.fields > /output/'+name+'.load.log 2>&1','echo $? > /output/'+name+'.rc']
 out=g.guest('prepared-short-branching-loops',m.u.KERNEL/'arch/x86/boot/bzImage','\n'.join(commands),files)
 for name,data in out.items():
  (R/('prepared-short-branching-loops-'+name+'.gz')).write_bytes(gzip.compress(data))
  if name.endswith('.json'):print(name,data.decode())
def readback():
 rows=[]
 for prefix in ['short-branching-loops','prepared-short-branching-loops']:
  for p in sorted(R.glob(prefix+'-*.json.gz')):
   if '.log-' in p.name:continue
   record=json.loads(gzip.decompress(p.read_bytes()))
   if record.get('stage')!='load':continue
   name=p.name[len(prefix)+1:-8];text=gzip.decompress((R/(prefix+'-'+name+'.verifier.gz')).read_bytes()).decode()
   match=re.search(r'processed (\d+) insns .* total_states (\d+) peak_states (\d+)',text)
   verdict='admit' if record['rc']==0 else 'work limit' if 'program is too large' in text else 'infinite loop' if 'infinite loop detected' in text else 'argument ABI'
   row=dict(kind='load',run=prefix,function=name,load_rc=record['rc'],slots=record['load_instructions'],globals=record['global_functions'],verdict=verdict,raw=str(p.relative_to(ROOT)))
   if match:row.update(zip(['processed','total_states','peak_states'],match.groups()))
   rows.append(row)
 def records(mode):return [line for line in gzip.decompress((R/(mode+'-matching-call-loops-records.gz')).read_bytes()).splitlines() if line.startswith((b'RESULT,',b'COMPLETED,'))]
 native,bpf=records('native'),records('bpf')
 if native!=bpf or len(native)!=2049:raise RuntimeError('native mismatch')
 for line in bpf[:-1]:rows.append(dict(kind='execution',run='separate native / BPF',function='inactive_is_low',**dict(zip(['case','inactive','active','index','result','prefix','left','right'],line.decode().split(',')[1:])),raw='results/u-short-source-loops-20261013/{native,bpf}-matching-call-loops-records.gz'))
 columns=['kind','run','function','load_rc','slots','processed','total_states','peak_states','globals','verdict','case','inactive','active','index','result','prefix','left','right','raw']
 output=ROOT/'experiments/u-imports/short-loop-callbacks-20261013.csv'
 with output.open('w',newline='') as file:
  writer=csv.DictWriter(file,fieldnames=columns,lineterminator='\n');writer.writeheader();writer.writerows(rows)
 if output.stat().st_size>1000000:raise RuntimeError('extract exceeds 1 MB')
 print('rows',len(rows),'native matches',len(bpf)-1)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('action',choices=['build','controls','prepare','group_prepare','fixture','native','bpf','scope','readback']);p.add_argument('--frozen',action='store_true');a=p.parse_args();B.mkdir(exist_ok=True);R.mkdir(exist_ok=True)
 if a.action=='build':build(a.frozen)
 elif a.action=='group_prepare':m.group_prepare()
 elif a.action in ('native','bpf'):execution(a.action=='native')
 else:globals()[a.action]()
