from pathlib import Path
import csv,gzip,json
r=Path('/workspaces/repository');raw=r/'results/p-link-abi-refresh-20261023';out=r/'experiments/p-asm-files/link-abi-refresh-20261023';cols=['kind','item','before','after','delta','detail'];rows=[]
def add(k,n,b='',a='',detail=''):rows.append(dict(zip(cols,[k,n,b,a,a-b if isinstance(a,int)and isinstance(b,int)else'',detail])))
m=json.load(open(raw/'measurement-summary.json'));sel=json.load(open(raw/'selected/measurement-summary.json'));assert m['body_losses']==['strlen','tl_pkg_mask']and len(m['whole_image_losses'])==7 and not m['whole_image_gains'];assert not sel['body_gains']and not sel['whole_image_gains']and not sel['body_losses']and not sel['whole_image_losses']
for item,key in [('admitted_original_bodies','named'),('complete_original_closures','closure_complete')]:
 add('retained_whole_image',item,m['metrics']['retained'][key],m['metrics']['retained'][key],'All 27 candidate units withheld')
 add('withheld_broad_trial',item,m['metrics']['before'][key],m['metrics']['after'][key])
add('retained_whole_image','compiled_original_units',15341,15341,'20965 original image functions; no new compiler rule')
for scope,measure in [('broad',m),('scheduler_only',sel)]:
 for arm in ['before','after']:
  for key,value in measure['metrics'][arm].items():
   if isinstance(value,int):add(scope+'_'+arm,key,'',value)
  for key,value in measure['metrics'][arm]['stops'].items():add(scope+'_first_stop_'+arm,key,'',value)
for arm in ['before','after']:
 completed=list((raw/arm/'partial').glob('*.json'));add('fresh_completed_KVM_checks',arm,'',len(completed),'Unique completed verdicts; resumed collection keeps checkpoints. Before=6, after=85; last 16 were rerun after the initial process ended without collecting them')
assert len(list((raw/'before/partial').glob('*.json')))==6 and len(list((raw/'after/partial').glob('*.json')))==85
initial={x['function']:x for x in json.load(open(raw/'initial-rows.json'))};pair={arm:{x['function']:x for x in json.load(open(raw/arm/'verdicts.json'))}for arm in ['before','after']};different=0;cleared=[]
stop=lambda x:x.get('load_verifier_message')or x.get('verifier_message')or x.get('verification','')
for name,b in sorted(pair['before'].items()):
 a=pair['after'][name];objects=[]
 for arm in ['before','after']:
  p=raw/arm/'load-objects'/(str(a['id'])+'.o.gz');objects.append(gzip.decompress(p.read_bytes())if p.exists()else None)
 changed=objects[0]!=objects[1];different+=changed
 add('broad_paired_root',name,b.get('rc','link_refusal'),a.get('rc','link_refusal'),json.dumps(dict(id=a['id'],ELF_changed=changed,before_stop=stop(b),after_stop=stop(a),before_failed_subprogram=b.get('failed_subprogram'),after_failed_subprogram=a.get('failed_subprogram'),installed=False),separators=(',',':')))
 if name in initial and(a.get('load_verifier_class')or a.get('verifier_class'))!='component_link':cleared.append(name);add('trial_left_link_refusal',name,stop(initial[name]),stop(a),'Whole-image admission and closure obligations remain separate')
assert len(cleared)==13
add('broad_cohort','changed_ELFs','',different);add('broad_cohort','link_refusals_cleared','',len(cleared))
for name in m['body_gains']:add('withheld_trial_body_gain',name,0,1)
for name in m['body_losses']:add('withheld_trial_body_loss',name,1,0,'Fresh code/prototype differs; old proof cannot be transferred')
for name in m['whole_image_losses']:add('withheld_trial_closure_loss',name,1,0)
for arm in ['before','after']:
 x=json.load(open(raw/'selected'/arm/'verdicts.json'))[0];assert x.get('verification')=='link_failure';add('scheduler_only_refusal',arm,'',stop(x),'Retaining the admitted old tl_pkg_mask unit keeps a real callback ABI mismatch; no loader request')
assert not json.load(open(raw/'source-drift.json'));add('compiler','tested_dependency_paths','',len(json.load(open(raw/'tested-dependencies.json'))),'LLVM18.1.3/BPFv3; current compiler; no new rule; 17 refusal owners plus 10 function providers rebuilt')
add('kernel','admission','','Linux7.1.8 #10','Actual KVM; existing MAX_SUBPROGS=2048 versus upstream256 and approved typed-store/global-contract extensions; no budgets changed; upstream-stock admission remains open')
add('execution','Linux_function_pairs','',0,'No target execution or differential credit; broad bank withheld after admission regression')
add('measurement','baseline_rebase','','c_next/c_start update','The two changed bank IDs do not occur among any linked members; checked in base-update-check.json. Rebased metrics retain their independent body verdict')
with(out/'comparison.csv').open('w',newline='')as f:
 writer=csv.DictWriter(f,fieldnames=cols,lineterminator='\n');writer.writeheader();writer.writerows(rows)
assert(out/'comparison.csv').stat().st_size<=1000000
(out/'analysis.md').write_text('**Retained whole-image gain: +0 bodies/+0 complete closures; 3,425 bodies/3,253 complete closures remain (15,341/20,965 compiled).** Rebuilding 17 link-refusal owners and ten providers gives 136 paired relinks and 91 fresh completed KVM admission checks, clearing 13 link refusals. The broad trial gains nine body verdicts but loses `strlen`, `tl_pkg_mask` and seven complete closures, so all 27 units are withheld. A scheduler-only update still fails its callback ABI join with the admitted old provider. No new product rule or Linux-function execution; admission uses Linux #10’s existing extensions/limit. [CSV](comparison.csv); raw: `results/p-link-abi-refresh-20261023/`. The existing Git index lock blocks commit/push.\n')
print('REPORT',len(rows),'rows',(out/'comparison.csv').stat().st_size,'bytes',different,'changed ELFs')
