#!/usr/bin/env python3
"""Selected constructor effects, allocator scope and separate native Linux."""
import argparse,csv,gzip,hashlib,importlib.util,json,os,re,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
B=ROOT/'.build/u-mapped-construction'
R=ROOT/'results/u-mapped-construction-20261013'
IMAGE=ROOT/'.build/p-native-source-prototypes-20261013/image'
CORE=ROOT/'.build/u-callback-regression-kvm'
CORES=['pcpu_next_md_free_region','pcpu_chunk_refresh_hint']

def run(label,argv,env=None):
 p=subprocess.run(list(map(str,argv)),capture_output=True,env=env)
 path=R/(label+'.log.gz');assert not path.exists(),path
 path.write_bytes(gzip.compress((json.dumps(dict(argv=list(map(str,argv)),rc=p.returncode))+'\n').encode()+p.stdout+p.stderr))
 p.check_returncode();return p.stdout.decode()

def controls():
 import shlex
 flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','all'],text=True))
 for name,source in [('construction-controls','test_image_field_construction.cpp'),
   ('effect-controls','test_source_call_field_writes.cpp'),
   ('returned-controls','test_returned_field_postconditions.cpp')]:
  run(name+'-build',['clang++-18',B/'tools/componentizer/idioms'/source,'-o',B/name,*flags,'-std=c++17','-O2'])
  output=run(name,[B/name]);(B/(name+'.csv')).write_text(output)

def prepare():
 source=ROOT/'tests/typed-kernel-memory/constructed_field_calls_entry.c'
 run('fixture-source',['clang-18','-O1','-g','-fno-builtin','-fshort-wchar','-emit-llvm','-c',source,'-o',B/'fixture-source.bc'])
 run('fixture-btf',['clang-18','-target','bpf','-O1','-g','-fno-builtin','-c',source,'-o',B/'fixture-source.o'])
 run('fixture-native-object',['clang-18','-O2','-c',B/'fixture-source.bc','-o',B/'native.o'])
 executor=ROOT/'tests/typed-kernel-memory/returned_object_execute.cpp'
 run('fixture-native',['clang++-18','-O2','-static','-DNATIVE',executor,B/'native.o','-o',B/'native'])
 run('fixture-executor',['clang++-18','-O2','-static',*['-I'+str(ROOT/'kernel'/n) for n in ['tools/lib','tools/include','tools/include/uapi']],executor,'/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a','-lelf','-lz','-lzstd','-o',B/'bpf'])
 base=ROOT/'.build/u-core-loop-progress';identity=json.load(gzip.open(base/'identity.json.gz','rt'))
 env={k:v for k,v in os.environ.items() if k not in ['EBPFOS_NATIVE_SET','EBPFOS_NATIVE_INLINE_IR']}
 env.update(EBPFOS_TYPE_BTF=str(IMAGE/'vmlinux'),EBPFOS_STATIC_CALL_BTF='/workspaces/canonical/20261006-2d3e88d9f/vmlinux.btf',EBPFOS_ASM_FILES_FEATURES='/workspaces/canonical/20261006-2d3e88d9f/feature-bits.tsv',P_X86_TABLE='/workspaces/canonical/20261006-2d3e88d9f/p-source-table.tsv')
 current=B/'fixture-source.bc'
 for stage,names,passes in identity['lowering_stages']:
  after=B/('fixture-'+stage+'.bc')
  run('fixture-'+stage,['opt-18',*['-load-pass-plugin='+str(base/'loop-counts.so' if n=='loop-counts' else base/'frozen-products'/(n+'.so')) for n in names],'-passes='+passes,current,'-o',after],env)
  current=after
 run('fixture-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',current,'-o',B/'fixture.o'])

def tables():
 old=ROOT/'.build/u-allocator-publication'
 sources={'pcpu_create_chunk':old/'selected/11690.bc','pcpu_alloc_first_chunk':old/'selected/11723.bc',
  'constructor-with-init':ROOT/'.build/u-source-field-effects/constructor-with-init.bc','fixture':B/'fixture-source.bc'}
 sources.update({n:CORE/(n+'-final-driver.bc') for n in CORES})
 receipts=[]
 for name,source in sources.items():
  digest=hashlib.sha256(source.read_bytes()).hexdigest()
  btf=B/'fixture-source.o' if name=='fixture' else IMAGE/'vmlinux'
  for arm,tool in [('before',B/'before-field-tool'),('after',B/'field-tool')]:
   run(name+'-'+arm,[tool,'--input',source,'--btf',btf,'--table',B/(name+'-'+arm+'.scalar'),
    '--load-table',B/(name+'-'+arm+'.fields'),'--report',B/(name+'-'+arm+'.sites'),
    '--pointer-table',B/(name+'-'+arm+'.writers'),'--nullability',B/(name+'-'+arm+'.facts'),
    '--postconditions',B/(name+'-'+arm+'.postconditions'),'--construction-calls',B/(name+'-'+arm+'.calls')])
  assert hashlib.sha256(source.read_bytes()).hexdigest()==digest
  for kind in ['scalar','fields','sites','writers','facts']:
   assert (B/(name+'-before.'+kind)).read_bytes()==(B/(name+'-after.'+kind)).read_bytes(),(name,kind)
  if name!='fixture':
   for kind in ['postconditions','calls']:
    assert (B/(name+'-before.'+kind)).read_bytes()==(B/(name+'-after.'+kind)).read_bytes(),(name,kind)
  receipts.append(dict(name=name,path=str(source),sha256=digest))
 (R/'inputs.json.gz').write_bytes(gzip.compress(json.dumps(receipts).encode()))

def module(path,name):
 spec=importlib.util.spec_from_file_location(name,path);obj=importlib.util.module_from_spec(spec)
 sys.modules[name]=obj;spec.loader.exec_module(obj);return obj

def guest(label,image,files,commands):
 helper=module(ROOT/'experiments/u-imports/atomic-retry-20261011.py','mapped_guest')
 helper.BUILD=B/'guests';helper.BUILD.mkdir(exist_ok=True);helper.RAW=R
 outputs=helper.guest(label,image,commands,files)
 for name,data in outputs.items():(R/(label+'-'+name+'.gz')).write_bytes(gzip.compress(data))
 return outputs

def scope():
 files=[(ROOT/'.build/u-core-loop-progress/loader','loader')]
 commands=['/bin/busybox mkdir -p /sys','/bin/busybox mount -t sysfs sysfs /sys']
 for name in CORES:
  files.extend([(CORE/(name+'-final.o'),name+'.o'),(B/(name+'-after.fields'),name+'.fields')])
  commands.append('/loader /'+name+'.o /output/'+name+' /'+name+'.fields > /output/'+name+'.load.log 2>&1')
 guest('allocator-scope',IMAGE/'arch/x86/boot/bzImage',files,'\n'.join(commands))

def execute(native):
 mode='native' if native else 'bpf';files=[(B/mode,'execute')]
 if not native:files.append((B/'fixture.o','fixture.o'))
 image=Path('/workspaces/canonical/20261006-2d3e88d9f/image.bzImage') if native else IMAGE/'arch/x86/boot/bzImage'
 outputs=guest(mode,image,files,'/bin/busybox mkdir -p /sys\n/bin/busybox mount -t sysfs sysfs /sys\n/execute '+('original' if native else '/fixture.o')+' > /output/records 2>&1\necho $? > /output/rc')
 assert outputs['rc'].strip()==b'0',outputs

def analyze():
 rows=[]
 for line in (B/'construction-controls.csv').read_text().splitlines():
  if line.startswith('cases='):continue
  name,value,returns,storage,passed=line.split(',')
  assert passed=='1'
  rows.append(dict(kind='control',case=name,value=value,returns=returns,actual_storage=storage,passed=passed))
 for arm in ['before','after']:
  for row in csv.DictReader((B/('fixture-'+arm+'.calls')).open(),delimiter='\t'):
   rows.append(dict(kind='call_summary',case=row['callee']+'->'+row['caller'],arm=arm,
    value=row['return_value'],returns=row['normal_returns'],actual_storage=row['actual_storage'],read_promotion=row['read_promotion']))
 for name,count in [('effect-controls',36),('returned-controls',26)]:
  assert (B/(name+'.csv')).read_text().splitlines()[-1]==f'COMPLETED,{count},errors,0'
  rows.append(dict(kind='control_suite',case=name,passed=1,count=count))
 old=json.loads((B/'existing-postconditions/summary.json').read_text())
 assert old['cases']==25 and old['read_promotions']==0 and old['input_unchanged']
 rows.append(dict(kind='control_suite',case='existing-postconditions',passed=1,count=25))
 for name in CORES:
  result=json.load(gzip.open(R/('allocator-scope-'+name+'.json.gz'),'rt'))
  log=gzip.open(R/('allocator-scope-'+name+'.verifier.gz'),'rt').read()
  counts=re.findall(r'processed (\d+) insns',log);assert counts
  expected={'pcpu_next_md_free_region':(-13,'pointer arithmetic on untrusted_ptr_or_null_'),
   'pcpu_chunk_refresh_hint':(-22,'infinite loop detected at insn 40')}
  rc,stop=expected[name];assert result['rc']==rc and stop in log
  rows.append(dict(kind='scope',case=name,rc=result['rc'],processed=counts[-1]))
 def records(arm):
  lines=gzip.open(R/(arm+'-records.gz'),'rt').read().splitlines()
  assert gzip.open(R/(arm+'-rc.gz'),'rt').read().strip()=='0'
  assert all(s.startswith(('RESULT,','COMPLETED,','libbpf: ')) for s in lines)
  return [s for s in lines if s.startswith(('RESULT,','COMPLETED,'))]
 native=records('native');bpf=records('bpf')
 assert native==bpf,(len(native),len(bpf))
 assert native[-1]=='COMPLETED,2048,errors,0'
 records=[s for s in native if s.startswith('RESULT,')];assert len(records)==2048
 for s in records:rows.append(dict(kind='differential',case=s.split(',')[1],record=s,passed=1))
 fields=list(dict.fromkeys(key for row in rows for key in row))
 out=ROOT/'experiments/u-imports/mapped-construction-20261013.csv'
 with out.open('w') as f:
  writer=csv.DictWriter(f,fieldnames=fields,lineterminator='\n');writer.writeheader();writer.writerows(rows)
 assert out.stat().st_size<1000000
 print('rows',len(rows),'bytes',out.stat().st_size)

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('phase',choices=['controls','prepare','tables','scope','native','bpf','analyze']);a=p.parse_args()
 B.mkdir(exist_ok=True);R.mkdir(exist_ok=True)
 if a.phase=='native':execute(True)
 elif a.phase=='bpf':execute(False)
 else:globals()[a.phase]()
