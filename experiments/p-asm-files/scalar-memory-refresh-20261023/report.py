from pathlib import Path
import csv,json,gzip,collections,re
r=Path('/workspaces/repository');raw=r/'results/p-scalar-memory-refresh-20261023';out=r/'experiments/p-asm-files/scalar-memory-refresh-20261023';m=json.load(open(raw/'measurement-summary.json'));cols=['kind','item','before','after','delta','detail'];rows=[]
def add(k,n,b='',a='',detail=''):rows.append(dict(zip(cols,[k,n,b,a,a-b if isinstance(a,int)and isinstance(b,int)else'',detail])))
for title,key in [('admitted_original_bodies','named'),('complete_original_closures','closure_complete')]:
 add('trial_whole_image',title,m['metrics']['retained'][key],m['metrics']['after'][key]);add('paired_current_linker',title,m['metrics']['before'][key],m['metrics']['after'][key]);add('installed_whole_image',title,m['metrics']['retained'][key],m['metrics']['retained'][key],'No candidate units installed')
for arm in ['before','after']:
 for key,value in m['metrics'][arm].items():
  if isinstance(value,int):add('cohort_'+arm,key,'',value)
 for key,value in m['metrics'][arm]['stops'].items():add('first_stop_'+arm,key,'',value)
 q=re.search(r'^'+arm+r' roots (\d+) reused (\d+) KVM (\d+)',(raw/'verify.log').read_text(),re.M);assert q;add('fresh_KVM_loads',arm,'',int(q[3]),q[2]+' exact full-ELF/field-authority reuses')
for kind,key in [('new_body','body_gains'),('lost_body_evidence','body_losses'),('new_complete_closure','whole_image_gains'),('lost_complete_closure','whole_image_losses')]:
 for name in m[key]:add(kind,name,0 if kind.startswith('new')else 1,1 if kind.startswith('new')else 0)
pair={a:{x['function']:x for x in json.load(open(raw/a/'verdicts.json'))}for a in ['before','after']};changed=0;stop=lambda x:x.get('load_verifier_message')or x.get('verifier_message')or x.get('load_verifier_note')or x.get('verification','')
for n,b in sorted(pair['before'].items()):
 a=pair['after'][n];i=str(a['id']);paths=[raw/arm/'load-objects'/(i+'.o.gz')for arm in ['before','after']];data=[gzip.decompress(p.read_bytes())if p.exists()else None for p in paths];different=data[0]!=data[1];changed+=different
 detail=dict(id=a['id'],ELF_changed=different,before_stop=stop(b),after_stop=stop(a),before_failed_subprogram=b.get('failed_subprogram'),after_failed_subprogram=a.get('failed_subprogram'),before_body=b.get('own_body_verdict'),after_body=a.get('own_body_verdict'))
 add('paired_root',n,b.get('rc','entry_refusal'),a.get('rc','entry_refusal'),json.dumps(detail,separators=(',',':')))
add('cohort','changed_ELFs','',changed)
add('orchestration','initial_materialization','','failed before KVM','prepare-initial.log: retained units with basename unit.bc.gz collided; cache now names each unit by image function ID and format, independently of its source filename')
add('orchestration','retry','','287 paired roots','prepare-retry.log; original units and object bytes retained; no failed-setup execution credit')
add('compiler','identity','','LLVM 18.1.3; BPF v3','Existing frozen generic compiler; all 166 scalar-memory roots rebuild; no new C++ rule or entry authority invented')
add('kernel','admission','','Linux 7.1.8 #10','KVM; existing MAX_SUBPROGS=2048 versus upstream 256 and approved typed-store/global-contract extensions; no budget change')
add('execution','differential_inputs','',0,'Admission replay only; zero new original-body or complete-closure gains')
with(out/'comparison.csv').open('w',newline='')as f:
 writer=csv.DictWriter(f,fieldnames=cols,lineterminator='\n');writer.writeheader();writer.writerows(rows)
assert(out/'comparison.csv').stat().st_size<=1000000
(out/'analysis.md').write_text('**No coverage gain; the retained image stays at 3,416 admitted bodies/3,246 complete closures (15,341/20,965 compiled).** All 166 roots whose first failure is scalar-address memory access rebuild with the existing generic compiler; 287 paired link attempts and KVM admission checks add no bodies or closures. Fresh baseline and candidate links each retain one fewer independent body verdict (`hybrid_set_capacity_of_cpus`), so the candidate bank is withheld. A preparation filename collision was corrected to use image function IDs; its failed setup has no execution credit. Admission uses #10 with its existing extensions/limit. [CSV](comparison.csv); raw: `results/p-scalar-memory-refresh-20261023/`. The existing Git index lock blocks commit/push.\n')
print('REPORT',len(rows),'rows',(out/'comparison.csv').stat().st_size,'bytes')
