#!/usr/bin/env python3
"""Replay the 28 WK callback preparation failures and six BusyBox controls."""
import argparse,csv,gzip,importlib.util,json,os,re,resource,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];B=ROOT/'.build/u-callback-debug';R=ROOT/'results/u-callback-debug-20261013';P=B/'frozen-products'
spec=importlib.util.spec_from_file_location('u_debug_base',ROOT/'experiments/u-imports/bounded-loop-callbacks-20261013.py');u=importlib.util.module_from_spec(spec);sys.modules[spec.name]=u;spec.loader.exec_module(u);u.BUILD=B;u.RAW=R
SIX=['ktime_get_coarse_real_ts64_mg','pcpu_chunk_refresh_hint','__lookup_mnt','_find_next_zero_bit','_find_last_bit','strcmp']
def identity():return json.loads(gzip.decompress((B/'identity.json.gz').read_bytes()))
def environment():
 env={k:v for k,v in os.environ.items() if k not in ['EBPFOS_NATIVE_SET','EBPFOS_NATIVE_INLINE_IR']}
 env.update(EBPFOS_STATIC_CALL_BTF='/workspaces/canonical/20261006-2d3e88d9f/vmlinux.btf',EBPFOS_TYPE_BTF=identity()['kernel_build']+'/vmlinux',EBPFOS_ASM_FILES_FEATURES='/workspaces/canonical/20261006-2d3e88d9f/feature-bits.tsv',P_X86_TABLE='/workspaces/canonical/20261006-2d3e88d9f/p-source-table.tsv');return env
def run(label,args,expect=0):
 args=list(map(str,args));p=subprocess.run(args,env=environment(),capture_output=True)
 (R/(label+'.gz')).write_bytes(gzip.compress((json.dumps(dict(argv=args,rc=p.returncode))+'\n').encode()+p.stdout+p.stderr))
 if expect is not None and p.returncode!=expect:raise RuntimeError(label+': '+p.stderr.decode(errors='replace')[-1500:])
 return p.returncode,p.stderr.decode(errors='replace')
def affected():return [r for r in csv.DictReader((B/'affected.csv').open()) if r['stage']=='refine']
def stage(name,current,output,label,loop=None):
 _,plugins,passes=next(s for s in identity()['lowering_stages'] if s[0]==name)
 return run(label,['opt-18',*['-load-pass-plugin='+str(loop if p=='loop-counts' and loop else P/(p+'.so')) for p in plugins],'-passes='+passes,current,'-o',output],None)
def build(frozen):
 source=B/'compiler' if frozen else ROOT;flags=subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','all'],text=True).split()
 run('build',['clang++-18','-O2','-shared','-fPIC',*flags,'-std=c++17',source/'tools/componentizer/idioms/constant_loop_counts.cpp','-o',B/'loop-counts.so'])
def controls():
 run('debug-controls',['python3',ROOT/'tools/componentizer/idioms/test_callback_debug.py','--plugin',B/'loop-counts.so','--before',B/'before.so','--out',B/'debug-controls'])
 run('loop-controls',['python3',ROOT/'tools/componentizer/idioms/test_bounded_loop_callbacks.py','--plugin',B/'loop-counts.so','--out',B/'controls'])
def prepare():
 rows=[]
 for row in affected():
  d=B/row['id'];d.mkdir(exist_ok=True);prefix=row['id']
  if not (d/'driver.bc').exists():
   if not (d/'source.bc').exists():run(prefix+'-source',[P/'linker','--input',ROOT/'.build/wk-whole-kernel/20261013T084455Z/prepared/linked.bc','--members',d/'members','--entry',row['function'],'--out',d/'source.bc','--graph',d/'graph.tsv'])
   run(prefix+'-driver',[P/'driver','--input',d/'source.bc','--entry',row['function'],'--btf','/workspaces/canonical/20261006-2d3e88d9f/vmlinux.btf','--out',d/'driver.bc'])
  current=d/'driver.bc'
  for name,_,_ in identity()['lowering_stages']:
   if name=='refine':break
   rc,text=stage(name,current,d/(name+'.bc'),prefix+'-'+name);assert not rc,text[-800:];current=d/(name+'.bc')
  for arm,loop in [('before',B/'before.so'),('after',B/'loop-counts.so')]:
   output=d/(arm+'.bc');rc,text=stage('refine',current,output,prefix+'-'+arm,loop)
   rows.append(dict(id=prefix,function=row['function'],stage='refine',arm=arm,rc=rc,debug_failure='must have a !dbg location' in text,raw=str((R/(prefix+'-'+arm+'.gz')).relative_to(ROOT))));print(prefix,row['function'],arm,rc,flush=True)
   if arm=='before' or rc:continue
   rc,text=stage('types',output,d/'types.bc',prefix+'-types');assert not rc,text[-1000:]
   rows.append(dict(id=prefix,function=row['function'],stage='types',arm=arm,rc=rc,debug_failure=False,raw=str((R/(prefix+'-types.gz')).relative_to(ROOT))))
   rc,text=stage('assembly-requirements',d/'types.bc',d/'final.bc',prefix+'-assembly-requirements');assert not rc,text[-1000:]
   run(prefix+'-codegen',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',d/'final.bc','-o',d/'program.o'])
   rows.append(dict(id=prefix,function=row['function'],stage='codegen',arm=arm,rc=0,debug_failure=False,raw=str((R/(prefix+'-codegen.gz')).relative_to(ROOT))))
   fields(d/'final.bc',d/'fields.table',prefix)
 (B/'preparation.json').write_text(json.dumps(rows,indent=2)+'\n')
def fields(input,table,label):run(label+'-fields',[P/'field-tool','--input',input,'--btf',identity()['kernel_build']+'/vmlinux','--table',table.with_suffix('.scalar'),'--load-table',table,'--report',table.with_suffix('.sites')])
def group_prepare():
 for name in SIX:
  d=B/name;d.mkdir(exist_ok=True)
  run(name+'-refine',['opt-18','-load-pass-plugin='+str(B/'loop-counts.so'),'-passes=ebpfos-finite-loop-calls,ebpfos-finite-loop-call-bounds,ebpfos-bounded-loop-callbacks,ebpfos-scalar-computations,verify',B/'selected'/(name+'.bc'),'-o',d/'refine.bc'])
  rc,text=stage('types',d/'refine.bc',d/'types.bc',name+'-types');assert not rc,text[-1000:]
  run(name+'-driver',[P/'driver','--input',d/'types.bc','--entry',name,'--btf',identity()['kernel_build']+'/vmlinux','--out',d/'driver.bc'])
  run(name+'-codegen',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',d/'driver.bc','-o',d/'program.o']);fields(d/'driver.bc',d/'fields.table',name)
def fixture():
 t=B/'compiler/tests/typed-kernel-memory' if (B/'compiler/tests/typed-kernel-memory/callback_debug_source.c').exists() else ROOT/'tests/typed-kernel-memory'
 prefix='-ffile-prefix-map='+str(B/'compiler')+'='+str(ROOT)
 run('fixture-source',['clang-18','-O0','-g',prefix,'-Xclang','-disable-O0-optnone','-emit-llvm','-c',t/'callback_debug_source.c','-o',B/'raw-source-fixture.bc'])
 run('fixture-promote',['opt-18','-passes=mem2reg,verify',B/'raw-source-fixture.bc','-o',B/'source-fixture.bc'])
 for name in ['observe','entry']:run('fixture-'+name,['clang-18','-O2','-g',prefix,'-fno-builtin','-emit-llvm','-c',t/('callback_debug_'+name+'.c'),'-o',B/(name+'-fixture.bc')])
 run('native-link',['llvm-link-18',B/'source-fixture.bc',B/'entry-fixture.bc',B/'observe-fixture.bc','-o',B/'native.bc']);run('fixture-prepare-values',[P/'units','--input',B/'native.bc','--prepare','--out',B/'fixture-prepared.bc'])
 for arm,loop,rc in [('before',B/'before.so',-6),('after',B/'loop-counts.so',0)]:run('fixture-'+arm,['opt-18','-load-pass-plugin='+str(loop),'-passes=ebpfos-bounded-loop-callbacks,ebpfos-scalar-computations,verify',B/'fixture-prepared.bc/linked.bc','-o',B/('fixture-'+arm+'.bc')],rc)
 rc,text=stage('types',B/'fixture-after.bc',B/'fixture-types.bc','fixture-types');assert not rc,text[-1000:]
 run('fixture-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',B/'fixture-types.bc','-o',B/'fixture.o'])
 run('native-object',['clang-18','-O2','-c',B/'native.bc','-o',B/'native.o']);run('native-executor',['clang++-18','-O2','-static','-DNATIVE',t/'callback_debug_execute.cpp',B/'native.o','-o',B/'native'])
 inc=['-I'+str(ROOT/'kernel'/p) for p in ['tools/lib','tools/include','tools/include/uapi']]
 run('bpf-executor',['clang++-18','-O2','-static',*inc,t/'callback_debug_execute.cpp','/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a','-lelf','-lz','-lzstd','-o',B/'bpf'])
def execution(native):
 mode='native' if native else 'bpf';image=Path('/workspaces/canonical/20261006-2d3e88d9f/image.bzImage') if native else Path(identity()['kernel_build'])/'arch/x86/boot/bzImage';files=[(B/mode,'execute')]
 if not native:files.append((B/'fixture.o','program.o'))
 out=u.guest(mode+'-callback-debug',image,files,['/bin/busybox mkdir -p /sys','/bin/busybox mount -t sysfs sysfs /sys','/execute '+('original' if native else '/program.o')+' > /output/records 2>&1','echo $? > /output/rc']);print(out['records'].decode()[-1000:],flush=True);assert out['rc'].strip()==b'0'
def scope():
 s=importlib.util.spec_from_file_location('u_debug_guest',ROOT/'experiments/u-imports/atomic-retry-20261011.py');g=importlib.util.module_from_spec(s);sys.modules[s.name]=g;s.loader.exec_module(g);g.BUILD=B/'guests';g.BUILD.mkdir(exist_ok=True);g.RAW=R;original=g.GuestProcess
 class Larger(original):
  def __init__(self,args,**kw):
   args=list(args);args[args.index('-m')+1]='4096';super().__init__(args,**kw)
 g.GuestProcess=Larger
 objects=[(r['id'],B/r['id']/'program.o',B/r['id']/'fields.table') for r in affected()]+[(n,B/n/'program.o',B/n/'fields.table') for n in SIX];files=[(B/'loader','loader')];commands=['/bin/busybox mkdir -p /sys','/bin/busybox mount -t sysfs sysfs /sys']
 for label,obj,table in objects:
  files += [(obj,label+'.o'),(table,label+'.fields')];commands += ['/loader /'+label+'.o /output/'+label+' /'+label+'.fields > /output/'+label+'.load.log 2>&1','echo $? > /output/'+label+'.rc']
 commands.append('for file in /output/*; do /bin/busybox gzip "$file"; done');out=g.guest('callback-debug-regression-group',Path(identity()['kernel_build'])/'arch/x86/boot/bzImage','\n'.join(commands),files)
 for name,data in out.items():(R/('callback-debug-regression-group-'+name)).write_bytes(data)
def readback():
 rows=json.loads((B/'preparation.json').read_text());names={r['id']:r['function'] for r in affected()}
 for label in list(names)+SIX:
  path=R/('callback-debug-regression-group-'+label+'.json.gz');row=json.loads(gzip.decompress(path.read_bytes()));t=gzip.decompress(path.with_name(path.name.replace('.json.gz','.verifier.gz')).read_bytes()).decode();name=names.get(label,label);encoded='__wk_btf_'+name.encode().hex()
  safe=bool(re.search(r"\('"+re.escape(encoded)+r"'\) is safe for any args",t));m=re.search(r'processed (\d+) insns .* total_states (\d+) peak_states (\d+)',t)
  row.update(kind='load',id=label,function=name,own_body_admitted=safe,raw=str(path.relative_to(ROOT)),diagnostic='admit' if not row['rc'] else t.splitlines()[-2])
  if m:row.update(zip(['processed','total_states','peak_states'],m.groups()))
  rows.append(row)
 def records(mode):return [s for s in gzip.decompress((R/(mode+'-callback-debug-records.gz')).read_bytes()).splitlines() if s.startswith((b'RESULT,',b'COMPLETED,'))]
 native,bpf=records('native'),records('bpf');assert native==bpf and len(bpf)==513
 for line in bpf[:-1]:rows.append(dict(kind='execution',function='static callback source control',**dict(zip(['case','token','seed','result','effects','prefix','left','right'],line.decode().split(',')[1:])),raw='results/u-callback-debug-20261013/{native,bpf}-callback-debug-records.gz'))
 keys=list(dict.fromkeys(k for row in rows for k in row));out=ROOT/'experiments/u-imports/callback-debug-20261013.csv'
 with out.open('w',newline='') as file:
  writer=csv.DictWriter(file,fieldnames=keys,lineterminator='\n');writer.writeheader();writer.writerows(rows)
 assert out.stat().st_size<=1000000;print('rows',len(rows),'matched complete calls',len(bpf)-1)
if __name__=='__main__':
 resource.setrlimit(resource.RLIMIT_CORE,(0,0));p=argparse.ArgumentParser();p.add_argument('action',choices=['build','controls','prepare','group_prepare','fixture','native','bpf','scope','readback']);p.add_argument('--frozen',action='store_true');a=p.parse_args();B.mkdir(exist_ok=True);R.mkdir(exist_ok=True)
 if a.action=='build':build(a.frozen)
 elif a.action in ['native','bpf']:execution(a.action=='native')
 else:globals()[a.action]()
