"""Read complete real KVM pairs;keep controls,declines andprices distinct."""
from pathlib import Path
from contextlib import nullcontext
import argparse,csv,gzip,io,json,statistics,subprocess,sys
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT));from runtime.measure.measurement import table
from runtime.link.pipeline import check_plan
sys.path.insert(0,str(ROOT/'tools/eval/whole_image'));from publication import locked,submit_locked
STATE=ROOT/'.build/wk-whole-kernel/sqlite-process-agent-current.json'
def read(root,arm,name):return list(csv.DictReader(io.StringIO(gzip.decompress((root/arm/(name+'.csv.gz')).read_bytes()).decode())))
def upper(v):return sorted(v)[len(v)//2]
def main(publish=True):
 state=json.loads(STATE.read_text());raw=Path(state['raw']);units=[state.get('scan_units',8),state.get('lookup_units',100)];attempts=[];decisions=[];functional=[];contrasts=[];ordinary=[];ordinary_contrasts=[];selections=[];selection_costs=[];futures=[];loads=[];allpairs=[]
 for run in ['counted','counted-2','counted-3','priced-1','priced-2','priced-3']:
  exitfile=raw/(run+'-exit.json.gz')
  if not exitfile.exists():
   if run in state.get('interrupted_primary',[]):
    root=raw/run;boots=sum((root/(a+'-command.json.gz')).exists()for a in ['native','compiled'])
    attempts.append(dict(run=run,KVM_boots=boots,rc='incomplete: owner disappeared without exit receipt',host_wall_ns='',price_credit=0))
   continue
  result=json.loads(gzip.decompress(exitfile.read_bytes()));root=raw/run;boots=sum((root/(a+'-command.json.gz')).exists()for a in ['native','compiled']);attempts.append(dict(run=run,KVM_boots=boots,rc=result['rc'],host_wall_ns=result['wall_ns'],price_credit=int(run.startswith('priced')and result['rc']==0)))
  if result['rc']:continue
  plan=json.loads(gzip.decompress((root/'plan.json.gz').read_bytes()));check_plan(plan,root);pilot=run.startswith('counted');blocks=1 if pilot else 32;future=8 if pilot else 10000
  for arm in ['native','compiled']:
   d=read(root,arm,'decision');assert len(d)==1;d=d[0];pairs=read(root,arm,'pairs');assert len(pairs)==blocks*5+future+10 and all(r['errors']=='0'for r in pairs)
   assert int(d['compiled'])==int(arm=='compiled')and int(d['priced'])==int(not pilot)and int(d['blocks'])==blocks and int(d['future_pairs'])==future
   qualification=[r for r in pairs if r['stage']=='qualification'];ref=[];candidate=[];wins=0
   for block in range(blocks):
    cells={r['cell']:int(r['makespan_ns'])for r in qualification if int(r['block'])==block};assert set(cells)=={'native','unchanged','eager','per-process','reverse'}
    reference=min(cells[k]for k in ['native','unchanged','eager']);ref.append(reference);candidate.append(cells['per-process']);wins+=100*cells['per-process']<=95*reference
   reference=upper(ref);value=upper(candidate);charged=int(d['prep_ns'])+int(d['qualification_ns']);credit=max(0,reference-value)*future
   expected=int(arm=='compiled'and not pilot and blocks==32 and value*100<=reference*95 and wins>=24 and credit>charged)
   assert int(d['keep'])==expected and int(d['reference_median_ns'])==reference and int(d['candidate_median_ns'])==value and int(d['wins'])==wins and int(d['projected_credit_ns'])==credit and int(d['charged_ns'])==charged and d['errors']=='0'
   decisions.append(dict(run=run,arm=arm,**d));future_rows=[r for r in pairs if r['stage']=='future'];assert len(future_rows)==future and{r['cell']for r in future_rows}==({'per-process'}if expected else{'native'})
   futures.append(dict(run=run,arm=arm,pairs=future,CLI_jobs=2*future,selected_pairs=future if expected else 0,native_pairs=0 if expected else future,decision_scope='agent'if arm=='compiled'and not pilot else'control'))
   jobs=[];cycle_count=0
   for group in [0,1]:
    local=read(root,arm,f'applications-{group}');calls=read(root,arm,f'ordinary-{group}');api=read(root,arm,f'selection-{group}');controls=read(root,arm,f'checks-{group}');assert len(local)==blocks*5+future and len(calls)==10 and len(api)==len(local)+10
    assert all(r['errors']=='0'and int(r['queries'])==int(r['units'])==units[group]for r in local);assert all(r['errors']=='0'and r['units']==r['queries']=='128'for r in calls);assert all(r['errors']=='0'for r in controls);assert all(r['rc']=='0'for r in api)
    versions={'native':0,'unchanged':1,'eager':2,'per-process':1 if group else 2,'reverse':2 if group else 1}
    assert all(int(r['version'])==(versions[r['cell']]if arm=='compiled'else 0)for r in local+calls)
    expected_checksum=128*83;assert all(int(r['checksum'])==expected_checksum for r in calls)
    previous=0;request_kinds={}
    for row in api:
     requested=int(row['requested_version']);changed=requested!=previous
     kind='native control'if arm=='native'else'same-version request'if not changed else'native-to-compiled request'if previous==0 else'compiled-to-native request'if requested==0 else'compiled-version request'
     duration=int(row['end_ns'])-int(row['begin_ns']);selections.append(dict(run=run,arm=arm,kind=kind,duration_ns=duration,**row));request_kinds.setdefault(kind,[]).append(duration);previous=requested
    for kind,durations in request_kinds.items():selection_costs.append(dict(run=run,arm=arm,group=group,kind=kind,requests=len(durations),median_ns=statistics.median(durations),max_ns=max(durations),scope='complete worker API wall;not isolated global pause'))
    for row in calls:ordinary.append(dict(run=run,arm=arm,cycles=128,syscalls=256,**row))
    for cell in ['unchanged','eager','per-process','reverse']:
     base={r['block']:int(r['end_ns'])-int(r['begin_ns'])for r in calls if r['cell']=='native'};values=[(int(r['end_ns'])-int(r['begin_ns']))/base[r['block']]for r in calls if r['cell']==cell]
     assert len(base)==len(values)==2;ordinary_contrasts.append(dict(run=run,arm=arm,group=group,cell=cell,matched_blocks=2,median_batch_ratio=statistics.median(values),min_ratio=min(values),max_ratio=max(values),scope='128 cycles each;2syscalls+read percycle;native arm is same-native sham;not binding-only'))
    cycle_count+=128*len(calls);jobs.extend(local)
   assert len(jobs)==2*(blocks*5+future)
   functional.append(dict(run=run,arm=arm,CLI_jobs=len(jobs),scan_queries=units[0]*(blocks*5+future),indexed_queries=units[1]*(blocks*5+future),ordinary_cycles=cycle_count,ordinary_syscalls=2*cycle_count,errors=0))
   for uniform in ['native','unchanged','eager']:
    values=[int(r['makespan_ns'])for r in qualification if r['cell']==uniform];ratios=[candidate[i]/values[i]for i in range(blocks)]
    contrasts.append(dict(run=run,arm=arm,price_credit=int(not pilot and arm=='compiled'),reference=uniform,matched_blocks=blocks,candidate_upper_median_ns=value,reference_upper_median_ns=upper(values),gain_percent=100*(1-value/upper(values)),median_paired_ratio=statistics.median(ratios),worst_paired_ratio=max(ratios),below_parity_wins=sum(r<1 for r in ratios),five_percent_wins=sum(r<=.95 for r in ratios)))
   allpairs.extend(dict(run=run,arm=arm,**r)for r in pairs)
  replies=[json.loads(line)for line in gzip.decompress((root/'compiled/session-0/commands.jsonl.gz').read_bytes()).decode().splitlines()]
  assert len(replies)==5 and replies[2]['wait_status']==0 and replies[2]['children_drained']
  for index in [0,1]:
   reply=replies[index];assert reply['errno']==0 and all(f['applied']for f in reply['functions']);loads.append(dict(run=run,version=index+1,function='__x64_sys_mmap',status='current_image_verified andlinked',real_compiled_root=1,declared_native_mapping_boundary=1,new_linked_name=0))
 with (locked(ROOT)if publish else nullcontext(None))as phase:
  # Paginated exports replace the former flat CSV. Retire its explicit queue
  # entry too;otherwise a later flush refuses that now-missing old path.
  queued=json.loads(phase.read_text()).get('paths',{})if publish else{}
  tracked=subprocess.check_output(['git','ls-files','--',str(HERE.relative_to(ROOT))],cwd=ROOT,text=True).splitlines()if publish else[]
  tables={'attempts':attempts,'decisions':decisions,'functional':functional,'application-contrasts':contrasts,'ordinary':ordinary,'ordinary-contrasts':ordinary_contrasts,'selection-api':selections,'selection-costs':selection_costs,'future':futures,'loads':loads,'pairs':allpairs}
  for name,rows in tables.items():
   if rows:table(HERE,name,rows)
  complete=[r for r in decisions if r['run'].startswith('priced')and r['arm']=='compiled'];pilot_complete=any(r['run'].startswith('counted')and r['arm']=='compiled'for r in decisions)
  marker='<!-- CURRENT KVM READBACK -->';end='<!-- END CURRENT KVM READBACK -->';p=HERE/'analysis.md';text=p.read_text()
  if len(complete)==3:text=text.replace('# Packaged per-process SQLite: deployment decision pending',
                                      '# Packaged per-process SQLite: three priced decisions complete')
  if marker in text:text=text[:text.index(marker)]+text[text.index(end)+len(end):]
  text=text.rstrip()+'\n\n'+marker+'\n\nCompleted priced pairs:'+str(len(complete))+'/3;corrected counted pilot '+('passes'if pilot_complete else'pending')+'. Runtime native/compiled KVM boots:'+str(sum(int(r['KVM_boots'])for r in attempts))+'. [Every attempt](attempts.csv),[decisions](decisions.csv),[functional totals](functional.csv),[real-body loads](loads.csv),[actual future choices](future.csv). Auxiliary native-default controls have their own attempt tables. Failed pilots receive0 application/price credit.\n'
  for r in complete:text+='\n'+r['run']+':gain '+r['gain_percent']+'%;'+r['wins']+'/32 conservative5%-wins;'+('keep'if r['keep']=='1'else'rollback')+';charged '+f'{int(r["charged_ns"])/1e9:.3f}'+'s /credit '+f'{int(r["projected_credit_ns"])/1e9:.3f}'+'s.\n'
  ordinary_file=next(iter(sorted(HERE.glob('ordinary*.csv'))),Path('ordinary.csv')).name;api_file=next(iter(sorted(HERE.glob('selection-api*.csv'))),Path('selection-api.csv')).name
  text+='\nPrices are complete paired application windows;[ordinary mapping cycles]('+ordinary_file+') and[selection API walls]('+api_file+') remain separate,all CLOCK_MONOTONIC_RAW. Ordinary rows contain128 cycles/256 syscalls,not128 syscalls. Counted-pilot prices are not primary estimates. All source/callee/native boundary limitations above remain.0 newlinked names;all-eBPF closure,private inner-helper process selection,isolated binding/pause andmutable algorithms remain unproved.\n\n'+end+'\n';p.write_text(text)
  removed=sorted(n for n in set(tracked)|set(queued)if n.startswith(str(HERE.relative_to(ROOT))+'/')and n.endswith('.csv')and not(ROOT/n).exists())
  if removed:table(HERE,'paginated-retirements',[dict(path=n,cause='flat CSV replaced by <=1MB paginated extracts',new_compiler_calls=0,new_KVM_calls=0)for n in removed])
  paths=[str(p.relative_to(ROOT))for p in HERE.rglob('*')if p.is_file()and'__pycache__'not in p.parts]
  if publish:submit_locked(ROOT,phase,paths,removed=removed,note='WK packaged-process deployment real KVM readback:priced pairs '+str(len(complete))+'/3;corrected counted pilot '+str(pilot_complete)+';every failed boot,real-body load,query/cycle count,future choice anddistinct cost scope retained.0newnames;no absent result credited. Explicit retired flat CSV pathspecs preserve pagination/publication.')
 print('priced',len(complete),'/3;pilot',pilot_complete,flush=True)
 if complete and(HERE/'integrate.py').exists():subprocess.run([sys.executable,str(HERE/'integrate.py')],cwd=ROOT,check=True)
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--directory',type=Path,default=HERE);p.add_argument('--state',type=Path,default=STATE);p.add_argument('--no-publish',action='store_true');a=p.parse_args();HERE=a.directory.resolve();STATE=a.state.resolve();main(publish=not a.no_publish)
