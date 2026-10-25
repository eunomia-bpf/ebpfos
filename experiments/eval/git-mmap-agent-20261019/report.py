"""Keep full Git application prices, PTE controls and ordinary costs separate."""
from pathlib import Path
import gzip,importlib.util,json,statistics,sys
from contextlib import nullcontext
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(ROOT),str(ROOT/'tools/eval/whole_image')]
from runtime.measure.measurement import report,rows,table,table_rows
from publication import locked,submit_locked

def readback(raw,out,check_outputs=None,*,publish=True):
 raw,out=Path(raw),Path(out);old=set(out.rglob('*.csv'));functional=[];ordinary=[];applications=[];futures=[];attempts=[];loads=[];boots=0;traces=[];call_pairs=[];call_summary=[]
 if check_outputs is None:
  spec=importlib.util.spec_from_file_location('git_workload_controls',HERE/'run.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);check_outputs=module.check_outputs
 for group in ['preflight','main']:
  parent=raw/group
  if not(parent/'consumed-inputs.zip').exists():continue
  target=out/('preflight'if group=='preflight'else'measurement');summary=report(parent,target);boots+=summary['boots']
  for boot in sorted((parent/'kvm').iterdir()):
   if not boot.is_dir():continue
   arm=boot.name;functional.extend(dict(group=group,**r)for r in check_outputs(parent,arm));jobs=rows(boot/'measurement-jobs.csv.gz')
   decision=next(r for r in table_rows(target,'measurement-decisions')if r['arm']==arm)
   future=[j for j in jobs if j['round']==('1'if group=='preflight'else'4')]
   assert len(future)==(8 if group=='preflight'else 256)
   assert all(j['variant']==('proposal'if decision['keep']=='1'else'native')for j in future)
   futures.append(dict(group=group,boot=arm,jobs=len(future),actual_proposal_jobs=len(future)if decision['keep']=='1'else 0,actual_native_jobs=0 if decision['keep']=='1'else len(future),native_peer_jobs=len(future)))
   attempts.append(dict(group=group,boot=arm,**json.loads(gzip.decompress((parent/(arm+'-host.json.gz')).read_bytes()))))
   for j in jobs:
    if j['workload']=='mapping-cost':
     for role,suffix in [('selected','.log.gz'),('native-peer','-peer.log.gz')]:
      fields=gzip.decompress((boot/('job-'+j['job']+suffix)).read_bytes()).decode().split()
      ordinary.append(dict(group=group,boot=arm,job=j['job'],round=j['round'],warmup=j['warmup'],variant=j['variant'],role=role,cycles=256,syscalls=512,elapsed_ns=fields[2],PTEs_present_before_touch=fields[4],scope='256 mmap/16-page-read/munmap cycles; not isolated binding; PTE control outside inner timer'))
    if j['workload']=='git-trace':
     path=boot/('job-'+j['job']+'.gz')
     if path.exists():
      text=gzip.decompress(path.read_bytes()).decode();private=[line for line in text.splitlines()if 'PROT_READ, MAP_PRIVATE,'in line and '= -1'not in line]
      assert private,'actual Git caller trace hasno successful exactprivate-read mapping'
      traces.append(dict(boot=arm,job=j['job'],variant=j['variant'],successful_exact_private_read_calls=len(private),scope='counted diagnostic only;syscall arguments,notper-mapping compiledhitcounter'))
   selected={r['job']:r for r in ordinary if r['group']==group and r['boot']==arm and r['role']=='selected'}
   samples=1 if group=='preflight'else 8
   for round_number in range(1 if group=='preflight'else 4):
    population={v:[j for j in jobs if j['workload']=='mapping-cost'and j['round']==str(round_number)and j['warmup']=='0'and j['variant']==v]for v in ['native','original','proposal']}
    duration=lambda j:int(selected[j['job']]['elapsed_ns'])/256
    for i,p in enumerate(population['proposal']):
     n=min(duration(j)for j in population['native'][i::samples]);o=duration(population['original'][i]);value=duration(p)
     call_pairs.append(dict(group=group,boot=arm,round=round_number,sample=i,native_ns_per_cycle=n,unchanged_ns_per_cycle=o,proposal_ns_per_cycle=value,unchanged_over_native=o/n,proposal_over_native=value/n))
   matched=[r for r in call_pairs if r['group']==group and r['boot']==arm]
   call_summary.append(dict(group=group,boot=arm,pairs=len(matched),unchanged_over_native=statistics.median(r['unchanged_over_native']for r in matched),proposal_over_native=statistics.median(r['proposal_over_native']for r in matched),scope='matched 256-cycle mmap/16-page-read/munmap loop; two syscalls per cycle; PTE control outside timer; not binding-only cost'))
   if not arm.startswith('native'):
    for path in sorted((boot/'server').glob('candidate*.load-attempts.csv.gz')):
     for row in rows(path):assert row['load_rc']=='0';loads.append(dict(group=group,boot=arm,file=path.name,**row))
   if group=='main':
    contrasts=[r for r in table_rows(target,'measurement-contrasts')if r['arm']==arm];assert len(contrasts)==32
    applications.append(dict(boot=arm,native_gain_percent=statistics.median(100*(1-int(r['proposal_ns'])/int(r['native_ns']))for r in contrasts),conservative_gain_percent=100*float(decision['median_gain']),wins=decision['wins'],samples=decision['samples'],keep=decision['keep'],charged_seconds=int(decision['charged_cost_ns'])/1e9,projected_credit_seconds=float(decision['projected_credit_ns'])/1e9))
 for name,data,fields in [('functional',functional,None),('ordinary',ordinary,None),('ordinary-pairs',call_pairs,None),('ordinary-summary',call_summary,None),('application-summary',applications,['boot','native_gain_percent','conservative_gain_percent','wins','samples','keep','charged_seconds','projected_credit_seconds']),('future',futures,None),('attempts',attempts,None),('loads',loads,None),('Git-mapping-traces',traces,['boot','job','variant','successful_exact_private_read_calls','scope'])]:table(out,name,data,fields)
 prices=[r for r in applications if r['boot'].startswith('priced')]
 table(out,'progress',[dict(stage='complete'if len(prices)==3 else'actual prefix',actual_KVM_boots=boots,priced_copies=len(prices),keeps=sum(int(r['keep'])for r in prices),new_source_function_targets=0,new_linked_names=0)])
 text=f'\n<!-- ACTUAL GIT -->\nActual KVM boots:{boots};probe-free prices:{len(prices)}/3. [Application prices](application-summary.csv),[all Git outputs](functional.csv),[real body loads](loads.csv),[ordinary loops/PTEs](ordinary.csv),[actual future choices](future.csv),[task entry counts](preflight/measurement-task-engagement.csv),[Git mmap arguments](Git-mapping-traces.csv).\n'
 for r in prices:text+=f'\n{r["boot"]}:native gain{r["native_gain_percent"]:.3f}%,conservative{r["conservative_gain_percent"]:.3f}%,{r["wins"]}/32wins;'+('keep'if r['keep']=='1'else'rollback')+f';charged{r["charged_seconds"]:.3f}s/credit{r["projected_credit_seconds"]:.3f}s.\n'
 text+='\nComplete jobs include launch/protocol/output/wait. Ordinary mapping loops andAPI costs remain separate. No isolated binding/pause,per-process necessity,source equivalence,all-eBPF closure ornet study profit isclaimed. All current authoring/setup costs remain charged;historical construction/prior research andouterboot/export stay unamortized. New policy graph,existing mmap source-function target;0newlinkednames.\n<!-- END ACTUAL GIT -->\n'
 with (locked(ROOT)if publish else nullcontext(None))as phase:
  p=out/'analysis.md';body=p.read_text();start='<!-- ACTUAL GIT -->';end='<!-- END ACTUAL GIT -->'
  if start in body:a,rest=body.split(start,1);_,b=rest.split(end,1);body=a.rstrip()+text+b
  else:body+=text
  p.write_text(body)
  if publish:submit_locked(ROOT,phase,[p for p in out.rglob('*')if p.is_file()and p.suffix in {'.py','.cpp','.c','.md','.json','.csv'}],removed=old-set(out.rglob('*.csv')),note=f'WK Git policy actualprefix:{boots}KVM,{len(prices)}/3prices;exactGit outputs,real loads,task entries,PTE/nativecaller controls andfixed decisions retained.0newsource-functiontargets/linkednames.')
 return dict(boots=boots,prices=len(prices))

if __name__=='__main__':
 state=json.loads((ROOT/'.build/wk-whole-kernel/git-mmap-agent-current.json').read_text());print(readback(state['raw'],HERE))
