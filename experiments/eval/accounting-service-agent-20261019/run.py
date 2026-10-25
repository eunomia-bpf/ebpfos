"""Run the fixed agent plan through the shared runner and check real IPC data."""
from pathlib import Path
import csv,gzip,hashlib,json,sys
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT));from runtime.measure.measure import run_plan
from runtime.measure.measurement import rows,table

def checks(boot):
 result=[];reference={};expected=1469598103934665603
 for i in range(4097):expected=((expected^(2*i+1))*1099511628211)&((1<<64)-1)
 for job in rows(boot/'measurement-jobs.csv.gz'):
  if job['workload']!='credential-service':continue
  for role,group,suffix in [('selected',0,'.log.gz'),('native-peer',1,'-peer.log.gz')]:
   prefix='app-'+str(group)+'-job-'+job['job'];requests=rows(boot/(prefix+'-jobs.csv.gz'));process=rows(boot/(prefix+'-process.csv.gz'))
   assert len(requests)in(1,256)and len(process)==1,(boot,job['job'],role)
   p=process[0];assert p['group']==str(group)and p['jobs']=='256'and p['checks']=='17'and p['errors']=='0'and p['pid']==p['pgrp']
   if group==0:assert p['pid']==job['pid'],(job,p)
   else:assert p['pid']==rows(boot/('job-'+job['job']+'-peer-receipt.csv.gz'))[0]['pid']
   assert int(p['end_ns'])>int(p['begin_ns'])
   batch=1469598103934665603
   for i in range(256):batch=((batch^expected)*1099511628211)&((1<<64)-1)
   if len(requests)==256:
    for i,r in enumerate(requests):
     gid=8194 if group and i%2 else 8193
     assert r['job']==str(i)and r['correct']==r['allow']==r['deny']=='1'and r['input_gid']==str(gid)and r['decision']==str(gid&1)and r['digest']==str(expected)and r['bytes']==str(16413 if group else 16420)
     assert int(r['elapsed_ns'])>0 and int(r['child_pgrp'])==int(p['pgrp'])
    latencies=sorted(int(r['elapsed_ns'])for r in requests);q=dict(min_ns=latencies[0],median_ns=latencies[128],p95_ns=latencies[243],p99_ns=latencies[253],max_ns=latencies[-1])
   else:
    r=requests[0];assert r['requests']==r['correct']=='256'and r['errors']=='0'and r['bytes']==str(16413 if group else 16420)
    assert r['input_gid_sum']==str(256*8193+128*group)and r['decision_sum']==str(256-128*group)and r['response_digest']==str(batch)
    assert r['child_pgrp']==p['pgrp'];q={k:int(r[k])for k in ['min_ns','median_ns','p95_ns','p99_ns','max_ns']};assert 0<q['min_ns']<=q['median_ns']<=q['p95_ns']<=q['p99_ns']<=q['max_ns']
   output=gzip.decompress((boot/('job-'+job['job']+suffix)).read_bytes());digest=hashlib.sha256(output).hexdigest()
   # Full compatibility stdout includes byte-prefix hashes, not just success.
   if role not in reference:assert job['variant']=='native';reference[role]=output
   assert output==reference[role],(boot,job['job'],role)
   final='application,'+('membership-authorization'if group else'group-inventory')+',groups,4097,jobs,256,digest,'+str(batch)+',errors,0\n';assert output.endswith(final.encode())
   receipt=job if group==0 else rows(boot/('job-'+job['job']+'-peer-receipt.csv.gz'))[0]
   assert int(receipt['begin_ns'])<=int(p['begin_ns'])<int(p['end_ns'])<=int(receipt['end_ns'])
   client=requests[0]['child_pid'];assert int(client)>0 and client!=p['pid']and all(r['child_pid']==client for r in requests)
   result.append(dict(job=job['job'],round=job['round'],variant=job['variant'],role=role,root_pid=p['pid'],client_pid=client,service_begin_ns=p['begin_ns'],service_end_ns=p['end_ns'],clock='CLOCK_MONOTONIC',requests=256,request_rows=len(requests),response_digest=batch,**q,compatibility_checks=17,all_correct=1,stdout_sha256=digest,request_digest=expected,bytes_per_reply=16413 if group else 16420))
 return result

def main():
 state_path=ROOT/'.build/wk-whole-kernel/accounting-service-current.json';state=json.loads(state_path.read_text());raw,work=Path(state['raw']),Path(state['build']);session=json.loads((HERE/'session.json').read_text())
 for label in sys.argv[1:]or ['counted','native-before','priced','native-after','priced-2','priced-3']:
  if(raw/'kvm'/label).exists():raise ValueError('retain first actual attempt '+label)
  (raw/(label+'-study-driver.py.gz')).write_bytes(gzip.compress(Path(__file__).read_bytes(),mtime=0))
  run_plan(session,ROOT,work/'map-runs',raw,label)
  output=checks(raw/'kvm'/label);table(HERE,'functional-'+label,output)
  (raw/(label+'-functional.json.gz')).write_bytes(gzip.compress(json.dumps(dict(root_jobs=len(output),requests=256*len(output),compatibility_checks=17*len(output),all_correct=1)).encode(),mtime=0))
  state['phase']=label+' actual KVM andIPC/compatibility outputs passed';state_path.write_text(json.dumps(state));print(state['phase'],flush=True)
if __name__=='__main__':main()
