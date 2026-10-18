#!/usr/bin/env python3
"""Scope saved original units; production LLVM pass selects checked NULL entries."""
from pathlib import Path
import argparse,concurrent.futures,csv,gzip,hashlib,importlib.util,json,os,re,subprocess,sys,tempfile,zipfile
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parents[3]
HERE=Path(__file__).resolve().parent
BUILD=ROOT/'.build/wk-null-adapter-repair-current'
STATE=ROOT/'.build/wk-whole-kernel/null-adapter-repair-current.json'
CURRENT=ROOT/'results/wk-open-image-20261018T032107Z'
ACTIVE=ROOT/'.build/wk-whole-kernel/wk-open-image-20261018T032107Z'
FROZEN=ACTIVE/'sources/e98bb0237fc343adeb66ee1a3af148ac85b7f790'

def unpack(p):return json.loads(gzip.decompress(p.read_bytes()))
def sha(data):return hashlib.sha256(data).hexdigest()
def pack(p,data):
 p.parent.mkdir(parents=True,exist_ok=True)
 if not isinstance(data,bytes):data=json.dumps(data,sort_keys=True).encode()
 p.write_bytes(gzip.compress(data,mtime=0))
def table(name,rows):
 with(HERE/(name+'.csv')).open('w')as f:
  w=csv.DictWriter(f,list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
 assert(HERE/(name+'.csv')).stat().st_size<=1000000

def command(raw,label,argv,env=None):
 argv=list(map(str,argv));r=subprocess.run(argv,capture_output=True,env=env)
 pack(raw/'host'/(label+'.gz'),json.dumps(dict(argv=argv,rc=r.returncode)).encode()+b'\n'+r.stdout+r.stderr)
 r.check_returncode();return r.stdout

def scan():
 publication=unpack(CURRENT/'stream-publication.json.gz');rows={}
 for batch in range(publication['batch']+1):
  for row in map(json.loads,gzip.open(CURRENT/'batches'/f'{batch:04d}'/'per-function.jsonl.gz','rt')):
   rows[row['id']]=(row,batch)
 names=set()
 for line in Path('/workspaces/canonical/wk-live-20261017/runtime358/selected-compiler-v2.def').read_text().splitlines():
  found=re.search(r'"(?:__ebpfos_native_packet_)?__ebpfos_native_null_\d+_([^".]+)(?:\.source-null-formals)?"',line)
  if found:names.add(found[1])
 def one(item):
  index,(row,batch)=item
  if not row['compiled']:return None
  data=gzip.decompress((CURRENT/'units'/f'{index}.bc.gz').read_bytes())
  with tempfile.NamedTemporaryFile()as f:
   f.write(data);f.flush();text=subprocess.check_output(['llvm-dis-18',f.name,'-o','-'],text=True)
  calls=[]
  for line in text.splitlines():
   if not re.search(r'\bcall\b',line)or not re.search(r'\bnull\b',line):continue
   found=re.search(r'@([^ (]+)\(',line)
   if found and found[1]in names:calls.append(found[1])
  if not calls:return None
  return dict(id=index,function=row['function'],batch=batch,source_own=row['own_body_verdict'],native_calls=';'.join(sorted(set(calls))),source_unit_sha256=sha(data))
 with concurrent.futures.ThreadPoolExecutor(max_workers=8)as workers:
  candidates=[x for x in workers.map(one,rows.items())if x]
 candidates.sort(key=lambda x:x['id'])
 table('candidates',candidates)
 table('scope',[dict(source_run=str(CURRENT.relative_to(ROOT)),through_batch=publication['batch'],measured=len(rows),compiled=sum(r['compiled']for r,b in rows.values()),literal_null_candidate_functions=len(candidates),declared_adapter_originals=len(names),canonical_copies=0)])
 print(json.dumps(dict(scanned=len(rows),candidates=len(candidates))),flush=True)

def prepare():
 if STATE.exists():
  state=json.loads(STATE.read_text());assert state['phase']=='host preparation; KVM pending'
  raw=Path(state['raw']);initial=raw/'host/4510-before-reconcile.gz'
  retained=initial.with_name('4510-before-reconcile-initial-unscoped.gz')
  if initial.exists()and not retained.exists():initial.rename(retained)
 else:
  raw=ROOT/'results'/('wk-null-adapter-repair-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ'));raw.mkdir()
  state=dict(raw=str(raw),build=str(BUILD),source_run=str(CURRENT),phase='host preparation; KVM pending')
  STATE.write_text(json.dumps(state))
 for name in ['driver','bpf-codegen','loader','result-codec']:
  if not(BUILD/name).exists():(BUILD/name).symlink_to(ACTIVE/name)
 identity=unpack(CURRENT/'identity.json.gz')
 env=dict(os.environ,EBPFOS_TYPE_BTF=str(Path(identity['kernel_build'])/'vmlinux'),EBPFOS_NATIVE_SET=identity['native_set'])
 spec=importlib.util.spec_from_file_location('contracts',HERE.parent/'caller-input-replay/contract_readback.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
 candidates=list(csv.DictReader((HERE/'candidates.csv').open()))
 # The census excludes its measured root from the native set. Reuse that
 # existing metadata writer; a full catalog would try to import the root.
 sys.path.insert(0,str(HERE.parent.parent/'wk-busybox-open'))
 sys.path.insert(0,str(HERE.parent))
 from scoped import definition
 catalog=unpack(Path('/workspaces/canonical/wk-live-20261017/runtime358/selected-candidate-definition-v2.json.gz'))
 # Include the two published-interface trust refusals and an admitted scalar control.
 selected=candidates+[dict(id=i,function=n,batch=b,source_own=v)for i,n,b,v in [(4334,'task_rq_unlock',0,'rejected'),(4549,'task_rq_unlock.4934',0,'rejected'),(4459,'nr_running',0,'admitted')]if str(i)not in {r['id']for r in candidates}]
 # Resolve actual source batch for controls instead of relying on inventory order.
 batch_rows={}
 for folder in sorted((CURRENT/'batches').iterdir()):
  if not(folder/'per-function.jsonl.gz').exists():continue
  for row in map(json.loads,gzip.open(folder/'per-function.jsonl.gz','rt')):batch_rows[row['function']]=(row,int(folder.name))
 controls=[];load_id=0
 for selected_row in selected:
  row,batch=batch_rows[selected_row['function']];index=row['id'];folder=BUILD/str(index);folder.mkdir(exist_ok=True)
  declaration=folder/'native-set.def';definition(catalog,declaration,excluded={row['function']})
  pack(raw/'derived'/f'{index}-native-set.def.gz',declaration.read_bytes())
  env['EBPFOS_NATIVE_SET']=str(declaration)
  source=folder/'source.bc';source.write_bytes(gzip.decompress((CURRENT/'units'/f'{index}.bc.gz').read_bytes()))
  original_obj=folder/'source.o';original_obj.write_bytes(gzip.decompress((CURRENT/'objects'/f'{index}.o.gz').read_bytes()))
  original=m.BTF(original_obj);graphs=original.functions();original.close()
  pack(raw/'derived'/f'{index}-source.bc.gz',source.read_bytes());pack(raw/'derived'/f'{index}-source.o.gz',original_obj.read_bytes())
  for arm,plugin in [('before',ACTIVE/'types.so'),('after',BUILD/'types.so')]:
   adapted=folder/(arm+'-reconciled.bc')
   output=command(raw,f'{index}-{arm}-reconcile',['opt-18','-load-pass-plugin='+str(plugin),'-passes=ebpfos-native-reconcile,verify',source,'-o',adapted],env)
   derived=folder/(arm+'.bc');obj=folder/(arm+'.o')
   command(raw,f'{index}-{arm}-driver',[BUILD/'driver','--input',adapted,'--entry',row['function'],'--btf','/workspaces/canonical/20261006-2d3e88d9f/vmlinux.btf','--out',derived,'--published-contracts'],env)
   command(raw,f'{index}-{arm}-codegen',[BUILD/'bpf-codegen','-mtriple=bpf','-mcpu=v4','-filetype=obj',derived,'-o',obj])
   lowered=command(raw,f'{index}-{arm}-disassembly',['llvm-dis-18',adapted,'-o','-']).decode()
   final=m.BTF(obj);outgraphs=final.functions();final.close()
   root='__wk_btf_'+row['function'].encode().hex()
   assert outgraphs[root]==graphs[root],(index,'published root interface changed')
   target=raw/'link'/str(load_id)/'field-authority.tsv.gz';target.parent.mkdir(parents=True,exist_ok=True)
   target.write_bytes((CURRENT/'batches'/f'{batch:04d}'/'link'/str(index)/'field-authority.tsv.gz').read_bytes())
   pack(raw/'derived'/f'{index}-{arm}.bc.gz',derived.read_bytes());pack(raw/'load-objects'/f'{load_id}.o.gz',obj.read_bytes())
   controls.append(dict(load_id=load_id,id=index,function=row['function'],batch=batch,arm=arm,source_own=row['own_body_verdict'],source_unit_sha256=sha(source.read_bytes()),reconciled_sha256=sha(adapted.read_bytes()),object_sha256=sha(obj.read_bytes()),null_calls_projected=sum(int(x)for x in re.findall(rb'"native_null_formals":(\d+)',output)),root_interface_unchanged=True,checked_adapter_calls=sum('__ebpfos_native_null_'in l and 'call 'in l for l in lowered.splitlines())))
   load_id+=1
 table('host-controls',controls)
 (raw/'field-authority.tsv.gz').write_bytes((CURRENT/'field-authority.tsv.gz').read_bytes())
 pack(raw/'identity.json.gz',dict(base=identity,changed_header='tools/componentizer/native_set/null_formal_calls.h',header_sha256=sha((BUILD/'sources/componentizer/native_set/null_formal_calls.h').read_bytes()),before_plugin_sha256=sha((ACTIVE/'types.so').read_bytes()),after_plugin_sha256=sha((BUILD/'types.so').read_bytes()),published_contracts=True))
 pack(raw/'host/host-controls.gz',command(raw,'host-controls',[BUILD/'test-null',BUILD]))
 state['phase']='paired published-interface objects prepared; KVM pending';STATE.write_text(json.dumps(state));print(json.dumps(state),flush=True)

def verify():
 state=json.loads(STATE.read_text());raw=Path(state['raw'])
 sys.path.insert(0,str(FROZEN/'experiments/wk-whole-kernel'));import run as runner
 from cache import Cache
 identity=unpack(CURRENT/'identity.json.gz');runner.KERNEL_BUILD=Path(identity['kernel_build']);runner.BPF_CPU='v4';runner.CACHE=Cache(ROOT/'results/wk-cache',raw);runner.CACHE.context=identity['input']
 controls=list(csv.DictReader((HERE/'host-controls.csv').open()))
 rows={int(r['load_id']):dict(id=int(r['load_id']),function=r['function'],compiled=True,compiler_stage='compiled',admitted=False,own_body_verdict='not_checked',verification='ready',arm=r['arm'],source_id=int(r['id']))for r in controls}
 try:
  runner.verify_all(BUILD,raw,list(rows),rows,1,64)
  pack(raw/'per-function.jsonl.gz',b''.join(json.dumps(r,sort_keys=True).encode()+b'\n'for r in rows.values()))
 finally:runner.CACHE.close(False)
 state['phase']='paired KVM receipt collection complete';STATE.write_text(json.dumps(state));print(json.dumps(state),flush=True)

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('step',choices=['scan','prepare','verify']);args=p.parse_args();globals()[args.step]()
