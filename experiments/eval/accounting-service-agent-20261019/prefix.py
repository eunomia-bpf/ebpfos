"""Publish the actual first application price while fixed remaining arms run."""
from pathlib import Path
import json,subprocess,sys
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent;MAIN=ROOT/'experiments/eval/usefulness-main'
sys.path.insert(0,str(ROOT));from runtime.measure.measurement import table,table_rows
sys.path.insert(0,str(ROOT/'tools/eval/whole_image'));from publication import locked,submit_locked,save

def main():
 p=table_rows(HERE,'progress')[0];assert p['eligible_KVM_boots']=='3'
 r=next(r for r in table_rows(HERE,'application-summary')if r['boot']=='priced');assert r['kept']=='0'
 gain=float(r['median_gain'])*100;cost=int(r['charged_cost_ns'])/1e9;credit=float(r['projected_credit_ns'])/1e9
 paragraph=f'''<!-- WK SERVICE AGENT -->
The [credential-service agent prefix](../accounting-service-agent-20261019/analysis.md) has three checked primary KVM boots and 16,512 selected/native sibling pairs. The first probe-free price is **{gain:+.3f}% full selected-job gain**, {r['wins']}/32 qualifying wins: it rolls back and runs all **5,000 future primary jobs natively**. The joint two-application window is **1.088× native** and the native sibling wall is **1.083× native**;these do not show a paired-workload gain. It misses the fixed 5% gain and 75% win thresholds; **{cost:.3f}s charged cost** also exceeds **{credit:.3f}s projected credit**. The cost includes 1,994.864s of measured preparation and failed controls and remains a lower bound. Ordinary proposal/native is 0.427× versus unchanged/native 1.451×; compose/select API is 0.533ms, separate from binding price or switching pause. These are provided persistent C IPC services, not packaged production applications or a new source target. One native-control future pair has no inner-service overlap (3.188ms gap), so the stronger every-job concurrency criterion fails; every sample remains. The remaining native control and two independent prices are running. No new linked name or source proposal is credited.
<!-- END WK SERVICE AGENT -->
'''
 brief=f'Service agent prefix:3 checked KVM,{gain:+.3f}%,{r["wins"]}/32→rollback/5,000 actual future native jobs;{cost:.3f}s charge/{credit:.3f}s credit. One nonoverlapping native future pair retained;stronger universal concurrency unaccepted. Remaining3 fixed arms pending;0new targets/names.'
 with locked(ROOT)as phase:
  path=MAIN/'RESULTS.md';s=path.read_text();start='<!-- WK SERVICE AGENT -->';end='<!-- END WK SERVICE AGENT -->'
  if start in s:
   before,rest=s.split(start,1);_,after=rest.split(end,1);s=before+paragraph.rstrip()+after
  else:
   anchor='RT’s latest [equal-volume concurrent credential services]';assert anchor in s;s=s.replace(anchor,paragraph+'\n'+anchor,1)
  path.write_text(s);source='experiments/eval/accounting-service-agent-20261019/application-summary.csv';data=[v for v in table_rows(MAIN,'results')if v['source']not in {source,'experiments/eval/accounting-service-agent-20261019/joint-summary.csv'}]
  data.append(dict(component='__x64_sys_getgroups',application='persistent credential-service 4097 groups priced',proposal='reuse eight-GID batch copy',gain_percent=gain,qualifying_wins=r['wins'],matched_samples=32,decision='rollback',future_jobs=5000,charged_seconds=cost,projected_credit_seconds=credit,scope='three-boot prefix;provided persistent IPC fixture;full selected job;1994.864s failed/control prep;lower bound;universal concurrency criterion failed;all samples retained;remaining3 fixed arms pending',source=source));data.append(dict(component='__x64_sys_getgroups',application='paired credential-services joint priced',proposal='reuse eight-GID batch copy forinventory only',gain_percent=(1-1.0882094058821585)*100,qualifying_wins='',matched_samples=32,decision='secondary joint price;not agent criterion',future_jobs=0,charged_seconds='',projected_credit_seconds='',scope='fullpair window withnative authorization sibling;every sample retained;not newkeep orsource target',source='experiments/eval/accounting-service-agent-20261019/joint-summary.csv'));table(MAIN,'results',data)
  paths=[path,MAIN/'results.csv',Path(__file__)];blocked=[]
  for name,prefix in [('implementation.md','| WK |'),('acceptance-pocs.md','| 8 |')]:
   doc=ROOT/'docs'/name;s=doc.read_text();head=subprocess.check_output(['git','show','HEAD:docs/'+name],cwd=ROOT).decode();outside=lambda text:'\n'.join(line for line in text.splitlines()if not line.startswith(prefix))
   foreign=outside(s)!=outside(head)
   lines=s.splitlines()
   for i,line in enumerate(lines):
    if line.startswith(prefix):
     tag=' Service agent update:';line=line.split(tag)[0]+' |'if tag in line else line;assert line.endswith(' |');lines[i]=line[:-2]+tag+brief+' [Checked data](../experiments/eval/accounting-service-agent-20261019/analysis.md). |'
   assert doc.read_text()==s,'shared document changed duringown row edit';doc.write_text('\n'.join(lines)+'\n')
   if foreign:print('updated own row;preserved foreign pending rows withoutstaging:'+name,flush=True);blocked.append(doc)
   else:paths.append(doc)
  status=ROOT/'experiments/wk-whole-kernel/STATUS.md';lines=status.read_text().splitlines()
  for i,line in enumerate(lines):
   if line.startswith('**Main usefulness:**'):lines[i]=line.split(' [Service agent](')[0]+f' [Service agent](../eval/accounting-service-agent-20261019/analysis.md):first price{gain:+.3f}%,{r["wins"]}/32→rollback/5,000 future native;joint/native1.088×;{cost:.1f}s charge/{credit:.1f}s credit. Remaining3 arms pending;provided fixtures.'
  status.write_text('\n'.join(lines)+'\n');paths.append(status)
  if blocked:
   queued=json.loads(phase.read_text())
   for doc in blocked:queued.get('paths',{}).pop(str(doc.relative_to(ROOT)),None)
   save(phase,queued)
  submit_locked(ROOT,phase,[str(p.relative_to(ROOT))for p in paths],note='WK main usefulness/WK andPoC8 rows nowinclude actual first credential-service application price:+3.304%,12/32 rejects;5000 future jobs native;2044.197s charge/13.734s credit. One nonoverlapping native future pair retained;stronger universal concurrency criterion unaccepted. Remaining3 fixed arms continue;no new targets/names.')
 print(brief,flush=True)
if __name__=='__main__':main()
