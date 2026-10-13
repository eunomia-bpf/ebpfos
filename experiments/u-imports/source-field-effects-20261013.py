#!/usr/bin/env python3
"""Selected source-call effects, real allocator callers and separate Linux."""
import argparse,csv,gzip,hashlib,importlib.util,json,subprocess,sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
B=ROOT/'.build/u-source-field-effects'
R=ROOT/'results/u-source-field-effects-20261013'
OLD=ROOT/'.build/u-allocator-publication'
BEFORE=ROOT/'.build/u-returned-field-progress/field-tool'
CORE=ROOT/'.build/u-callback-regression-kvm'
IMAGE=ROOT/'.build/p-native-source-prototypes-20261013/image'
CORES=['_find_next_bit','find_next_clump8','pcpu_next_md_free_region','pcpu_chunk_refresh_hint']

def run(label,argv):
 argv=list(map(str,argv));p=subprocess.run(argv,capture_output=True)
 path=R/(label+'.log.gz')
 assert not path.exists(),path
 path.write_bytes(gzip.compress((json.dumps(dict(argv=argv,rc=p.returncode))+'\n').encode()+p.stdout+p.stderr))
 p.check_returncode();return p.stdout.decode()

def read(path):return list(csv.DictReader(path.open(),delimiter='\t'))

def fixture():
 import os
 base=ROOT/'.build/u-core-loop-progress';plugins=base/'frozen-products'
 identity=json.load(gzip.open(base/'identity.json.gz','rt'))
 source=ROOT/'tests/typed-kernel-memory/returned_field_calls_entry.c'
 run('fixture-source',['clang-18','-O1','-g','-fno-builtin','-fshort-wchar','-emit-llvm','-c',source,'-o',B/'fixture-source.bc'])
 run('fixture-btf',['clang-18','-target','bpf','-O1','-g','-fno-builtin','-c',source,'-o',B/'fixture-source.o'])
 run('fixture-native-object',['clang-18','-O2','-c',B/'fixture-source.bc','-o',B/'native.o'])
 run('fixture-native',['clang++-18','-O2','-static','-DNATIVE',ROOT/'tests/typed-kernel-memory/returned_object_execute.cpp',B/'native.o','-o',B/'native'])
 includes=['-I'+str(ROOT/'kernel'/n) for n in ['tools/lib','tools/include','tools/include/uapi']]
 run('fixture-executor',['clang++-18','-O2','-static',*includes,ROOT/'tests/typed-kernel-memory/returned_object_execute.cpp','/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a','-lelf','-lz','-lzstd','-o',B/'bpf'])
 env={k:v for k,v in os.environ.items() if k not in ['EBPFOS_NATIVE_SET','EBPFOS_NATIVE_INLINE_IR']}
 env.update(EBPFOS_TYPE_BTF=str(IMAGE/'vmlinux'),EBPFOS_STATIC_CALL_BTF='/workspaces/canonical/20261006-2d3e88d9f/vmlinux.btf',EBPFOS_ASM_FILES_FEATURES='/workspaces/canonical/20261006-2d3e88d9f/feature-bits.tsv',P_X86_TABLE='/workspaces/canonical/20261006-2d3e88d9f/p-source-table.tsv')
 current=B/'fixture-source.bc'
 for stage,names,passes in identity['lowering_stages']:
  result=B/('fixture-'+stage+'.bc')
  completed=subprocess.run(['opt-18',*['-load-pass-plugin='+str(base/'loop-counts.so' if n=='loop-counts' else plugins/(n+'.so')) for n in names],'-passes='+passes,str(current),'-o',str(result)],capture_output=True,env=env)
  (R/('fixture-'+stage+'.log.gz')).write_bytes(gzip.compress(completed.stdout+completed.stderr));completed.check_returncode();current=result
 run('fixture-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',current,'-o',B/'fixture.o'])

def prepare():
 fixture()

 sources={'pcpu_create_chunk':(OLD/'selected/11690.bc',IMAGE/'vmlinux'),
  'pcpu_alloc_first_chunk':(OLD/'selected/11723.bc',IMAGE/'vmlinux'),
  'fixture':(B/'fixture-source.bc',B/'fixture-source.o')}
 sources['constructor-with-init']=(B/'constructor-with-init.bc',IMAGE/'vmlinux')
 sources.update({name:(CORE/(name+'-final-driver.bc'),IMAGE/'vmlinux') for name in CORES})
 receipts=[]
 for name,(source,btf) in sources.items():
  digest=hashlib.sha256(source.read_bytes()).hexdigest()
  for arm,tool in [('before',BEFORE),('after',B/'field-tool')]:
   args=[tool,'--input',source,'--btf',btf,'--table',B/(name+'-'+arm+'.scalar'),
    '--load-table',B/(name+'-'+arm+'.fields'),'--report',B/(name+'-'+arm+'.sites'),
    '--pointer-table',B/(name+'-'+arm+'.writers'),'--nullability',B/(name+'-'+arm+'.facts'),
    '--postconditions',B/(name+'-'+arm+'.postconditions')]
   run(name+'-'+arm,args)
  assert hashlib.sha256(source.read_bytes()).hexdigest()==digest
  for kind in ['scalar','fields','sites','writers','facts']:
   assert (B/(name+'-before.'+kind)).read_bytes()==(B/(name+'-after.'+kind)).read_bytes(),(name,kind)
  if name in CORES:
   assert (B/(name+'-after.fields')).read_bytes()==(CORE/(name+'-final.fields')).read_bytes(),name
  receipts.append(dict(name=name,source=str(source),sha256=digest,
   before=read(B/(name+'-before.postconditions')),after=read(B/(name+'-after.postconditions'))))
 (R/'selected-summaries.json.gz').write_bytes(gzip.compress(json.dumps(receipts).encode()))
 print(json.dumps({r['name']:{'before':len(r['before']),'after':len(r['after'])} for r in receipts}))

def module(path,name):
 spec=importlib.util.spec_from_file_location(name,path);obj=importlib.util.module_from_spec(spec)
 sys.modules[name]=obj;spec.loader.exec_module(obj);return obj

def final_summaries():
 summaries=json.load(gzip.open(R/'selected-summaries.json.gz','rt'))
 for summary in summaries:
  name=summary['name'];btf=B/'fixture-source.o' if name=='fixture' else IMAGE/'vmlinux'
  args=[B/'field-tool-final','--input',summary['source'],'--btf',btf,
   '--table',B/(name+'-final.scalar'),'--load-table',B/(name+'-final.fields'),
   '--report',B/(name+'-final.sites'),'--pointer-table',B/(name+'-final.writers'),
   '--nullability',B/(name+'-final.facts'),'--postconditions',B/(name+'-final.postconditions')]
  run(name+'-final',args)
  for kind in ['scalar','fields','sites','writers','facts','postconditions']:
   assert (B/(name+'-final.'+kind)).read_bytes()==(B/(name+'-after.'+kind)).read_bytes(),(name,kind)
 queries=[('allocator-caller',ROOT/'.build/u-core-loop-progress/pcpu_chunk_refresh_hint/memory-lowering.bc','pcpu_chunk_refresh_hint'),
  ('constructor-with-init',B/'constructor-with-init.bc','pcpu_create_chunk')]
 for name,source,function in queries:
  output=run(name+'-effects',[B/'controls-final',source,function])
  (B/(name+'-effects.csv')).write_text(output)

def scope():
 g=module(ROOT/'experiments/u-imports/atomic-retry-20261011.py','source_field_scope')
 g.BUILD=B/'scope-guest';g.BUILD.mkdir(exist_ok=True);g.RAW=R
 files=[(ROOT/'.build/u-core-loop-progress/loader','loader')]
 commands=['/bin/busybox mkdir -p /sys','/bin/busybox mount -t sysfs sysfs /sys']
 for name in CORES:
  files.extend([(CORE/(name+'-final.o'),name+'.o'),(B/(name+'-after.fields'),name+'.fields')])
  commands.append('/loader /'+name+'.o /output/'+name+' /'+name+'.fields > /output/'+name+'.load.log 2>&1')
 commands.append('for file in /output/*; do /bin/busybox gzip "$file"; done')
 output=g.guest('core-and-real-callers',IMAGE/'arch/x86/boot/bzImage','\n'.join(commands),files)
 for name,data in output.items():(R/('core-and-real-callers-'+name)).write_bytes(data)

def execute(native):
 g=module(ROOT/'experiments/u-imports/bounded-loop-callbacks-20261013.py','source_field_execute')
 g.BUILD=B;g.RAW=R;mode='native' if native else 'bpf'
 files=[(B/mode,'execute')]
 if not native:files.append((B/'fixture.o','fixture.o'))
 image=Path('/workspaces/canonical/20261006-2d3e88d9f/image.bzImage') if native else IMAGE/'arch/x86/boot/bzImage'
 output=g.guest(mode+'-source-field-effects',image,files,
  ['/bin/busybox mkdir -p /sys','/bin/busybox mount -t sysfs sysfs /sys',
   '/execute '+('original' if native else '/fixture.o')+' > /output/records 2>&1','echo $? > /output/rc'])
 assert output['rc'].strip()==b'0',output

def analyze():
 import re
 rows=[]
 summaries=json.load(gzip.open(R/'selected-summaries.json.gz','rt'))
 for summary in summaries:
  for arm in ['before','after']:
   for row in summary[arm]:
    rows.append(dict(kind='postcondition',case=summary['name'],arm=arm,
     field=row['field'],object=row['object'],normal_returns=row['normal_returns'],
     return_value=row['return_value'],nonzero=row['nonzero_address'],read_promotion=row['read_promotion']))
 for line in (B/'controls.csv').read_text().splitlines():
  if line.startswith('COMPLETED'):continue
  name,modifies,passed=line.split(',');assert passed=='1',line
  rows.append(dict(kind='host_control',case=name,verdict='pass',count=modifies))
 legacy=json.loads((B/'existing-postconditions-final/summary.json').read_text())
 writers=json.loads((B/'writer-controls-final/summary.json').read_text())
 calls=(B/'existing-call-controls.csv').read_text().splitlines()
 assert calls[-1]=='cases=55 failures=0 read_promotions=0'
 assert all(s.endswith(',1') for s in calls[:-1])
 for name,count in [('existing-postconditions',legacy['cases']),('existing-writer-controls',len(writers)),('existing-call-controls',len(calls)-1)]:
  rows.append(dict(kind='host_suite',case=name,verdict='pass',count=count))
 returned=(B/'returned-controls.csv').read_text().splitlines()
 assert returned[-1]=='COMPLETED,26,errors,0'
 rows.append(dict(kind='host_suite',case='returned-controls',verdict='pass',count=26))
 for case in ['allocator-caller','constructor-with-init']:
  for line in (B/(case+'-effects.csv')).read_text().splitlines():
   function,ordinal,callee,modifies=line.split(',')
   rows.append(dict(kind='source_call_effect',case=case,field='md_blocks',function=function,
    source_ordinal=ordinal,callee=callee,may_write_field=modifies))
 for name in CORES:
  receipt=json.load(gzip.open(R/('core-and-real-callers-'+name+'.json.gz'),'rt'))
  log=gzip.open(R/('core-and-real-callers-'+name+'.verifier.gz'),'rt').read()
  assert not receipt['verifier_log_full']
  reason=next((s for s in log.splitlines() if 'pointer arithmetic on' in s or 'infinite loop detected' in s),'')
  rows.append(dict(kind='scope',case=name,verdict='admit' if receipt['rc']==0 else 'reject',
   processed=re.findall(r'processed (\d+) insns',log)[-1],reason=reason))
 native=[s for s in gzip.open(R/'native-source-field-effects-records.gz','rt').read().splitlines() if s.startswith('RESULT,')]
 bpf=[s for s in gzip.open(R/'bpf-source-field-effects-records.gz','rt').read().splitlines() if s.startswith('RESULT,')]
 assert len(native)==len(bpf)==2048 and native==bpf
 for line in bpf:
  _,index,choose,value,result,prefix,left,pointer,marker,right=line.split(',')
  rows.append(dict(kind='execution_pair',case=index,verdict='match',choose=choose,value=value,result=result,
   prefix=prefix,left=left,pointer=pointer,marker=marker,right=right))
 columns=['kind','case','arm','field','object','function','source_ordinal','callee','may_write_field','normal_returns','return_value','nonzero','read_promotion',
  'verdict','count','processed','reason','choose','value','result','prefix','left','pointer','marker','right']
 target=ROOT/'experiments/u-imports/source-field-effects-20261013.csv'
 with target.open('w',newline='') as stream:
  writer=csv.DictWriter(stream,fieldnames=columns,lineterminator='\n');writer.writeheader();writer.writerows(rows)
 assert target.stat().st_size<1_000_000
 print('EXTRACT',len(rows),target.stat().st_size)

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('action',choices=['prepare','final_summaries','scope','native','bpf','analyze']);a=p.parse_args()
 B.mkdir(exist_ok=True);R.mkdir(exist_ok=True)
 if a.action in ['native','bpf']:execute(a.action=='native')
 else:globals()[a.action]()
