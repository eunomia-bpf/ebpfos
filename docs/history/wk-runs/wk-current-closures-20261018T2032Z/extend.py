"""Read this immutable checkpoint, its matching ELF receipts and earlier run."""
from pathlib import Path
from collections import Counter
import csv,gzip,hashlib,json,re,sys
ROOT=Path(__file__).resolve().parents[4];OUT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'experiments/wk-whole-kernel'))
from object_closure import prior_proofs
from cache import Cache,verdict_key
from call_free_closure import elf_root,complete_loaded
from read_helper_closure import replay_bodies
from checkpoint_delta import compare,first_stop
from report import failure_clusters,page_clusters
from scheduler_kinds import kind,KINDS
from runtime.measurement import table
SOURCE=ROOT/'results/wk-open-image-20261018T152115Z';OLD=ROOT/'results/wk-open-image-20261018T032107Z'
RAW=SOURCE/'object-closure'/OUT.name
snapshot=json.loads(gzip.decompress((RAW/'input-snapshot.json.gz').read_bytes()))
last=snapshot['publication']['batch'];current=[];contexts={}
with Path('/workspaces/canonical/20261006-2d3e88d9f/inventory/functions.tsv').open()as f:inventory={r['function']for r in csv.DictReader(f,delimiter='\t')}
for i in range(last+1):
 batch=SOURCE/'batches'/f'{i:04d}'
 with gzip.open(batch/'per-function.jsonl.gz','rt')as f:current.extend(map(json.loads,f))
 p=batch/'verdict-cache-inputs.json.gz'
 if p.exists():
  context=json.loads(gzip.decompress(p.read_bytes()));contexts.update((int(index),context)for index in context['objects'])
assert len(current)==snapshot['counts']['published_originals']
assert len({r['function']for r in current})==len(current)and all(r['function']in inventory for r in current)
with gzip.open(OLD/'per-function.jsonl.gz','rt')as f:before=[r for r in map(json.loads,f)if r['function']in inventory]
assert len(before)==len(inventory)==20965
with(ROOT/'experiments/m2-busybox-set/canonical-executed.tsv').open()as f:busybox={r['function']for r in csv.DictReader(f,delimiter='\t')}
with(ROOT/'experiments/wk-module-cut/large-members.csv').open()as f:scheduler={r['function']for r in csv.DictReader(f)if r['module']=='kernel/sched'}
joined,summary,advances=compare(before,current,busybox,scheduler)
table(OUT,'comparison-functions',joined);table(OUT,'comparison-counts',summary)
table(OUT,'admitted-past-classes',advances)
table(OUT,'busybox-first-stops',[r for r in joined if r['BusyBox']])
table(OUT,'scheduler-gain-kinds',[dict(kind=k,newly_own_admitted=sum(not r['before_own']and r['after_own']and r['scheduler']and kind(r['function'])==k for r in joined),new_links=0)for k in KINDS])
# Keep every actual complete-load refusal, even when the root itself is safe.
load_only=[dict(function=r['function'],own_body_admitted=int(r['own_body_verdict']=='admitted'),complete_load_cause=first_stop(r,'complete'),load_PC=r.get('load_verifier_instruction'))for r in current if r.get('own_body_verdict')=='admitted'and not complete_loaded(r)]
table(OUT,'own-admitted-load-refusals',load_only)
old_by_name={r['function']:r for r in before}
table(OUT,'opcode-correction',[dict(function=r['function'],compiler_stage=r['compiler_stage'],before_label=r.get('compiler_cause',''),normalized_cause=first_stop(r,'complete'),actual_diagnostic=r.get('compiler_message',''),compiled=int(r['compiled']))for r in before if not r['compiled']and first_stop(r,'complete')=='codegen: unimplemented opcode'])
def complete_failure_projection(data):
 projected=[]
 for source in data:
  row=dict(source,admitted=complete_loaded(source))
  if row['compiled']and row.get('own_body_verdict')=='admitted'and not row['admitted']:
   row['verifier_class']=row.get('load_verifier_class')or row.get('load_verification')or'not_checked'
   row['verifier_message']=row.get('load_verifier_message','')
  projected.append(row)
 return projected
for label,data in [('older-complete',before),('current-prefix',current)]:
 clusters=failure_clusters(complete_failure_projection(data))
 table(OUT,label+'-causes',[dict(cause=r['cause'],functions=r['functions'],owner=r['owner'])for r in clusters])
 table(OUT,label+'-visible-causes',[dict(cause=r['cause'],functions=r['functions'],owner=r['owner'])for r in page_clusters(clusters)])
records=json.loads(gzip.decompress((RAW/'records.json.gz').read_bytes()));proofs=json.loads(gzip.decompress((RAW/'proofs.json.gz').read_bytes()))
proof_by_name={p['function']:p for p in proofs};rows={r['function']:r for r in current}
assert {r['function']for r in records}=={n for n,r in rows.items()if complete_loaded(r)and r.get('own_body_verdict')=='admitted'}
assert set(proof_by_name)=={r['function']for r in records if r['emitted_closure_complete']}
readback=[];cache=Cache(ROOT/'results/wk-cache',RAW)
for r in records:
 if not r['emitted_closure_complete']:continue
 name=r['function'];p=proof_by_name[name];row=rows[name];context=contexts[row['id']]
 identity=context['objects'][str(row['id'])];obj=cache.read_blob(identity)
 recipe=dict(object=identity,image=context['image'],btf=context['btf'],loader=context['loader'],protocol=context.get('object_protocols',{}).get(str(row['id']),context['protocol']))
 key=verdict_key(obj,recipe['image'],recipe['btf'],recipe['loader'],recipe['protocol'])
 assert key==row['verdict_cache_key']==p['verdict_cache_key']and recipe==p['verdict_recipe']
 header,payload=cache.read(key);load=json.loads(payload['json'])
 assert load['rc']==0 and load['stage']=='load'and hashlib.sha256(payload['verifier']).hexdigest()==p['verifier_SHA256']
 if 'bodies'in p:
  replay_bodies(p)
  for body,facts in p['bodies'].items():
   assert elf_root(obj,body)==facts['shape']and facts['positive_global_message']in payload['verifier'].decode()
  bodies=len(p['bodies']);mode='global body graph'
 else:
  shape=elf_root(obj,name);assert shape==p['shape']
  assert all(shape[k]==0 for k in ['call_instructions','function_values','implicit_packet_loads','function_relocations','exception_bytes'])
  view=p['LLVM'];assert view['root']['Binding']['Value']==1 and view['root']['Value']==shape['root_start']and view['root']['Size']==shape['root_bytes']
  assert not view['exception_bytes']and not any(x['function']or x['executable']for x in view['root_relocations'])
  code=bytearray()
  for line in view['disassembly'].splitlines():
   parts=line.split('\t')
   if len(parts)>=3 and re.fullmatch(r'\s*[0-9a-f]+:',parts[0]):code.extend(bytes.fromhex(parts[1]))
  assert code.hex()==shape['code_hex']and p['verifier_global_line']in payload['verifier'].decode()
  bodies=1;mode='singleton with saved independent LLVM extent'
 assert bodies-1==r['real_helpers']
 readback.append(dict(function=name,mode=mode,closed_bodies=bodies,real_helpers=bodies-1,reused_same_receipt=r['reused_same_receipt'],actual_loaded_receipt_matches=1))
assert len(readback)==snapshot['counts']['current_emitted_closures']
table(OUT,'saved-capsule-readback',readback)
prior_names={n for n,key in prior_proofs([OLD])};closed=set(proof_by_name)
table(OUT,'matched-closures',[dict(current_prefix_originals=len(rows),previous_full_positive_names=len(prior_names),previous_positives_in_current_prefix=len(prior_names&rows.keys()),current_emitted_closures=len(closed),new_positive_names=len(closed-prior_names),previous_positive_names_not_established=len((prior_names&rows.keys())-closed),source_equivalence='unestablished',new_links=0)])
table(OUT,'scheduler-closure-kinds',[dict(kind=k,closures=sum(name in scheduler and kind(name)==k for name in closed))for k in KINDS])
(RAW/'comparison.json.gz').write_bytes(gzip.compress(json.dumps(dict(publication=snapshot['publication'],summary=summary,functions=joined,advances=advances,loaded_capsule_readback=readback)).encode(),mtime=0))
(RAW/'extend.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes(),mtime=0))
(RAW/'checkpoint_delta.py.gz').write_bytes(gzip.compress((ROOT/'experiments/wk-whole-kernel/checkpoint_delta.py').read_bytes(),mtime=0))
(RAW/'report.py.gz').write_bytes(gzip.compress((ROOT/'experiments/wk-whole-kernel/report.py').read_bytes(),mtime=0))
print(json.dumps(dict(summary=summary,positive_capsules=len(readback),modes=Counter(r['mode']for r in readback),real_helpers=sum(r['real_helpers']for r in readback),own_admitted_load_refusals=len(load_only))),flush=True)
