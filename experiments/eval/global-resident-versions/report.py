"""Check shared-service versions and matched real application/cold API windows."""
from pathlib import Path
import argparse,csv,gzip,io,json,statistics,sys,tempfile,zipfile
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from runtime.measure.measurement import report as common_report,rows,table,table_rows
from runtime.link.transactions import check_replies

def report(raw,out):
 out.mkdir(parents=True,exist_ok=True);cohorts=[]
 with tempfile.TemporaryDirectory(prefix='global-resident-views-')as d:
  temp=Path(d)
  with zipfile.ZipFile(raw/'consumed-inputs.zip')as z:
   for mode in ['offer','resident']:
    view=temp/mode;(view/'kvm').mkdir(parents=True)
    with zipfile.ZipFile(view/'consumed-inputs.zip','w',zipfile.ZIP_DEFLATED)as plan:plan.writestr('build/plan.json',z.read('build/plan-'+mode+'.json'))
    for arm,label in [('native-before','native-before'),('counted',mode+'-counted'),('priced',mode+'-priced'),('native-after','native-after')]:
     (view/'kvm'/arm).symlink_to(raw/'kvm'/label,target_is_directory=True)
    target=temp/(mode+'-tables');result=common_report(view,target);assert result['jobs']==400 and result['boots']==4
    for p in target.glob('*.csv'):table(out,mode+'-'+p.stem,list(csv.DictReader(p.open())))
    cohorts.append(dict(mode=mode,view_boots=4,view_jobs=400,shared_native_boots=2,actual_new_links=0,scope='two native controls are shared between cohorts;actual distinct study600 jobs/6 boots'))
 cases=[];pairs=[];entry=[];loads=[];engagement=[];boots=[]
 labels=['native-before','offer-counted','resident-counted','offer-priced','resident-priced','native-after']
 for label in labels:
  boot=raw/'kvm'/label;jobs=rows(boot/'measurement-jobs.csv.gz');assert len(jobs)==100
  launch=json.loads(gzip.decompress((raw/'kvm'/(label+'-command.json.gz')).read_bytes()))
  boots.append(dict(boot=label,jobs=100,image_sha256=launch['image_sha256'],cpus=4,memory_MiB=4096))
  counts={}
  if label.endswith('counted'):
   for r in rows(boot/'server/call-counts-pid.csv.gz'):counts[int(r['tgid'])]=counts.get(int(r['tgid']),0)+int(r['calls'])
  for job in jobs:
   c=rows(boot/('job-'+job['job']+'-crypto.csv.gz'))[0];a=rows(boot/('job-'+job['job']+'-access.csv.gz'));f=rows(boot/('job-'+job['job']+'-cleanup.csv.gz'))[0]
   assert job['clock']=='CLOCK_MONOTONIC'and int(job['begin_ns'])<=int(c['begin_ns'])<=int(c['end_ns'])<=int(job['end_ns'])
   assert c['mode']=='explicit-unlock'and c['data_ok']=='1'and c['updates']=='4096'and c['warm_updates']=='512'and c['counter']=='4608'and c['cow_checks']=='2'and c['authentication_refusals']=='1'and c['locked_kb']=='0'
   assert len(a)==3 and all(r['passed']=='1'for r in a)
   assert all(f[k]=='1'for k in ['data_ok','allocations_freed','unlock_zeroed'])and f['remaining_user_page_vmas']=='0'and f['final_locked_kb']=='0'
   cases.append(dict(boot=label,job=job['job'],variant=job['variant'],linked=job['linked'],**c,access_checks=3,cleanup_pass=1))
   if label.endswith('counted'):
    n=counts.get(int(c['pid']),0);assert (n>0)==(job['linked']=='1');engagement.append(dict(boot=label,job=job['job'],variant=job['variant'],linked=job['linked'],calls=n))
  for round in range(4):
   pop=[r for r in jobs if r['round']==str(round)and r['warmup']=='0'];data={v:[int(r['elapsed_ns'])for r in pop if r['variant']==v]for v in ['native','original','proposal']}
   for i,value in enumerate(data['proposal']):
    native=min(data['native'][i::4]);original=data['original'][i];pairs.append(dict(boot=label,round=round,sample=i,native_ns=native,original_ns=original,proposal_ns=value,gain=1-value/min(native,original),clock='CLOCK_MONOTONIC'))
  if label.startswith('native'):continue
  words=rows(boot/'server/entry-bytes.csv.gz');assert words[-1]['target']=='0';assert len({(r['word0'],r['word1'])for r in words if r['target']=='0'})==1
  for word in words:
   assert word['matched']=='1'
   if int(word['target']):
    code=int(word['word0']).to_bytes(8,'little');assert code[0]==0xe9 and int(word['trace_address'])+5+int.from_bytes(code[1:5],'little',signed=True)==int(word['target'])
    exports=rows(boot/'server'/(Path(word['dump_prefix']).name+'.exports.csv.gz'));assert any(r['function']=='is_mergeable_anon_vma'and r['address']==word['target']for r in exports)
   entry.append(dict(boot=label,**word))
  for p in (boot/'server').glob('*.load-attempts.csv.gz'):
   for r in rows(p):assert r['load_rc']=='0';loads.append(dict(boot=label,file=p.name,**r))
  candidate_files=list((boot/'server').glob('candidate*.load-attempts.csv.gz'))
  assert len(candidate_files)==(2 if label.startswith('resident')else 10)
 comparison=[]
 for mode in ['offer','resident']:
  cost=table_rows(out,mode+'-measurement-command-costs');commands=table_rows(out,mode+'-measurement-commands');runs=table_rows(out,mode+'-measurement-runs')
  for arm in ['counted','priced']:
   selected=[r for r in commands if r['arm']==arm and r['operation']=='link'];warm=selected[2:];assert len(warm)==8
   assert all(r['kind']==('resident_entry_select'if mode=='resident'else'verify_materialize_link')for r in warm)
   comparison.append(dict(mode=mode,arm=arm,actual_boot=mode+'-'+arm,warm_link_requests=8,warm_link_median_ns=statistics.median(int(r['elapsed_ns'])for r in warm),warm_link_total_ns=sum(int(r['elapsed_ns'])for r in warm),all_command_wall_ns=sum(int(r['elapsed_ns'])for r in commands if r['arm']==arm),full_guest_round_ns=next(r['round_ns']for r in runs if r['arm']==arm),target_loads=2 if mode=='resident'else 10,scope='matched argv/clocks;API includes IPC/journal/readback;not isolated kernel pause orordinary-call cost'))
 control=raw/'kvm/controls';assert gzip.decompress((control/'controller.rc.gz').read_bytes()).strip()==b'0'
 requests=[json.loads(l)for l in gzip.decompress((raw/'commands.jsonl.gz').read_bytes()).splitlines()];replies=[json.loads(l)for l in gzip.decompress((control/'replies.jsonl.gz').read_bytes()).splitlines()]
 checked=check_replies(requests,replies,require_bindings=True)
 for i in range(2,10):
  assert replies[i]['active']==['is_mergeable_anon_vma']and replies[i]['bindings'][0]['candidate']==2
  if i<7:assert replies[i]['partial']and all(r['errno']==-22 and not r['applied']for r in replies[i]['functions'])
 assert [replies[i]['bindings'][0]['candidate']if replies[i]['bindings']else 0 for i in [0,1,10,11,12,13]]==[1,2,1,2,0,2]
 control_words=rows(control/'control/entry-bytes.csv.gz');assert control_words and all(r['matched']=='1'for r in control_words)and control_words[-1]['target']=='0'
 old=raw/'kvm/old-control';assert gzip.decompress((old/'controller.rc.gz').read_bytes()).strip()==b'0'
 old_requests=[json.loads(l)for l in gzip.decompress((raw/'old-commands.jsonl.gz').read_bytes()).splitlines()];old_replies=[json.loads(l)for l in gzip.decompress((old/'replies.jsonl.gz').read_bytes()).splitlines()]
 assert old_requests[2]['candidates']=={'is_mergeable_anon_vma':1}and old_replies[2]['bindings'][0]['candidate']==2
 try:check_replies(old_requests,old_replies,require_bindings=True)
 except RuntimeError as e:assert 'requested resident'in str(e)
 else:raise AssertionError('old ignored selector was not caught')
 table(out,'old-selector-control',[dict(command=i,op=r['op'],errno=r['errno'],requested=json.dumps(old_requests[i].get('candidates',{})),actual_bindings=json.dumps(r['bindings']),scope='actual old controller silently ignores candidate-only request;new shared transaction reader refuses it')for i,r in enumerate(old_replies)])
 for label in ['controls','old-control']:
  command=json.loads(gzip.decompress((raw/'kvm'/(label+'-command.json.gz')).read_bytes()));boots.append(dict(boot=label,jobs=0,image_sha256=command['image_sha256'],cpus=4,memory_MiB=4096))
 table(out,'selector-controls',[dict(r,command=i,active=json.dumps(r['active']),bindings=json.dumps(r['bindings']),functions=json.dumps(r.get('functions',[])))for i,r in enumerate(replies)])
 table(out,'control-entry-bytes',control_words)
 table(out,'boots',boots);table(out,'cohorts',cohorts);table(out,'application-effects',cases);table(out,'application-pairs',pairs);table(out,'entry-bytes',entry);table(out,'loads',loads);table(out,'engagement',engagement);table(out,'comparison',comparison)
 table(out,'application-summary',[dict(boot=label,samples=16,median_gain=statistics.median(x['gain']for x in pairs if x['boot']==label),wins_5pct=sum(x['gain']>=.05 for x in pairs if x['boot']==label),scope='probe-free within-boot benefit'if label.endswith('priced')else'control;not application price')for label in labels])
 table(out,'progress',[dict(actual_KVM_boots=8,actual_crypto_jobs=600,shared_native_boots=2,actual_compiled_calls=sum(x['calls']for x in engagement),new_links=0,new_policy_proposals=0,status='shared retained global selection/control/application checks complete;broader PoC8 remains unaccepted')])
 return dict(actual_KVM_boots=8,jobs=600,controls=checked,entry_checks=len(entry),control_entry_checks=len(control_words),comparison=comparison)

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path);p.add_argument('--out',type=Path,default=HERE);a=p.parse_args();raw=a.raw or Path(json.loads((ROOT/'.build/wk-whole-kernel/global-resident-current.json').read_text())['raw']);print(json.dumps(report(raw,a.out)),flush=True)
