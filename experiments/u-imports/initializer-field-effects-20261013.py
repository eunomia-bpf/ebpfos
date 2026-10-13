#!/usr/bin/env python3
"""Source slot forwarding, original allocator scope and separate Linux."""
import argparse,csv,gzip,hashlib,importlib.util,json,os,re,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
B=ROOT/'.build/u-initializer-field-effects'
R=ROOT/'results/u-initializer-field-effects-20261013'
IMAGE=ROOT/'.build/p-native-source-prototypes-20261013/image'
CORE=ROOT/'.build/u-callback-regression-kvm'
CORES=['pcpu_next_md_free_region','pcpu_chunk_refresh_hint']
def run(label,argv):
 argv=list(map(str,argv));p=subprocess.run(argv,capture_output=True)
 path=R/(label+'.log.gz');assert not path.exists(),path
 path.write_bytes(gzip.compress((json.dumps(dict(argv=argv,rc=p.returncode))+'\n').encode()+p.stdout+p.stderr))
 p.check_returncode();return p.stdout.decode()
def module(path,name):
 spec=importlib.util.spec_from_file_location(name,path);value=importlib.util.module_from_spec(spec)
 sys.modules[name]=value;spec.loader.exec_module(value);return value
def guest(label,image,files,commands,raw=None):
 raw=raw or R;raw.mkdir(exist_ok=True)
 helper=module(ROOT/'experiments/u-imports/atomic-retry-20261011.py','initializer_guest')
 helper.BUILD=B/'guests';helper.BUILD.mkdir(exist_ok=True);helper.RAW=raw
 outputs=helper.guest(label,image,commands,files)
 for name,data in outputs.items():(raw/(label+'-'+name+'.gz')).write_bytes(gzip.compress(data))
 return outputs
def execute(native):
 arm='native' if native else 'bpf';files=[(B/arm,'execute')]
 if not native:files.append((B/'fixture.o','fixture.o'))
 image=Path('/workspaces/canonical/20261006-2d3e88d9f/image.bzImage') if native else IMAGE/'arch/x86/boot/bzImage'
 result=guest(arm,image,files,'/bin/busybox mkdir -p /sys\n/bin/busybox mount -t sysfs sysfs /sys\n/execute '+('original' if native else '/fixture.o')+' > /output/records 2>&1\necho $? > /output/rc',None if native else R/'repaired-fixture')
 assert result['rc'].strip()==b'0',result['records'][-500:]
def scope():
 files=[(ROOT/'.build/u-core-loop-progress/loader','loader')]
 commands=['/bin/busybox mkdir -p /sys','/bin/busybox mount -t sysfs sysfs /sys']
 for name in CORES:
  files.extend([(CORE/(name+'-final.o'),name+'.o'),(B/(name+'-after.fields'),name+'.fields')])
  commands.append('/loader /'+name+'.o /output/'+name+' /'+name+'.fields > /output/'+name+'.load.log 2>&1')
 guest('allocator-scope',IMAGE/'arch/x86/boot/bzImage',files,'\n'.join(commands))
def tables():
 sources={'pcpu_create_chunk':ROOT/'.build/u-allocator-publication/selected/11690.bc',
  'pcpu_alloc_first_chunk':ROOT/'.build/u-allocator-publication/selected/11723.bc',
  'constructor-with-init':ROOT/'.build/u-source-field-effects/constructor-with-init.bc',
  'fixture':B/'fixture.bc'}
 sources.update({n:CORE/(n+'-final-driver.bc') for n in CORES})
 receipts=[]
 for name,source in sources.items():
  digest=hashlib.sha256(source.read_bytes()).hexdigest();btf=B/'fixture.o' if name=='fixture' else IMAGE/'vmlinux'
  for arm,tool in [('before',B/'before-field-tool'),('after',B/'field-tool')]:
   run(name+'-'+arm,[tool,'--input',source,'--btf',btf,'--table',B/(name+'-'+arm+'.scalar'),
    '--load-table',B/(name+'-'+arm+'.fields'),'--report',B/(name+'-'+arm+'.sites'),
    '--pointer-table',B/(name+'-'+arm+'.writers'),'--nullability',B/(name+'-'+arm+'.facts'),
    '--postconditions',B/(name+'-'+arm+'.postconditions'),'--construction-calls',B/(name+'-'+arm+'.calls')])
  assert hashlib.sha256(source.read_bytes()).hexdigest()==digest
  for kind in ['scalar','fields','sites','writers','facts','postconditions','calls']:
   assert (B/(name+'-before.'+kind)).read_bytes()==(B/(name+'-after.'+kind)).read_bytes(),(name,kind)
  receipts.append(dict(name=name,path=str(source),sha256=digest))
 (R/'inputs.json.gz').write_bytes(gzip.compress(json.dumps(receipts).encode()))
def controls():
 import shlex
 flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','all'],text=True))
 for name,source in [('cell-controls','test_source_field_cell_forwarding.cpp'),
   ('effect-controls','test_source_call_field_writes.cpp'),
   ('construction-controls','test_image_field_construction.cpp'),
   ('returned-controls','test_returned_field_postconditions.cpp')]:
  run(name+'-build',['clang++-18',B/'tools/componentizer/idioms'/source,'-o',B/name,*flags,'-std=c++17','-O2'])
  (B/(name+'.csv')).write_text(run(name,[B/name]))
 run('postconditions',['python3','-I',B/'tools/componentizer/idioms/test_pointer_field_postconditions.py','--tool',B/'field-tool','--out',B/'postconditions'])
 queries=[('initializer',ROOT/'.build/u-source-field-effects/constructor-with-init.bc','pcpu_create_chunk',80),
  ('fixture',B/'fixture.bc','construct',8)]
 for label,source,function,offset in queries:
  for arm,tool in [('before',B/'before-query'),('after',B/'cell-controls')]:
   (B/(label+'-'+arm+'-effects.csv')).write_text(run(label+'-'+arm+'-effects',[tool,source,function,str(offset)]))
def analyze():
 rows=[]
 for label in ['initializer','fixture']:
  for arm in ['before','after']:
   for line in (B/(label+'-'+arm+'-effects.csv')).read_text().splitlines():
    function,ordinal,callee,modifies=line.split(',')
    rows.append(dict(kind='effect',case=label,arm=arm,function=function,ordinal=ordinal,callee=callee,may_write_field=modifies))
 for name in ['cell-controls','effect-controls']:
  for line in (B/(name+'.csv')).read_text().splitlines():
   if line.startswith('COMPLETED,'):assert line.endswith(',errors,0');continue
   case,modifies,passed=line.split(',');assert passed=='1'
   rows.append(dict(kind='control',case=name+'/'+case,may_write_field=modifies,passed=1))
 for name,count in [('construction-controls',67),('returned-controls',26)]:
  text=(B/(name+'.csv')).read_text().splitlines()[-1]
  assert text==f'cases={count} failures=0 read_promotions=0' or text==f'COMPLETED,{count},errors,0'
  rows.append(dict(kind='control_suite',case=name,count=count,passed=1))
 data=json.loads((B/'postconditions/summary.json').read_text());assert data['cases']==25 and data['read_promotions']==0
 rows.append(dict(kind='control_suite',case='postconditions',count=25,passed=1))
 for name,rc,stop in [('pcpu_next_md_free_region',-13,'pointer arithmetic on untrusted_ptr_or_null_'),
    ('pcpu_chunk_refresh_hint',-22,'infinite loop detected at insn 40')]:
  verdict=json.load(gzip.open(R/('allocator-scope-'+name+'.json.gz'),'rt'))
  log=gzip.open(R/('allocator-scope-'+name+'.verifier.gz'),'rt').read()
  assert verdict['rc']==rc and stop in log
  rows.append(dict(kind='scope',case=name,rc=rc,processed=re.findall(r'processed (\d+) insns',log)[-1]))
 def records(arm):
  root=R if arm=='native' else R/'repaired-fixture'
  assert gzip.open(root/(arm+'-rc.gz'),'rt').read().strip()=='0'
  lines=gzip.open(root/(arm+'-records.gz'),'rt').read().splitlines()
  assert all(s.startswith(('RESULT,','COMPLETED,','libbpf: ')) for s in lines)
  return [s for s in lines if s.startswith(('RESULT,','COMPLETED,'))]
 native,bpf=records('native'),records('bpf');assert native==bpf and native[-1]=='COMPLETED,2048,errors,0'
 matches=[s for s in native if s.startswith('RESULT,')];assert len(matches)==2048
 for line in matches:rows.append(dict(kind='differential',case=line.split(',')[1],record=line,passed=1))
 rows.append(dict(kind='annotation',case='production_type_field',count=0))
 rows.append(dict(kind='annotation',case='test_allocator_malloc_attribute',count=1))
 out=ROOT/'experiments/u-imports/initializer-field-effects-20261013.csv'
 with out.open('w') as f:
  writer=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for row in rows for k in row)),lineterminator='\n')
  writer.writeheader();writer.writerows(rows)
 assert out.stat().st_size<1000000
 print('rows',len(rows),'bytes',out.stat().st_size)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('phase',choices=['controls','tables','scope','native','bpf','analyze']);a=p.parse_args()
 B.mkdir(exist_ok=True);R.mkdir(exist_ok=True)
 if a.phase=='native':execute(True)
 elif a.phase=='bpf':execute(False)
 else:globals()[a.phase]()
