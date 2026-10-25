#!/usr/bin/env python3
"""Report scoped source intake and the shared runtime's real entry receipts."""
import argparse,csv,gzip,json,collections,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from runtime.link.named_cohort import collect,checked_tables

def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);p.add_argument('--work',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 def js(path):return json.loads(gzip.decompress(path.read_bytes()))
 def text(path):return gzip.decompress(path.read_bytes()).decode()
 def write(name,rows):
  with(a.out/(name+'.csv')).open('w')as f:w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
  assert(a.out/(name+'.csv')).stat().st_size<1000000
 before=js(a.raw/'before-pipeline/verified.json.gz');after=js(a.raw/'pipeline/verified.json.gz');prepared=js(a.raw/'pipeline/prepared.json.gz');byname={r['function']:r for r in before};pr={r['function']:r for r in prepared}
 assert len(before)==len(after)==20 and sum(r['ready']for r in after)==19 and not any(r.get('verdict',{}).get('admitted')for r in before)
 assert sum(r.get('verdict',{}).get('admitted',False)for r in after)==19
 data=[];reasons=[]
 for r in after:
  old=byname[r['function']];assert old.get('source_sha256')==r.get('source_sha256')
  verdict=r.get('verdict',{});entry=pr.get(r['function'],{});data.append(dict(id=r['id'],function=r['function'],compiled=r['ready'],before_admitted=bool(old.get('verdict',{}).get('admitted')),after_admitted=bool(verdict.get('admitted')),entry=entry.get('status','not_compiled'),before_message=old.get('verdict',{}).get('verifier_message',''),after_message=verdict.get('verifier_message','')))
  if entry.get('status')=='native':
   kind=entry['reason'];details=entry.get('diagnostic',{}).get('refused',[])
   if details:
    kind=';'.join(d.get('status','')for d in details[0].get('dependencies',[]))or details[0]['status']
   category='runtime_refusal'if kind=='runtime_targets_unestablished'else'entry_check'
   reasons.append(dict(function=r['function'],category=category,stage=entry.get('stage',''),reason=kind,raw_reason=entry['reason'],diagnostic=json.dumps(entry.get('diagnostic',{}))))
 write('intake',data);write('entry-refusals',reasons);write('entry-classes',[dict(category=c,reason=k,functions=n)for(c,k),n in collections.Counter((r['category'],r['reason'])for r in reasons).items()])
 ready=a.work/'ready.json';ready.write_text(json.dumps(prepared));functions,metrics=collect(a.raw/'crosspage',ready,a.out/'live');assert len(functions)==3
 assert {r['function']:int(r['execution_hits'])for r in functions}=={'pipe_lock':32,'pipe_unlock':32,'folio_mark_dirty_lock':0}
 assert metrics['entry_byte_checks']==15
 checks=[];arms=[]
 for arm in ['native','compiled']:
  count=1 if arm=='native'else 5;total=0
  for phase in range(count):
   body=text(a.raw/'crosspage'/arm/f'workload-{phase}.log.gz');assert body==text(a.raw/'crosspage/native/workload-0.log.gz')
   rows=list(csv.reader(line for line in body.splitlines()if line.count(',')==3));assert len(rows)==424
   for i,(kind,got,expected,passed)in enumerate(rows):assert passed=='1';checks.append(dict(arm=arm,phase=phase,index=i,kind=kind,result=got,expected=expected,passed=passed));total+=1
  arms.append(dict(arm=arm,windows=count,checks=total,failed=0))
 write('checks',checks);write('arms',arms)
 # The deliberate exit-7 pair is a reader/cleanup control, not a failed body.
 failure=a.raw/'failure-export';assert text(failure/'compiled/controller.rc.gz').strip()=='0'
 status=list(csv.DictReader(text(failure/'compiled/workload-status.csv.gz').splitlines()));assert [r['rc']for r in status]==['0','7']
 assert text(failure/'compiled/workload-1.log.gz').strip()=='intentional-workload-exit-7'
 patches=list(csv.DictReader(text(failure/'compiled/entry-bytes.csv.gz').splitlines()));assert all(r['matched']=='1'for r in patches)
 for name in ['pipe_lock','pipe_unlock','folio_mark_dirty_lock']:assert [r for r in patches if r['function']==name][-1]['target']=='0'
 write('failure-export',[dict(control='intentional child exit 7',workload_errno=7,controller_errno=0,restored=len(functions),entry_checks=len(patches),kernel_export_complete=True)])
 write('per-call-cost',[dict(function=r['function'],calls=r['execution_hits'],median_extra_ns='',p99_extra_ns='',reason='count-only; no timing study')for r in functions])
 if not(a.out/'headline.csv').exists():
  sha=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip();ledger=list(csv.DictReader(subprocess.check_output(['git','show',sha+':experiments/wk-whole-kernel/linked-coverage/functions.csv'],cwd=ROOT,text=True).splitlines()));names={r['function']for r in ledger};new={r['function']for r in functions}-names
  write('headline',[dict(commit=sha,committed_union=len(names),new_names=';'.join(sorted(new)),new_count=len(new),union_with_this_cohort=len(names|{r['function']for r in functions}),scope='deduplicated evidence union; not simultaneous activation')])
 print(json.dumps(dict(selected=20,admitted_before=0,admitted_after=19,linked=3,observed_entries=2,observed_calls=64,checks=sum(r['checks']for r in arms))))
if __name__=='__main__':main()
