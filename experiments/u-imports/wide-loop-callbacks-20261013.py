#!/usr/bin/env python3
"""Scoped wider-loop source checks; no whole-image compilation or load."""
import argparse,csv,gzip,importlib.util,json,os,re,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('u_wide_base',ROOT/'experiments/u-imports/bounded-loop-callbacks-20261013.py')
u=importlib.util.module_from_spec(spec);sys.modules[spec.name]=u;spec.loader.exec_module(u)
B=ROOT/'.build/u-wide-loop-callbacks';R=ROOT/'results/u-wide-loop-callbacks-20261013'
P=B/'frozen-products';u.BUILD=B;u.RAW=R
SIX=['ktime_get_coarse_real_ts64_mg','pcpu_chunk_refresh_hint','__lookup_mnt','_find_next_zero_bit','_find_last_bit','strcmp']
def command(label,args,env=None):return u.command(label,args,env)
def stages():return json.loads(gzip.decompress((B/'frozen-identity.json.gz').read_bytes()))['lowering_stages']
def plugin(name):return B/'arg-packets.so' if name=='arg-packets' else P/(name+'.so')
def environment():
 env={k:v for k,v in os.environ.items() if k not in ['EBPFOS_NATIVE_SET','EBPFOS_NATIVE_INLINE_IR']}
 env.update(P_X86_TABLE='/workspaces/canonical/20261006-2d3e88d9f/p-source-table.tsv',EBPFOS_TYPE_BTF=str(u.KERNEL/'vmlinux'),EBPFOS_STATIC_CALL_BTF='/workspaces/canonical/20261006-2d3e88d9f/vmlinux.btf')
 return env
def build(frozen):
 source=B/'compiler' if frozen else ROOT
 flags=subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','all'],text=True).split()
 includes=['-I'+str(ROOT/'kernel'/p) for p in ['tools/lib','tools/include','tools/include/uapi']]
 for name,path in [('loop-counts','tools/componentizer/idioms/constant_loop_counts.cpp'),('arg-packets','tools/componentizer/idioms/scalar_arg_packets.cpp')]:
  command('build-'+name,['clang++-18','-O2','-shared','-fPIC',*flags,'-std=c++17',*includes,source/path,*(['-l:libbpf.so.1','-lelf','-lz'] if name=='arg-packets' else []),'-o',B/(name+'.so')])
 for name in ['field_authority','field_authority_load']:
  command('build-'+name,['clang-18','-O2',*includes,'-c',source/('tools/componentizer/idioms/'+name+'.c'),'-o',B/(name+'.o')])
 command('build-loader',['clang++-18','-O2','-static',*includes,source/'tools/componentizer/whole_kernel/batch_load.cpp',B/'field_authority.o',B/'field_authority_load.o','/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a','-lelf','-lz','-lzstd','-o',B/'loader'])
 for name,path in [('fixture-layout','zone_loop_layout.cpp'),('fixture-link','link_source_calling_conventions.cpp')]:
  command('build-'+name,['clang++-18','-O2',*flags,'-std=c++17',source/'tests/typed-kernel-memory'/path,'-o',B/name])
def controls():
 for script,args in [('test_bounded_loop_callbacks.py',['--plugin',B/'loop-counts.so']),('test_wide_loop_callbacks.py',['--plugin',B/'loop-counts.so','--packet-plugin',B/'arg-packets.so']),('test_scalar_arg_packets.py',['--plugin',B/'arg-packets.so','--linker',B/'contract-linker'])]:
  command(script,['python3',ROOT/'tools/componentizer/idioms'/script,*args,'--out',B/(script.removesuffix('.py')+'-controls')])
def type_lower(current,target,label):
 for stage,plugins,passes in stages():
  if stage=='types':command(label+'-types',['opt-18',*['-load-pass-plugin='+str(plugin(p)) for p in plugins],'-passes='+passes,current,'-o',target],environment())
def object_lower(current,target,entry,label):
 command(label+'-driver',[P/'driver','--input',current,'--entry',entry,'--btf',u.KERNEL/'vmlinux','--out',target.with_suffix('.driver.bc')],environment())
 command(label+'-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',target.with_suffix('.driver.bc'),'-o',target])
 command(label+'-fields',[P/'field-tool','--input',target.with_suffix('.driver.bc'),'--btf',u.KERNEL/'vmlinux','--table',target.with_suffix('.scalar'),'--load-table',target.with_suffix('.fields'),'--report',target.with_suffix('.sites')],environment())
def prepare():
 name='__zone_watermark_ok';d=B/name;d.mkdir(exist_ok=True);current=B/'source/12394.bc'
 for stage,plugins,passes in stages():
  if stage=='types':break
  output=d/(stage+'.bc');command(name+'-'+stage,['opt-18',*['-load-pass-plugin='+str(plugin(p)) for p in plugins],'-passes='+passes,current,'-o',output],environment());current=output
 for arm,p in [('before',B/'before.so'),('after',B/'loop-counts.so')]:
  refined=d/(arm+'.bc');command(name+'-'+arm,['opt-18','-load-pass-plugin='+str(p),'-passes=ebpfos-bounded-loop-callbacks,ebpfos-scalar-computations,verify',current,'-o',refined],environment())
  typed=d/(arm+'-types.bc');type_lower(refined,typed,name+'-'+arm);object_lower(typed,d/(arm+'.o'),name,name+'-'+arm)
def group_prepare():
 for name in SIX:
  d=B/name;d.mkdir(exist_ok=True)
  command(name+'-refine',['opt-18','-load-pass-plugin='+str(B/'loop-counts.so'),'-passes=ebpfos-finite-loop-calls,ebpfos-finite-loop-call-bounds,ebpfos-bounded-loop-callbacks,ebpfos-scalar-computations,verify',B/'selected'/(name+'.bc'),'-o',d/'refine.bc'],environment())
  type_lower(d/'refine.bc',d/'types.bc',name);object_lower(d/'types.bc',d/'program.o',name,name)
def fixture():
 t=B/'compiler/tests/typed-kernel-memory' if (B/'compiler/tests/typed-kernel-memory/zone_loop_entry.c').exists() else ROOT/'tests/typed-kernel-memory'
 layout,_=command('fixture-layout',[B/'fixture-layout',B/'source/12394.bc']);(B/'zone_layout.h').write_text(layout)
 command('fixture-entry',['clang-18','-O2','-g','-fno-builtin','-fshort-wchar','-ffile-prefix-map='+str(B/'compiler')+'='+str(ROOT),'-I'+str(B),'-emit-llvm','-c',t/'zone_loop_entry.c','-o',B/'entry.bc'])
 command('fixture-link',['llvm-link-18',B/'source/12394.bc',B/'entry.bc','-o',B/'fixture-linked.bc'])
 command('fixture-convention',[B/'fixture-link',B/'fixture-linked.bc',B/'fixture-source.bc'])
 command('fixture-native-object',['clang-18','-O2','-c',B/'fixture-source.bc','-o',B/'native.o'])
 command('fixture-native-executor',['clang++-18','-O2','-static','-DNATIVE',t/'zone_loop_execute.cpp',B/'native.o','-o',B/'native'])
 includes=['-I'+str(ROOT/'kernel'/p) for p in ['tools/lib','tools/include','tools/include/uapi']]
 command('fixture-bpf-executor',['clang++-18','-O2','-static',*includes,t/'zone_loop_execute.cpp','/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a','-lelf','-lz','-lzstd','-o',B/'bpf'])
 # Retain the measured Linux function's public boundary. Otherwise ordinary
 # interprocedural specialization captures the fixture's private map buffer,
 # replacing the original six-argument interface being tested.
 command('fixture-private',['opt-18','-passes=internalize,globaldce,verify','-internalize-public-api-list=zone_loop_entry,zone_loop_input,zone_loop_license,__zone_watermark_ok',B/'fixture-source.bc','-o',B/'fixture-private.bc'])
 current=B/'fixture-private.bc'
 for stage,plugins,passes in stages():
  if stage=='types':break
  output=B/('fixture-'+stage+'.bc');command('fixture-'+stage,['opt-18',*['-load-pass-plugin='+str(plugin(p)) for p in plugins],'-passes='+passes,current,'-o',output],environment());current=output
 command('fixture-callbacks',['opt-18','-load-pass-plugin='+str(B/'loop-counts.so'),'-passes=ebpfos-bounded-loop-callbacks,ebpfos-scalar-computations,verify',current,'-o',B/'fixture-callbacks.bc'])
 type_lower(B/'fixture-callbacks.bc',B/'fixture-types.bc','fixture')
 command('fixture-abi',['opt-18','-load-pass-plugin='+str(P/'abi.so'),'-passes=ebpfos-abi-debug,verify',B/'fixture-types.bc','-o',B/'fixture-abi.bc'])
 command('fixture-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',B/'fixture-abi.bc','-o',B/'fixture.o'])
def execution(native):
 label=('native' if native else 'bpf')+'-wide-zone-loops';files=[(B/('native' if native else 'bpf'),'execute')]
 if not native:files.append((B/'fixture.o','program.o'))
 image=Path('/workspaces/canonical/20261006-2d3e88d9f/image.bzImage') if native else u.KERNEL/'arch/x86/boot/bzImage'
 out=u.guest(label,image,files,['/bin/busybox mkdir -p /sys','/bin/busybox mount -t sysfs sysfs /sys','/execute '+('original' if native else '/program.o')+' > /output/records 2>&1','echo $? > /output/rc'])
 print(out['records'].decode()[-1500:],flush=True)
 if out['rc'].strip()!=b'0':raise RuntimeError('execution failed')
def scope():
 spec=importlib.util.spec_from_file_location('u_wide_guest',ROOT/'experiments/u-imports/atomic-retry-20261011.py');g=importlib.util.module_from_spec(spec);sys.modules[spec.name]=g;spec.loader.exec_module(g)
 g.BUILD=B/'guests';g.BUILD.mkdir(exist_ok=True);g.RAW=R;original=g.GuestProcess
 class Larger(original):
  def __init__(self,argv,**kw):
   argv=list(argv);argv[argv.index('-m')+1]='4096';super().__init__(argv,**kw)
 g.GuestProcess=Larger
 objects=[('__zone_watermark_ok-'+arm,B/'__zone_watermark_ok'/(arm+'.o'),B/'__zone_watermark_ok'/(arm+'.fields')) for arm in ['before','after']]+[(name,B/name/'program.o',B/name/'program.fields') for name in SIX]
 files=[(B/'loader','loader')];commands=['/bin/busybox mkdir -p /sys','/bin/busybox mount -t sysfs sysfs /sys']
 for label,obj,fields in objects:
  files += [(obj,label+'.o'),(fields,label+'.fields')];commands += ['/loader /'+label+'.o /output/'+label+' /'+label+'.fields > /output/'+label+'.load.log 2>&1','echo $? > /output/'+label+'.rc']
 commands.append('for file in /output/*; do /bin/busybox gzip "$file"; done')
 out=g.guest('wide-loop-final-group',u.KERNEL/'arch/x86/boot/bzImage','\n'.join(commands),files)
 for name,data in out.items():
  (R/('wide-loop-final-group-'+name)).write_bytes(data)
  if name.endswith('.json.gz'):print(name,gzip.decompress(data).decode().strip(),flush=True)
def readback():
 rows=[]
 for p in sorted(R.glob('wide-loop-final-group-*.json.gz')):
  row=json.loads(gzip.decompress(p.read_bytes()))
  if not isinstance(row,dict) or row.get('stage')!='load':continue
  text=gzip.decompress(p.with_name(p.name.replace('.json.gz','.verifier.gz')).read_bytes()).decode()
  row.update(kind='load',function=p.name[len('wide-loop-final-group-'):-8],raw=str(p.relative_to(ROOT)))
  m=re.search(r'processed (\d+) insns .* total_states (\d+) peak_states (\d+)',text)
  if m:row.update(zip(['processed','total_states','peak_states'],m.groups()))
  row['verdict']='admit' if not row['rc'] else 'incomplete log' if row['verifier_log_full'] else 'work limit' if 'program is too large' in text else 'jump limit' if 'jumps is too complex' in text else 'infinite loop' if 'infinite loop detected' in text else text[-700:]
  rows.append(row)
 for name,relative,rc in [('captured-map fixture','first-fixture/bpf-wide-zone-loops-verifier.log.gz',-22),('original-interface fixture','bpf-wide-zone-loops-verifier.log.gz',0)]:
  path=R/relative;text=gzip.decompress(path.read_bytes()).decode()
  m=re.search(r'processed (\d+) insns .* total_states (\d+) peak_states (\d+)',text);assert m
  rows.append(dict(kind='fixture load',function=name,rc=rc,**dict(zip(['processed','total_states','peak_states'],m.groups())),verdict='admit' if not rc else 'unbounded map offset',raw=str(path.relative_to(ROOT))))
 def records(mode):return [s for s in gzip.decompress((R/(mode+'-wide-zone-loops-records.gz')).read_bytes()).splitlines() if s.startswith((b'RESULT,',b'COMPLETED,'))]
 native,bpf=records('native'),records('bpf');assert native==bpf and len(bpf)==2049
 for line in bpf[:-1]:rows.append(dict(kind='execution',function='__zone_watermark_ok',**dict(zip(['case','mark','free_pages','reserved','reserve','free_orders','order','class_index','flags','result','prefix','left','right'],line.decode().split(',')[1:])),raw='results/u-wide-loop-callbacks-20261013/{native,bpf}-wide-zone-loops-records.gz'))
 columns=list(dict.fromkeys(k for row in rows for k in row))
 out=ROOT/'experiments/u-imports/wide-loop-callbacks-20261013.csv'
 with out.open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=columns,lineterminator='\n');w.writeheader();w.writerows(rows)
 assert out.stat().st_size<=1000000;print('rows',len(rows),'native matches',len(bpf)-1)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('action',choices=['build','controls','prepare','group_prepare','fixture','native','bpf','scope','readback']);p.add_argument('--frozen',action='store_true');a=p.parse_args();B.mkdir(exist_ok=True);R.mkdir(exist_ok=True)
 if a.action=='build':build(a.frozen)
 elif a.action in ['native','bpf']:execution(a.action=='native')
 else:globals()[a.action]()
