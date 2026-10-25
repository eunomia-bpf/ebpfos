#!/usr/bin/env python3
"""Read configured-source receipts through the shared named cohort reader."""
import argparse,csv,gzip,json,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from runtime.link.named_cohort import collect

def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);p.add_argument('--work',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 def js(p):return json.loads(gzip.decompress(p.read_bytes()))
 def write(name,data):
  with(a.out/(name+'.csv')).open('w')as f:w=csv.DictWriter(f,fieldnames=list(data[0]),lineterminator='\n');w.writeheader();w.writerows(data)
  assert(a.out/(name+'.csv')).stat().st_size<1000000
 verified=js(a.raw/'configured/verified.json.gz');prepared=js(a.raw/'configured/prepared.json.gz');(a.work/'ready.json').write_text(json.dumps(prepared))
 assert len(verified)==19 and sum(r['ready']for r in verified)==17 and sum(r.get('verdict',{}).get('admitted',False)for r in verified)==9
 entries={r['function']:r for r in prepared};data=[]
 for r in verified:
  v=r.get('verdict',{});entry=entries.get(r['function'],{});reason=entry.get('reason','');detail=entry.get('diagnostic',{}).get('refused',[])
  if detail:reason=';'.join(x.get('status','')for x in detail[0].get('dependencies',[]))or detail[0]['status']
  data.append(dict(id=r['id'],function=r['function'],compiled=r['ready'],admitted=bool(v.get('admitted')),stage=r['stage'],entry=entry.get('status','not_offered'),refusal=reason or v.get('verifier_message','')or r.get('diagnostic','')))
 write('functions',data);write('sources',js(a.raw/'scope.json.gz'))
 checks=[];arms=[]
 for label,run,expected in [('first',a.raw/'configured/runtime',424),('copy',a.raw/'copy',536)]:
  for arm in ['native','compiled']:
   windows=1 if arm=='native'else 5
   for phase in range(windows):
    body=gzip.decompress((run/arm/f'workload-{phase}.log.gz').read_bytes());assert body==gzip.decompress((run/'native/workload-0.log.gz').read_bytes())
    rows=list(csv.reader(line for line in body.decode().splitlines()if line.count(',')==3));assert len(rows)==expected
    for i,(kind,got,want,passed)in enumerate(rows):assert passed=='1';checks.append(dict(run=label,arm=arm,phase=phase,index=i,kind=kind,result=got,expected=want,passed=passed))
   arms.append(dict(run=label,arm=arm,windows=windows,checks=expected*windows,failed=0))
 write('checks',checks);write('arms',arms)
 f,m=collect(a.raw/'copy',a.work/'ready.json',a.out/'live');assert len(f)==6 and m['entry_byte_checks']==30
 assert {r['function']:int(r['execution_hits'])for r in f}=={'vfs_setpos':0,'generic_file_open':0,'generic_file_rw_checks':32,'pipe_lock':48,'pipe_unlock':48,'file_seek_cur_needs_f_lock':0}
 write('cost',[dict(function=r['function'],calls=r['execution_hits'],median_extra_ns='',p99_extra_ns='',scope='count-only; no timing study')for r in f])
 print(json.dumps(dict(selected=19,compiled=17,admitted=9,emitted=6,entry_refusals=3,checks=sum(r['checks']for r in arms),observed_calls=128)))
if __name__=='__main__':main()
