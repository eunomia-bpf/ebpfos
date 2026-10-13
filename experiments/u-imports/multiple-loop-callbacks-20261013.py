#!/usr/bin/env python3
"""Scoped multiple-loop replay; never starts a whole-image batch.

Restore compiler-and-selected-inputs.tar.gz into .build/u-multiple-bounded-loops.
Canonical IR, BTF and images remain at their existing paths. Use --frozen to
build the saved compiler; otherwise build current product code.
"""
import argparse,csv,gzip,importlib.util,json,os,re,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
B=ROOT/'.build/u-multiple-bounded-loops';R=ROOT/'results/u-multiple-bounded-loops-20261013'
def load(name,file):
 s=importlib.util.spec_from_file_location(name,file);m=importlib.util.module_from_spec(s);sys.modules[name]=m;s.loader.exec_module(m);return m
u=load('u_multiple_base',ROOT/'experiments/u-imports/bounded-loop-callbacks-20261013.py')
h=u;u.BUILD=B;u.RAW=R
products=PRODUCTS=B/'frozen-products';P=PRODUCTS;PLUGIN=B/'loop-counts.so'
identity=json.loads(gzip.decompress((B/'frozen-identity.json.gz').read_bytes())) if (B/'frozen-identity.json.gz').exists() else {}
env=dict(os.environ,P_X86_TABLE='/workspaces/canonical/20261006-2d3e88d9f/p-source-table.tsv',EBPFOS_TYPE_BTF=str(u.KERNEL/'vmlinux'),EBPFOS_STATIC_CALL_BTF='/workspaces/canonical/20261006-2d3e88d9f/vmlinux.btf')
SIX=['ktime_get_coarse_real_ts64_mg','pcpu_chunk_refresh_hint','__lookup_mnt','_find_next_zero_bit','_find_last_bit','strcmp']
def command(label,args):return u.command(label,args,env)
cmd=command
def build(frozen):
 source=B/'compiler' if frozen else ROOT
 flags=subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','all'],text=True).split()
 command('build-plugin',['clang++-18','-O2','-shared','-fPIC',*flags,'-std=c++17',source/'tools/componentizer/idioms/constant_loop_counts.cpp','-o',PLUGIN])
 command('build-returning-tool',['clang++-18','-O2',*flags,'-std=c++17',source/'tools/componentizer/whole_kernel/returning_steps.cpp','-o',B/'returning-tool'])
def controls():
 for name,folder,tool in [('bounded_loop_callbacks','idioms','plugin'),('relative_cursors','whole_kernel','tool'),('returning_steps','whole_kernel','tool'),('returning_calls','whole_kernel','tool'),('resume_null_checks','whole_kernel','tool')]:
  command('host-'+name,['python3',ROOT/'tools/componentizer'/folder/('test_'+name+'.py'),'--'+tool,PLUGIN if tool=='plugin' else B/'returning-tool','--out',B/(name+'-controls')])
def prepare():
 for index,name in [(20742,'memcmp'),(20767,'memchr'),(15155,'__bitmap_intersects'),(15268,'_find_first_and_bit')]:
  d=B/name;d.mkdir(exist_ok=True);current=B/'source'/f'{index}.bc'
  for stage,plugins,passes in identity['lowering_stages']:
   if stage=='types':break
   output=d/(stage+'.bc')
   # The frozen pre-callback recipe lets both candidates start at identical IR.
   _,diag=u.command(name+'-'+stage,['opt-18',*['-load-pass-plugin='+str(products/(p+'.so')) for p in plugins],'-passes='+passes,current,'-o',output],env);current=output
  for label,plugin in [('before',B/'before.so'),('after',B/'loop-counts.so')]:
   refined=d/(label+'.bc')
   _,diag=u.command(name+'-'+label,['opt-18','-load-pass-plugin='+str(plugin),'-passes=ebpfos-bounded-loop-callbacks,ebpfos-scalar-computations,verify',current,'-o',refined],env);print(name,label,diag,flush=True)
   for stage,plugins,passes in identity['lowering_stages']:
    if stage!='types':continue
    u.command(name+'-'+label+'-types',['opt-18',*['-load-pass-plugin='+str(products/(p+'.so')) for p in plugins],'-passes='+passes,refined,'-o',d/(label+'-types.bc')],env)
   driver=d/(label+'-driver.bc')
   u.command(name+'-'+label+'-driver',[products/'driver','--input',d/(label+'-types.bc'),'--entry',name,'--btf',u.KERNEL/'vmlinux','--out',driver],env)
   u.command(name+'-'+label+'-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',driver,'-o',d/(label+'.o')])
   u.command(name+'-'+label+'-fields',[products/'field-tool','--input',driver,'--btf',u.KERNEL/'vmlinux','--table',d/(label+'.scalar'),'--load-table',d/(label+'.fields'),'--report',d/(label+'.sites')],env)

def group_prepare():
 for name in SIX:
  d=B/name;d.mkdir(exist_ok=True)
  original=B/'selected'/(name+'.bc')
  _,diag=command(name+'-calls',['opt-18','-load-pass-plugin='+str(PLUGIN),'-passes=ebpfos-finite-loop-calls,ebpfos-finite-loop-call-bounds,ebpfos-bounded-loop-callbacks,ebpfos-scalar-computations,verify',original,'-o',d/'refine.bc']);print(name,diag,flush=True)
  identity=json.loads(gzip.decompress((B/'frozen-identity.json.gz').read_bytes()))
  for stage,plugins,passes in identity['lowering_stages']:
   if stage!='types':continue
   command(name+'-types',['opt-18',*['-load-pass-plugin='+str(PRODUCTS/(p+'.so')) for p in plugins],'-passes='+passes,d/'refine.bc','-o',d/'types.bc'])
  command(name+'-driver',[PRODUCTS/'driver','--input',d/'types.bc','--entry',name,'--btf',h.KERNEL/'vmlinux','--out',d/'driver.bc'])
  command(name+'-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',d/'driver.bc','-o',d/'program.o'])
  command(name+'-fields',[PRODUCTS/'field-tool','--input',d/'driver.bc','--btf',h.KERNEL/'vmlinux','--table',d/'scalar.table','--load-table',d/'fields.table','--report',d/'sites'])

def fixture():
 t=Path('tests/typed-kernel-memory').resolve()
 cmd('fixture-entry',['clang-18','-O2','-g','-fno-builtin','-fshort-wchar','-emit-llvm','-c',t/'multiple_loop_entry.c','-o',B/'entry.bc'])
 cmd('fixture-link',['llvm-link-18',B/'source/20742.bc',B/'entry.bc','-o',B/'fixture-source.bc'])
 cmd('fixture-native-object',['clang-18','-O2','-c',B/'fixture-source.bc','-o',B/'native.o'])
 cmd('fixture-native-rename',['llvm-objcopy-18','--redefine-sym','memcmp=linux_memcmp',B/'native.o'])
 cmd('fixture-native-executor',['clang++-18','-O2','-static','-DNATIVE',t/'multiple_loop_execute.cpp',B/'native.o','-o',B/'native'])
 includes=['-I'+str(Path('kernel').resolve()/p) for p in ['tools/lib','tools/include','tools/include/uapi']]
 cmd('fixture-bpf-executor',['clang++-18','-O2','-static',*includes,t/'multiple_loop_execute.cpp','/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a','-lelf','-lz','-lzstd','-o',B/'bpf'])
 # Preserve the original source contracts through the real type preparation.
 cmd('fixture-private',['opt-18','-passes=internalize,globaldce,verify','-internalize-public-api-list=multiple_loop_entry,multiple_loop_input,multiple_loop_license',B/'fixture-source.bc','-o',B/'fixture-private.bc'])
 identity=json.loads(gzip.decompress((B/'frozen-identity.json.gz').read_bytes()))
 current=B/'fixture-private.bc'
 for stage,plugins,passes in identity['lowering_stages']:
  if stage=='types':break
  output=B/('fixture-'+stage+'.bc')
  cmd('fixture-'+stage,['opt-18',*['-load-pass-plugin='+str(P/(p+'.so')) for p in plugins],'-passes='+passes,current,'-o',output]);current=output
 cmd('fixture-callbacks',['opt-18','-load-pass-plugin='+str(B/'loop-counts.so'),'-passes=ebpfos-bounded-loop-callbacks,ebpfos-scalar-computations,verify',current,'-o',B/'fixture-callbacks.bc'])
 for stage,plugins,passes in identity['lowering_stages']:
  if stage!='types':continue
  cmd('fixture-types',['opt-18',*['-load-pass-plugin='+str(P/(p+'.so')) for p in plugins],'-passes='+passes,B/'fixture-callbacks.bc','-o',B/'fixture-types.bc'])
 cmd('fixture-abi',['opt-18','-load-pass-plugin='+str(P/'abi.so'),'-passes=ebpfos-abi-debug,verify',B/'fixture-types.bc','-o',B/'fixture-abi.bc'])
 cmd('fixture-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',B/'fixture-abi.bc','-o',B/'fixture.o'])
def execution(mode):
 native=mode=='native';label='native-bounded-offset-loops' if native else 'bpf-bounded-offset-loops'
 files=[(B/('native' if native else 'bpf'),'execute')]
 if not native:files += [(B/'fixture.o','program.o')]
 image=Path('/workspaces/canonical/20261006-2d3e88d9f/image.bzImage') if native else h.KERNEL/'arch/x86/boot/bzImage'
 out=h.guest(label,image,files,['/bin/busybox mkdir -p /sys','/bin/busybox mount -t sysfs sysfs /sys','/execute '+('original' if native else '/program.o')+' > /output/records 2>&1','echo $? > /output/rc'])
 print(out['rc'].decode(),out['records'].decode()[-500:],flush=True)
 if out['rc'].strip()!=b'0':raise RuntimeError('guest execution failed')

def scope():
 guest_helper=load('u_multiple_guest',ROOT/'experiments/u-imports/atomic-retry-20261011.py');guest_helper.BUILD=B/'guests';guest_helper.BUILD.mkdir(exist_ok=True);guest_helper.RAW=R
 Original=guest_helper.GuestProcess
 class Larger(Original):
  def __init__(self,argv,**kw):
   argv=list(argv);argv[argv.index('-m')+1]='4096';super().__init__(argv,**kw)
 guest_helper.GuestProcess=Larger
 files=[(B/'loader','loader')];commands=['/bin/busybox mkdir -p /sys','/bin/busybox mount -t sysfs sysfs /sys']
 objects=[]
 for name in ['memcmp','__bitmap_intersects','_find_first_and_bit']:
  for mode in ['after']:
   p=B/name;objects.append((name+'-'+mode,p/(mode+'.o'),p/(mode+'.fields')))
 for name in ['ktime_get_coarse_real_ts64_mg','pcpu_chunk_refresh_hint','__lookup_mnt','_find_next_zero_bit','_find_last_bit','strcmp']:
  p=B/name;objects.append((name,p/'program.o',p/'fields.table'))
 for label,program,fields in objects:
  files += [(program,label+'.o'),(fields,label+'.fields')]
  commands += ['/loader /'+label+'.o /output/'+label+' /'+label+'.fields > /output/'+label+'.load.log 2>&1','echo $? > /output/'+label+'.rc']
 out=guest_helper.guest('final-source-loops',Path('/var/tmp/sc-global-scalar-20261013-final-image/arch/x86/boot/bzImage'),'\n'.join(commands),files)
 for name,data in out.items():
  (guest_helper.RAW/('final-source-loops-'+name+'.gz')).write_bytes(gzip.compress(data))
  if name.endswith('.json'):print(name,data.decode().strip(),flush=True)

def readback():
 rows=[]
 for prefix in ['multiple-source-loops','relative-source-loops','final-source-loops']:
  for p in sorted(R.glob(prefix+'-*.json.gz')):
   if '.log-' in p.name:continue
   m=json.loads(gzip.decompress(p.read_bytes()))
   if m.get('stage')!='load':continue
   name=p.name[len(prefix)+1:-8]
   v=gzip.decompress((R/(prefix+'-'+name+'.verifier.gz')).read_bytes()).decode()
   match=re.search(r'processed (\d+) insns .* total_states (\d+) peak_states (\d+)',v)
   failure='admit' if m['rc']==0 else 'jump limit' if 'sequence of 8193' in v else 'infinite loop' if 'infinite loop detected' in v else 'scalar access' if "invalid mem access 'scalar'" in v else 'other'
   row=dict(kind='load',run=prefix,function=name,load_rc=m['rc'],slots=m['load_instructions'],globals=m['global_functions'],log_full=m['verifier_log_full'],verdict=failure,raw=str(p.relative_to(ROOT)))
   if match:row.update(zip(['processed','total_states','peak_states'],match.groups()))
   rows.append(row)
 def records(mode):
  return [x for x in gzip.decompress((R/(mode+'-bounded-offset-loops-records.gz')).read_bytes()).splitlines() if x.startswith((b'RESULT,',b'COMPLETED,'))]
 native,bpf=records('native'),records('bpf')
 if len(native)!=2049 or native!=bpf:raise RuntimeError('separate-native mismatch')
 for line in bpf[:-1]:
  values=line.decode().split(',')[1:]
  rows.append(dict(kind='execution',run='separate native / BPF',function='memcmp',**dict(zip(['case','length','a_offset','b_offset','nulls','result','prefix','left','right'],values)),raw='results/u-multiple-bounded-loops-20261013/{native,bpf}-bounded-offset-loops-records.gz'))
 columns=['kind','run','function','load_rc','slots','processed','total_states','peak_states','globals','log_full','verdict','case','length','a_offset','b_offset','nulls','result','prefix','left','right','raw']
 output=ROOT/'experiments/u-imports/multiple-loop-callbacks-20261013.csv'
 with output.open('w',newline='') as file:
  writer=csv.DictWriter(file,fieldnames=columns,lineterminator='\n');writer.writeheader();writer.writerows(rows)
 if output.stat().st_size>1000000:raise RuntimeError('extract exceeds 1 MB')
 print('extracted',len(rows),'rows;',len(bpf)-1,'separate-native matches')

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('action',choices=['build','controls','prepare','group_prepare','fixture','native','bpf','scope','readback']);p.add_argument('--frozen',action='store_true');a=p.parse_args();B.mkdir(exist_ok=True);R.mkdir(exist_ok=True)
 if a.action=='build':build(a.frozen)
 elif a.action in ('native','bpf'):execution(a.action)
 else:globals()[a.action]()
