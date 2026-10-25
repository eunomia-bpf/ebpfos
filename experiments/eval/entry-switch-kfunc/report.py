"""Read actual application effects and optional cold-switch map observations."""
from pathlib import Path
import argparse,csv,gzip,hashlib,json,statistics,sys,zipfile
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from runtime.measure.measurement import rows,report as common_report,table,table_rows

def report(raw,out,identity=None):
 out.mkdir(parents=True,exist_ok=True)
 common=common_report(raw,out);assert common['boots']==6 and common['jobs']==600
 labels=['native-before','timed-0','counted','priced','timed-1','native-after']
 boots=[];effects=[];pairs=[];words=[];engagement=[];loadrows=[];contained=[]
 for label in labels:
  boot=raw/'kvm'/label;jobs=rows(boot/'measurement-jobs.csv.gz');assert len(jobs)==100
  command=json.loads(gzip.decompress((raw/'kvm'/(label+'-command.json.gz')).read_bytes()))
  boots.append(dict(arm=label,image_sha256=command['image_sha256'],cpus=4,memory_MiB=4096,jobs=len(jobs),new_links=0))
  local=[]
  counts={}
  if label=='counted':
   for r in rows(boot/'server/call-counts-pid.csv.gz'):counts[int(r['tgid'])]=counts.get(int(r['tgid']),0)+int(r['calls'])
  for job in jobs:
   c=rows(boot/('job-'+job['job']+'-crypto.csv.gz'))[0];a=rows(boot/('job-'+job['job']+'-access.csv.gz'));f=rows(boot/('job-'+job['job']+'-cleanup.csv.gz'))[0]
   assert job['clock']=='CLOCK_MONOTONIC'and int(job['begin_ns'])<=int(c['begin_ns'])<=int(c['end_ns'])<=int(job['end_ns'])
   assert c['mode']=='explicit-unlock'and c['data_ok']=='1'and c['updates']=='4096'and c['warm_updates']=='512'and c['cow_checks']=='2'and c['authentication_refusals']=='1'and c['counter']=='4608'and c['locked_kb']=='0'
   assert len(a)==3 and all(x['passed']=='1'for x in a)
   assert all(f[k]=='1'for k in ['data_ok','allocations_freed','unlock_zeroed'])and f['remaining_user_page_vmas']=='0'and f['final_locked_kb']=='0'
   effects.append(dict(arm=label,job=job['job'],variant=job['variant'],linked=job['linked'],**c,access_checks=len(a),cleanup_pass=1))
   local.append(job)
   if label=='counted':
    calls=counts.get(int(c['pid']),0);assert (calls>0)==(job['linked']=='1');engagement.append(dict(job=job['job'],variant=job['variant'],linked=job['linked'],pid=c['pid'],calls=calls))
  for round in range(4):
   pop=[r for r in local if r['round']==str(round)and r['warmup']=='0'];data={v:[int(r['elapsed_ns'])for r in pop if r['variant']==v]for v in ['native','original','proposal']}
   for i,value in enumerate(data['proposal']):
    native=min(data['native'][i::4]);original=data['original'][i];pairs.append(dict(arm=label,round=round,sample=i,native_ns=native,original_ns=original,proposal_ns=value,gain=1-value/min(native,original),clock='CLOCK_MONOTONIC',scope='full real-library client wall;same argv;faster native neighbor andunchanged compiled reference'))
  if label.startswith('native'):continue
  entry=rows(boot/'server/entry-bytes.csv.gz');assert entry[-1]['target']=='0';assert len({(r['word0'],r['word1'])for r in entry if r['target']=='0'})==1
  for word in entry:
   assert word['matched']=='1'
   if int(word['target']):
    data=int(word['word0']).to_bytes(8,'little');assert data[0]==0xe9 and int(word['trace_address'])+5+int.from_bytes(data[1:5],'little',signed=True)==int(word['target'])
    exports=rows(boot/'server'/(Path(word['dump_prefix']).name+'.exports.csv.gz'));assert any(r['function']=='is_mergeable_anon_vma'and r['address']==word['target']for r in exports)
   words.append(dict(arm=label,**word))
  for p in (boot/'server').glob('*.load-attempts.csv.gz'):
   for r in rows(p):assert r['load_rc']=='0';loadrows.append(dict(arm=label,file=p.name,**r))
  timed=rows(boot/'server/switch-kernel-times.csv.gz');assert bool(timed)==label.startswith('timed')
  if not timed:continue
  api=rows(boot/'command-times.csv.gz');last={}
  for row in timed:
   assert row['observed']=='1'and row['control_result']==row['kernel_result']=='0'
   descriptor=int(row['descriptor']);sequence=int(row['sequence']);assert sequence==last.get(descriptor,0)+1;last[descriptor]=sequence
   begin,end=int(row['begin_ns']),int(row['end_ns']);hits=[r for r in api if int(r['begin_ns'])<=int(row['clock_begin_ns'])<=begin<=end<=int(r['end_ns'])]
   assert len(hits)==1 or not hits and row['operation'].startswith('shutdown-')and row['from']==row['to']=='0'
   if hits:assert row['operation'].startswith(hits[0]['operation']+'-')
   contained.append(dict(arm=label,**row,API_command=hits[0]['command']if hits else'',API_wall_ns=hits[0]['elapsed_ns']if hits else'',scope='cold in-kernel switch span lies inside actual client command;shutdown native no-op isoutside command'))
 table(out,'boots',boots);table(out,'application-effects',effects);table(out,'application-pairs',pairs);table(out,'entry-bytes',words);table(out,'load-attempts',loadrows);table(out,'engagement',engagement);table(out,'contained-switches',contained)
 table(out,'application-summary',[dict(arm=label,paired_jobs=16,median_gain=statistics.median(x['gain']for x in pairs if x['arm']==label),wins_5pct=sum(x['gain']>=.05 for x in pairs if x['arm']==label),scope='priced'if label=='priced'else'control;not policy price')for label in labels])
 table(out,'progress',[dict(raw=identity or str(raw),real_KVM_boots=6,real_crypto_jobs=len(effects),kernel_observations=len(contained),new_links=0,status='matched kfunc observation complete;binding-only price,uninstrumented whole pause,per-process memory remain open')])
 return dict(**common,kernel_observations=len(contained),entry_checks=len(words),compiled_calls=sum(r['calls']for r in engagement))

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path);p.add_argument('--out',type=Path,default=HERE);p.add_argument('--identity');a=p.parse_args()
 raw=a.raw or Path(json.loads((ROOT/'.build/wk-whole-kernel/entry-switch-kfunc-current.json').read_text())['raw']);print(json.dumps(report(raw,a.out,a.identity)),flush=True)
