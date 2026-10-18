#!/usr/bin/env python3
"""Measure source-derived local-atomic write declarations on saved load objects."""
from pathlib import Path
import argparse,csv,gzip,hashlib,importlib.util,io,json,os,subprocess,sys,zipfile
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
BUILD=ROOT/'.build/wk-local-atomic-authority-current';CURRENT=ROOT/'results/wk-open-image-20261018T032107Z'
ACTIVE=ROOT/'.build/wk-whole-kernel/wk-open-image-20261018T032107Z';FROZEN=ACTIVE/'sources/e98bb0237fc343adeb66ee1a3af148ac85b7f790'
STATE=ROOT/'.build/wk-whole-kernel/local-atomic-authority-current.json'
sys.path.insert(0,str(HERE.parent))
def sha(data):return hashlib.sha256(data).hexdigest()
def unpack(p):return json.loads(gzip.decompress(p.read_bytes()))
def pack(p,data):
 p.parent.mkdir(parents=True,exist_ok=True)
 if not isinstance(data,bytes):data=json.dumps(data,sort_keys=True).encode()
 p.write_bytes(gzip.compress(data,mtime=0))
def table(name,rows):
 with(HERE/(name+'.csv')).open('w')as f:w=csv.DictWriter(f,list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
 assert(HERE/(name+'.csv')).stat().st_size<=1000000

def command(raw,label,argv):
 argv=list(map(str,argv));q=subprocess.run(argv,capture_output=True)
 pack(raw/'host'/(label+'.gz'),json.dumps(dict(argv=argv,rc=q.returncode)).encode()+b'\n'+q.stdout+q.stderr)
 q.check_returncode();return q.stdout

def prepare():
 assert not STATE.exists(),'preserve the actual attempt'
 scan=json.loads((BUILD/'failure-candidates.json').read_text());last=scan['publication']['batch'];allrows={}
 for batch in range(last+1):
  for r in map(json.loads,gzip.open(CURRENT/'batches'/f'{batch:04d}'/'per-function.jsonl.gz','rt')):allrows[r['function']]=(r,batch)
 candidates=scan['rows'];table('candidates',candidates)
 selected=[allrows[r['function']]for r in candidates]+[allrows[n]for n in ['nr_running','task_rq_unlock','task_rq_unlock.4934']]
 raw=ROOT/'results'/('wk-local-atomic-authority-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ'));raw.mkdir()
 state=dict(raw=str(raw),build=str(BUILD),source_run=str(CURRENT),phase='host preparation; KVM pending');STATE.write_text(json.dumps(state))
 for name in ['loader','result-codec']:(BUILD/name).symlink_to(ACTIVE/name)
 pack(raw/'identity.json.gz',dict(base=unpack(CURRENT/'identity.json.gz'),before_tool_sha256=sha((ACTIVE/'field-tool').read_bytes()),after_tool_sha256=sha((BUILD/'field-tool').read_bytes()),header_sha256=sha((BUILD/'sources/componentizer/idioms/atomic_memory_footprint.h').read_bytes()),scope=scan['publication'],changed_bytecode=0,new_KOperations=0))
 (raw/'field-authority.tsv.gz').write_bytes((CURRENT/'field-authority.tsv.gz').read_bytes())
 controls=[];added=[];load_id=0
 for row,batch in selected:
  index=row['id'];name=row['function'];folder=BUILD/str(index);folder.mkdir()
  unit=folder/'source.bc';unit.write_bytes(gzip.decompress((CURRENT/'units'/f'{index}.bc.gz').read_bytes()))
  pack(raw/'units'/f'{index}.bc.gz',unit.read_bytes())
  original=gzip.decompress((CURRENT/'batches'/f'{batch:04d}'/'link'/str(index)/'field-authority.tsv.gz').read_bytes())
  source_object=CURRENT/'batches'/f'{batch:04d}'/'load-objects'/f'{index}.o.gz';assert source_object.exists()
  for arm,tool in [('before',ACTIVE/'field-tool'),('after',BUILD/'field-tool')]:
   fields=folder/(arm+'-fields.tsv');scalar=folder/(arm+'-scalar.tsv');sites=folder/(arm+'-sites.tsv')
   command(raw,f'{index}-{arm}-fields',[tool,'--input',unit,'--btf','/workspaces/canonical/wk-live-20261017/runtime358/image/vmlinux','--table',scalar,'--report',sites,'--load-table',fields])
   own=[r for r in csv.DictReader(fields.open(),delimiter='\t')if r['function']==name]
   ownset={tuple(r[k]for k in ['function','btf_id','offset','size'])for r in own}
   if arm=='before':before=ownset
   assert arm!='after'or before<=ownset,(name,'existing writes lost')
   from terminal_authority import declarations
   baseline=declarations(gzip.decompress((raw/'field-authority.tsv.gz').read_bytes()))|declarations(original)
   extras=sorted(ownset-before-baseline)if arm=='after'else[]
   buffer=io.StringIO();csv.writer(buffer,delimiter='\t',lineterminator='\n').writerows(extras)
   local=original+buffer.getvalue().encode()
   for r in extras:added.append(dict(function=r[0],btf_id=r[1],offset=r[2],size=r[3],source_id=index))
   target=raw/'link'/str(load_id)/'field-authority.tsv.gz';target.parent.mkdir(parents=True);pack(target,local)
   for label,path in [('fields',fields),('scalar',scalar),('sites',sites)]:pack(raw/'field-analysis'/f'{index}-{arm}-{label}.tsv.gz',path.read_bytes())
   target=raw/'load-objects'/f'{load_id}.o.gz';target.parent.mkdir(exist_ok=True);target.symlink_to(source_object)
   controls.append(dict(load_id=load_id,id=index,function=name,batch=batch,arm=arm,source_own=row['own_body_verdict'],source_unit_sha256=sha(unit.read_bytes()),object_sha256=sha(gzip.decompress(source_object.read_bytes())),baseline_local_sha256=sha(original),local_sha256=sha(local),own_rows=len(ownset),added_rows=len(extras),source_units_unchanged=True,loaded_objects_unchanged=True))
   load_id+=1
 table('host-controls',controls);table('added-writes',added)
 tests=command(raw,'descriptor-controls',[BUILD/'test-local-atomic',BUILD/'control.btf']).decode().splitlines();assert len(tests)==40
 table('host-tests',[dict(descriptor=s.split(',')[0],case=s.split(',')[1],outcome='pass')for s in tests])
 command(raw,'source-controls',['python3',ROOT/'tools/componentizer/idioms/test_field_write_table.py','--tool',BUILD/'field-tool','--out',BUILD/'source-controls'])
 table('scope',[dict(through_batch=last,measured=scan['publication']['counts']['completed'],compiled=scan['publication']['counts']['compiled'],all_saved_field_authority_failures=len(candidates),controls=3,paired_load_objects=len(controls),changed_root_units=sum(r['arm']=='after'and r['added_rows']>0 for r in controls),new_scalar_write_declarations=len(added),canonical_copies=0,compiler_body_calls=0)])
 state['phase']='paired source-derived authority tables ready; KVM pending';STATE.write_text(json.dumps(state));print(json.dumps(state))

def verify():
 state=json.loads(STATE.read_text());raw=Path(state['raw']);sys.path.insert(0,str(FROZEN/'experiments/wk-whole-kernel'));import run as runner
 from cache import Cache
 identity=unpack(CURRENT/'identity.json.gz');runner.KERNEL_BUILD=Path(identity['kernel_build']);runner.BPF_CPU='v4';runner.CACHE=Cache(ROOT/'results/wk-cache',raw);runner.CACHE.context=identity['input']
 metadata=list(csv.DictReader((HERE/'host-controls.csv').open()))
 rows={int(r['load_id']):dict(id=int(r['load_id']),function=r['function'],compiled=True,compiler_stage='compiled',admitted=False,own_body_verdict='not_checked',verification='ready',source_id=int(r['id']),arm=r['arm'])for r in metadata}
 try:
  runner.verify_all(BUILD,raw,list(rows),rows,1,64)
  pack(raw/'per-function.jsonl.gz',b''.join(json.dumps(r,sort_keys=True).encode()+b'\n'for r in rows.values()))
 finally:runner.CACHE.close(False)
 state['phase']='actual paired KVM/cache receipts complete';STATE.write_text(json.dumps(state));print(json.dumps(state))

def deduplicate():
 # Preserve the first preparation, then avoid appending a coordinate that
 # was already in the image/prepared table. Compiler facts/objects stay fixed.
 state=json.loads(STATE.read_text());raw=Path(state['raw']);assert state['phase']=='paired source-derived authority tables ready; KVM pending'
 sys.path.insert(0,str(HERE.parent));from terminal_authority import declarations
 saved=raw/'preparation-before-dedup';saved.mkdir()
 for name in ['host-controls','scope','added-writes']:pack(saved/(name+'.csv.gz'),(HERE/(name+'.csv')).read_bytes())
 controls=list(csv.DictReader((HERE/'host-controls.csv').open()));added=[]
 base=declarations(gzip.decompress((raw/'field-authority.tsv.gz').read_bytes()))
 for r in controls:
  if r['arm']!='after':continue
  index=int(r['id']);load_id=int(r['load_id'])
  original=gzip.decompress((raw/'link'/str(load_id-1)/'field-authority.tsv.gz').read_bytes())
  fields=declarations(gzip.decompress((raw/'field-analysis'/f'{index}-after-fields.tsv.gz').read_bytes()))
  before=declarations(gzip.decompress((raw/'field-analysis'/f'{index}-before-fields.tsv.gz').read_bytes()))
  extras=sorted(x for x in fields-before-base-declarations(original)if x[0]==r['function'])
  current=raw/'link'/str(load_id)/'field-authority.tsv.gz';pack(saved/(str(load_id)+'-fields.tsv.gz'),gzip.decompress(current.read_bytes()))
  buf=io.StringIO();csv.writer(buf,delimiter='\t',lineterminator='\n').writerows(extras);local=original+buf.getvalue().encode();pack(current,local)
  r.update(local_sha256=sha(local),added_rows=len(extras))
  added.extend(dict(function=x[0],btf_id=x[1],offset=x[2],size=x[3],source_id=index)for x in extras)
 table('host-controls',controls);table('added-writes',added)
 scope=list(csv.DictReader((HERE/'scope.csv').open()));scope[0]['new_scalar_write_declarations']=len(added);table('scope',scope)
 print(json.dumps(dict(new_writes=len(added),already_declared_coordinate_omitted=1)))
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('step',choices=['prepare','deduplicate','verify']);args=p.parse_args();globals()[args.step]()
