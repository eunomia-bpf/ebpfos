from pathlib import Path
import csv,gzip,json,re
r=Path('/workspaces/repository');raw=r/'results/p-offset-entry-refresh-20261023';out=r/'experiments/p-asm-files/offset-entry-refresh-20261023';cols=['kind','item','before','after','delta','detail'];rows=[]
def add(k,n,b='',a='',detail=''):rows.append(dict(zip(cols,[k,n,b,a,a-b if isinstance(a,int)and isinstance(b,int)else'',detail])))
m=json.load(open(raw/'selected/measurement-summary.json'));broad=json.load(open(raw/'measurement-summary.json'));assert m['body_gains']==['c_next'] and not m['body_losses']and not m['whole_image_gains']and not m['whole_image_losses'];assert broad['body_gains']==['c_next']and not broad['body_losses']and not broad['whole_image_losses']
for label,key in [('admitted_original_bodies','named'),('complete_original_closures','closure_complete')]:add('installed_whole_image',label,m['metrics']['retained'][key],m['metrics']['after'][key],'Only c_next/c_start units retained; other 75 trial units remain outside bank')
add('installed_whole_image','compiled_original_units',15341,15341,'20965 original image functions; existing compiler; no new lowering rule')
for scope,measure in [('broad',broad),('selected',m)]:
 for arm in ['before','after']:
  for key,value in measure['metrics'][arm].items():
   if isinstance(value,int):add(scope+'_'+arm,key,'',value)
  for key,value in measure['metrics'][arm]['stops'].items():add(scope+'_first_stop_'+arm,key,'',value)
  folder=raw/('selected'if scope=='selected'else'');match=re.search(r'^'+arm+r' roots (\d+) reused (\d+) KVM (\d+)',(folder/'verify.log').read_text(),re.M);assert match
  add(scope+'_fresh_KVM_checks',arm,'',int(match[3]),match[2]+' exact full-ELF/field-authority reuses')
initial={x['function']:x for x in json.load(open(raw/'initial-rows.json'))};pair={arm:{x['function']:x for x in json.load(open(raw/arm/'verdicts.json'))}for arm in ['before','after']};changed=0;left=[]
stop=lambda x:x.get('load_verifier_message')or x.get('verifier_message')or x.get('verification','')
for name,b in sorted(pair['before'].items()):
 a=pair['after'][name];objects=[]
 for arm in ['before','after']:
  p=raw/arm/'load-objects'/(str(a['id'])+'.o.gz');objects.append(gzip.decompress(p.read_bytes())if p.exists()else None)
 different=objects[0]!=objects[1];changed+=different
 add('broad_paired_root',name,b.get('rc','entry_refusal'),a.get('rc','entry_refusal'),json.dumps(dict(id=a['id'],ELF_changed=different,before_stop=stop(b),after_stop=stop(a),before_failed_subprogram=b.get('failed_subprogram'),after_failed_subprogram=a.get('failed_subprogram'),installed=name in ['c_next','c_start']),separators=(',',':')))
 if name in initial and(a.get('load_verifier_class')or a.get('verifier_class'))!='offset_bounds':left.append(name);add('trial_left_offset_stop',name,stop(initial[name]),stop(a),'Diagnostic advancement is separate from body or closure admission')
add('broad_cohort','changed_ELFs','',changed);add('broad_cohort','targets_leaving_offset_stop','',len(left))
x=next(x for x in json.load(open(raw/'selected/after-image-state.json'))if x['function']=='c_next');assert x['own_body_verdict']=='admitted' and x['failed_subprogram']=='c_start' and x['rc']<0
for line in x['retained_global_successes']:add('independent_body_verdict','c_next','','safe',line)
add('open_execution_context','c_start','','CPU-local storage','Final load still rejects unbounded arithmetic on a percpu_ptr_. This is the next callee barrier. No Linux-function execution or differential pair is claimed; a correct native/BPF fixture needs the actual CPU-local context rather than a fabricated address')
census=r/'results/p-early-result-addresses-20261023';entries=list(csv.DictReader(open(census/'census.csv')));assert len(entries)==44 and all(int(x['encoded'])==0 and int(x['projected'])==0 for x in entries)
for x in entries:add('Cpp_result_order_census',x['function'],'',int(x['encoded']),json.dumps(x,separators=(',',':')))
add('withheld_proposal','early result encoding','',0,'44-source-function C++ census finds no eligibility change; no product rule or extra execution tests')
assert not json.load(open(raw/'source-drift.json'));add('compiler','tested_dependency_paths','',len(json.load(open(raw/'tested-dependencies.json'))),'LLVM 18.1.3/BPF v3; installed compiler; no new product rule')
add('kernel','admission','','Linux 7.1.8 #10','Actual KVM; existing MAX_SUBPROGS=2048 versus upstream 256 and approved typed-store/global-contract extensions; no budgets changed; upstream-stock admission remains open')
with(out/'comparison.csv').open('w',newline='')as f:
 writer=csv.DictWriter(f,fieldnames=cols,lineterminator='\n');writer.writeheader();writer.writerows(rows)
assert(out/'comparison.csv').stat().st_size<=1000000
(out/'analysis.md').write_text('**Whole-image gain: +1 admitted body/+0 complete closures, reaching 3,425 bodies/3,253 complete closures (15,341/20,965 compiled), with no losses.** Rebuilding 77 offset-stop owners with the existing compiler gives 128 paired relinks and 122 fresh KVM admission checks; five owners reach different failures. Selective `c_next`/`c_start` updates retain the new independent `c_next` verdict, while `c_start` still rejects CPU-local pointer arithmetic. Execution and differential comparison remain open pending a real CPU-local context. A 44-function C++ census finds no candidate for earlier result encoding. No new product rule; admission uses Linux #10’s existing extensions/limit. [CSV](comparison.csv); raw: `results/p-offset-entry-refresh-20261023/` and `results/p-early-result-addresses-20261023/`. The existing Git index lock blocks commit/push.\n')
print('REPORT',len(rows),'rows',(out/'comparison.csv').stat().st_size,'bytes',changed,'changed ELFs',len(left),'offset exits')
