#!/usr/bin/env python3
"""Read retained first stops, guest logs and focused driver parent controls."""
from collections import Counter
import csv,gzip,hashlib,json,re
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools/eval/whole_image'))
from report import cause
from verifier_diagnostics import classify

RAW=ROOT/'results/wk-module-cut-20261015T044116Z/regressions'
OUT=ROOT/'archive/history/wk-runs/wk-module-cut-20261015T044116Z'
BEFORE='wk-busybox-open-scope-20261014T221552Z';AFTER='wk-busybox-open-scope-20261015T003254Z'
def read(path):return json.loads(gzip.decompress(path.read_bytes()))
def table(name,rows,fields=None):
 with (OUT/name).open('w') as stream:
  writer=csv.DictWriter(stream,fieldnames=fields or list(rows[0]),lineterminator='\n');writer.writeheader();writer.writerows(rows)
 if (OUT/name).stat().st_size>1_000_000:raise ValueError('CSV exceeds 1 MB')
def function(text,name):
 match=re.search(r'^define [^\n]*@'+re.escape(name)+r'\([^\n]*\).*?^}',text,re.M|re.S)
 if not match:raise ValueError('missing '+name)
 # Resolve retained branch/source-location payloads rather than comparing local IDs.
 metadata=dict(re.findall(r'^!(\d+) = (.*)$',text,re.M))
 # Debug attachments and their renumbering are metadata, not instructions.
 lines=[]
 for line in match.group().splitlines():
  if '@llvm.dbg.' in line:continue
  line=re.sub(r'!dbg !\d+,?\s*','',line);line=re.sub(r',? !dbg !\d+','',line)
  line=re.sub(r'!(prof|srcloc) !(\d+)',lambda m:'!'+m[1]+' '+metadata[m[2]],line)
  lines.append(line.split(';')[0].rstrip())
 return '\n'.join(lines)
def main():
 movement=list(csv.DictReader((ROOT/'archive/history/wk-runs'/f'{AFTER}-result/first-stop-functions.csv').open()))
 movement=[r for r in movement if r['movement']=='regressed'];assert len(movement)==145
 logs=read(RAW/'logs.json.gz');current={r['function']:r for r in read(ROOT/'results'/AFTER/'result.json.gz')['root_rows']}
 linked={r['function']:r for r in csv.DictReader((ROOT/'experiments/v-verifier/NATIVE-LINKED-CONTRACTS-20261014.csv').open()) if r['kind']=='paired_root' and r['changed']=='1'}
 rows=[]
 for original in movement:
  name=original['function'];log=logs['current'][name];terminal,instruction=log['terminal'];row=dict(current[name]);row['load_verifier_message']=terminal;row['load_verifier_class']=classify(terminal)
  new_cause=cause(row);entry=log['prefix'].split('subprog#0 __wk_btf_')[-1].split('subprog#1')[0]
  producer='VMA/field' if 'bpf_find_vma' in entry else 'task/embedded' if 'bpf_get_current_task_btf' in entry else 'per-CPU storage' if 'bpf_this_cpu_ptr' in entry else 'global/map storage'
  if 'write authority' in terminal or name=='check_vma_flags':
   owner='U (entry producer); V (callee contract)';commits='2e672a164; e0ecc301e; a74e5dde2';status='class mechanism/source attribution; per-function causal commit not isolated'
   obligation='make generated typed producers agree with the actual global memory/object contract; retain field/lifetime/write-authority checks'
   if producer in ['VMA/field','task/embedded']:commits='2e672a164 (activation); 497a71b63; 8a9d48686; c8c06a7a4 (paths)'
   if name=='wq_worker_running':commits='2e672a164';status='same-input parent/commit host control isolates entry producer; saved KVM records the refusal'
   if name=='path_put':commits='e0ecc301e';status='same-input parent/commit host control isolates embedded entry producer; saved KVM records the refusal'
  elif 'dereference of modified percpu_ptr_' in terminal:
   owner='U (per-CPU entry producer); WK (diagnostic reader)';commits='2e672a164; e0ecc301e; a74e5dde2';status='class mechanism/source attribution; per-function causal commit not isolated'
   obligation='preserve the per-CPU base until bpf_this_cpu_ptr, then select the typed member; no verifier relaxation'
   if name=='update_rq_clock':commits='2e672a164';status='same-input parent/commit host control isolates producer; later source lowering moves the offset before helper in saved KVM'
  elif name in linked and 'type=map_value' in terminal:
   owner='V (global contract); U (entry producer)';commits='3340f092c; 86c1a3c03';status='published same-source KVM pair reproduces this named contract/entry transition'
   obligation='supply a valid typed caller for the strengthened required-native-object contract; keep the contract'
  else:
   owner='V (global contract); U (entry/loop pointer transport)';commits='86c1a3c03; 3340f092c; c8c3aeb2c; 6d2a2339e';status='candidate interaction interval only; no isolated causal commit'
   obligation='preserve nominal pointer contracts from source through global/loop-frame arguments and provide a valid caller'
  rows.append(dict(function=name,lost_admission=original['previous_phase']=='admitted',previous_phase=original['previous_phase'],previous_cause=original['previous_cause'],previous_instruction=original['previous_instruction'],current_phase=original['current_phase'],current_cause=new_cause,current_instruction=instruction,current_diagnostic=terminal,entry_producer=producer,owner=owner,commits=commits,attribution=status,remaining_obligation=obligation))
 table('regressions.csv',rows)
 groups=Counter(r['current_cause'] for r in rows)
 table('regression-classes.csv',[dict(cause=c,functions=n,lost_admissions=sum(r['lost_admission'] for r in rows if r['current_cause']==c),owner_breakdown=json.dumps(dict(Counter(r['owner'] for r in rows if r['current_cause']==c)),sort_keys=True)) for c,n in sorted(groups.items(),key=lambda x:(-x[1],x[0]))])
 pairs=read(RAW/'driver-pairs.json.gz')+read(RAW/'embedded-driver-pairs.json.gz');controls=[]
 comparisons=[('351a4a21e','2e672a164',n) for n in ['wq_worker_running','path_put','update_rq_clock']]+[('90d54c7d7','a74e5dde2',n) for n in ['wq_worker_running','path_put','update_rq_clock']]+[('5c4de8919','e0ecc301e','path_put')]
 for old,new,name in comparisons:
  selected=[next(r for r in pairs if r['revision'].startswith(rev) and r['function']==name) for rev in [old,new]]
  assert selected[0]['source_hash']==selected[1]['source_hash'] and all(r['rc']==0 for r in selected)
  texts=[gzip.decompress((RAW/(rev+'-'+name+'.ll.gz')).read_bytes()).decode() for rev in [old,new]]
  bodies=[function(t,name) for t in texts];entries=[function(t,'__wk_load_test') for t in texts]
  controls.append(dict(function=name,parent=selected[0]['revision'],commit=selected[1]['revision'],source_sha256=selected[0]['source_hash'],body_ir_equal=bodies[0]==bodies[1],entry_ir_equal=entries[0]==entries[1],parent_entry=entries[0],commit_entry=entries[1],compiler_calls=2,kvm_calls=0))
 table('regression-driver-controls.csv',controls)
 assert len(rows)==145 and sum(r['lost_admission'] for r in rows)==15
 print('regressions',len(rows),'lost admissions',sum(r['lost_admission'] for r in rows),'driver controls',len(controls),'equal bodies',sum(r['body_ir_equal'] for r in controls))
if __name__=='__main__':main()
