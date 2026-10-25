"""Promote only checked six-boot application results to WK's main synthesis."""
from pathlib import Path
import json,re,subprocess,sys
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent;MAIN=ROOT/'experiments/eval/usefulness-main'
sys.path.insert(0,str(ROOT));from runtime.measure.measurement import table,table_rows
sys.path.insert(0,str(ROOT/'tools/eval/whole_image'));from publication import locked,submit_locked,save

def main():
 p=table_rows(HERE,'progress')[0];assert p['eligible_KVM_boots']=='6'and p['actual_KVM_attempts']=='11'
 a=[r for r in table_rows(HERE,'application-summary')if r['boot'].startswith('priced')];assert len(a)==3
 joint=[r for r in table_rows(HERE,'joint-summary')if r['boot'].startswith('priced')and r['metric']=='joint_ns'];siblings=[r for r in table_rows(HERE,'joint-summary')if r['boot'].startswith('priced')and r['metric']=='native_peer_ns']
 ordinary=[r for r in table_rows(HERE,'call-summary')if r['boot'].startswith('priced')];api=[r for r in table_rows(HERE,'costs')if r['boot'].startswith('priced')]
 life=next(r for r in table_rows(HERE,'lifetimes')if r['boot']=='counted');assert life['checked_counter_windows']=='5504'
 nonoverlap=sum(int(r['nonoverlapping_pairs'])for r in table_rows(HERE,'overlap-summary'))
 gain=', '.join(f"{float(r['median_gain'])*100:+.3f}%"for r in a);wins=', '.join(r['wins']+'/32'for r in a)
 charged=[int(r['charged_cost_ns'])/1e9 for r in a];credit=[float(r['projected_credit_ns'])/1e9 for r in a];kept=sum(5000 for r in a if r['kept']=='1');native=15000-kept
 def interval(data,key,scale=1):
  v=[float(r[key])*scale for r in data];return f'{min(v):.3f}–{max(v):.3f}'
 joint_price=interval(joint,'proposal_over_native');sibling_price=interval(siblings,'proposal_over_native')
 prices=interval(ordinary,'proposal_over_native');original=interval(ordinary,'original_over_native');adaptive=interval(ordinary,'adaptive_over_native');warm=interval(api,'warm_API_median_ns',1e-6)
 decisions='; '.join(r['boot']+':'+('keep'if r['kept']=='1'else'rollback')for r in a)
 concise=f"Credential-service agent: six eligible KVM boots and 33,024 primary/native sibling pairs; priced gains {gain}, wins {wins}; {kept:,} future primary jobs selected and {native:,} native. Charge {min(charged):.3f}–{max(charged):.3f}s versus {min(credit):.3f}–{max(credit):.3f}s credit. Provided IPC fixture, not a packaged application."
 paragraph=f'''<!-- WK SERVICE AGENT -->
The [persistent credential-service agent study](../accounting-service-agent-20261019/analysis.md) completes six eligible primary KVM boots, **33,024 selected and 33,024 native-sibling jobs**. Three probe-free copies measure **{gain}** full selected-job gain against the faster matched native/unchanged reference, with **{wins}** qualifying wins. The fixed 5,000-job decisions are **{decisions}**; **{kept:,} actual future primary jobs use the proposal and {native:,} run natively**. Measured charge is **{min(charged):.3f}–{max(charged):.3f}s**, including 1,994.864s of preparation and failed controls; projected credit is {min(credit):.3f}–{max(credit):.3f}s. Prior source work, untimed repairs and outer primary transport remain excluded, making cost a lower bound. This deploys an existing eight-GID batch-copy graph on provided persistent IPC fixtures with 4,097 supplementary groups. It is not a third-party packaged application, a new source proposal or a fifth target. All **{int(p['requests_checked']):,} replies and {int(p['compatibility_checks']):,} compatibility checks** pass. The authorization sibling stays native. Joint two-application windows are **{joint_price}× native** and sibling windows are **{sibling_price}× native**, reported separately from the selected-process gain. Actual inner-service intervals fail to overlap in **{nonoverlap} job pairs**; all remain in the tables, and the stronger every-job simultaneous-service criterion is unaccepted when this count is nonzero. [Joint and sibling prices](../accounting-service-agent-20261019/joint-summary.csv) and the selected adaptive alternative remain reported. This is not a uniform policy on both processes and does not prove that per-process selection is necessary.

Matched ordinary syscall-loop ratios are proposal/native **{prices}×**, unchanged/native **{original}×** and adaptive/native **{adaptive}×**. Warm selection API is **{warm}ms**, including IPC and journaling. These scopes remain separate from application gain, isolated binding cost and switching pause. The counted primary control resolves **{life['reused_root_PIDs']} reused root PIDs** with 5,504 serial-exec counter windows. Exact 272/512 selected-root calls join actual versions; native and unselected sibling roots remain zero. All 40 shared host controls pass; 5,520 earlier rows and 852,280 calls retain every field. Five earlier KVM diagnostics remain retained and charged without primary pricing credit, plus one pre-QEMU staging refusal. Original packed primary exports reproduce all published primary tables. The initial all-pairs overlap assertion fails at native-before future job 4375. The report retains every sample and records that failed criterion; the agent gain/payback criteria, workload and limits are unchanged. No new linked name or kernel/verifier change is credited.
<!-- END WK SERVICE AGENT -->
'''

 with locked(ROOT)as phase:
  path=MAIN/'RESULTS.md';s=path.read_text();start='<!-- WK SERVICE AGENT -->';end='<!-- END WK SERVICE AGENT -->'
  if start in s:
   before,rest=s.split(start,1);_,after=rest.split(end,1);s=before+paragraph.rstrip()+after
  else:
   anchor='RT’s latest [equal-volume concurrent credential services]';assert anchor in s;s=s.replace(anchor,paragraph+'\n'+anchor,1)
  path.write_text(s)
  source='experiments/eval/accounting-service-agent-20261019/application-summary.csv';data=[r for r in table_rows(MAIN,'results')if r['source']not in {source,'experiments/eval/accounting-service-agent-20261019/joint-summary.csv'}]
  for r in a:data.append(dict(component='__x64_sys_getgroups',application='persistent credential-service 4097 groups '+r['boot'],proposal='reuse eight-GID batch copy',gain_percent=float(r['median_gain'])*100,qualifying_wins=r['wins'],matched_samples=32,decision='keep'if r['kept']=='1'else'rollback',future_jobs=5000,charged_seconds=int(r['charged_cost_ns'])/1e9,projected_credit_seconds=float(r['projected_credit_ns'])/1e9,scope='provided persistent IPC fixture;full selected job inclRPC/fork/compatibility/requests/output/wait;native sibling/adaptive/joint controls retained;1994.864s failed/control charge;lower bound;no new source target',source=source))
  for r in joint:data.append(dict(component='__x64_sys_getgroups',application='paired credential-services joint '+r['boot'],proposal='reuse eight-GID batch copy forinventory only',gain_percent=(1-float(r['proposal_over_native']))*100,qualifying_wins='',matched_samples=32,decision='secondary joint price;not agent criterion',future_jobs=0,charged_seconds='',projected_credit_seconds='',scope='full pair completion window;includes unselected native authorization sibling;allpairs retained;no newkeep decision orsource target',source='experiments/eval/accounting-service-agent-20261019/joint-summary.csv'))
  table(MAIN,'results',data)
  data=table_rows(MAIN,'research-questions')
  for r in data:
   if r['question']in ['usefulness without hooks','agent evolution']:
    base=re.sub(r';credential-service joint/native [^;]+;credential-service agent:[^;]+|;credential-service agent:[^;]+','',r['answer']);r['answer']=base+';credential-service joint/native '+joint_price+'x;credential-service agent:'+gain+' in3 priced copies,'+str(kept)+' actual future selected/'+str(native)+' native'
    if 'service charge'not in r['limit']:r['limit']+=';service charge includes1994.864s failed/control preparation;provided fixture,not packaged application ornew source target;per-process necessity remains unproved'
  table(MAIN,'research-questions',data)
  status=ROOT/'experiments/wk-whole-kernel/STATUS.md';s=status.read_text();marker=' [Service agent]('
  # This sentence lives only in the WK-owned usefulness paragraph.
  lines=s.splitlines()
  for i,line in enumerate(lines):
   if line.startswith('**Main usefulness:**'):
    line=line.split(marker)[0];lines[i]=line+f' [Service agent](../eval/accounting-service-agent-20261019/analysis.md):{gain};{kept:,} future selected/{native:,} native,joint/native{joint_price}×,charged{min(charged):.1f}–{max(charged):.1f}s;provided IPC fixtures.'
  status.write_text('\n'.join(lines)+'\n')
  paths=[path,MAIN/'results.csv',MAIN/'research-questions.csv',status];blocked=[]
  for name,prefix in [('implementation.md','| WK |'),('acceptance-pocs.md','| 8 |')]:
   doc=ROOT/'docs'/name;before=doc.read_text();baseline=subprocess.check_output(['git','show','HEAD:docs/'+name],cwd=ROOT).decode()
   # Preserve foreign rows and refuse to stage any existing foreign uncommitted hunk.
   own=lambda text:'\n'.join(line for line in text.splitlines()if not line.startswith(prefix))
   foreign=own(before)!=own(baseline)
   lines=before.splitlines();found=False
   for i,line in enumerate(lines):
    if line.startswith(prefix):
     tag=' Service agent update:';line=line.split(tag)[0]+' |'if tag in line else line;assert line.endswith(' |');line=line[:-2]+tag+concise+' [Results](../experiments/eval/accounting-service-agent-20261019/analysis.md). |';lines[i]=line;found=True
   assert found and doc.read_text()==before,'shared document changed duringown row edit';doc.write_text('\n'.join(lines)+'\n')
   if foreign:print('updated own row;preserved foreign pending rows withoutstaging:'+name,flush=True);blocked.append(doc)
   else:paths.append(doc)
  if blocked:
   queued=json.loads(phase.read_text())
   for doc in blocked:queued.get('paths',{}).pop(str(doc.relative_to(ROOT)),None)
   save(phase,queued)
  submit_locked(ROOT,phase,[str(p.relative_to(ROOT))for p in paths]+[str(Path(__file__).relative_to(ROOT))],note='WK main usefulness now includes allthree fixed credential-service agent prices,actual future selection/rollback,ordinary/adaptive/joint/API costs and1994.864s charged failed/control preparation. Six eligible KVM;allprimary tables replay;provided fixtures explicitly scoped,zero newsource targets orlinked names.')
 print(concise,flush=True)
if __name__=='__main__':main()
