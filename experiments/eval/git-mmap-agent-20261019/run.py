"""Count the real entry before three fixed Git application prices."""
from pathlib import Path
import gzip,hashlib,importlib.util,json,sys,time
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
STATE=ROOT/'.build/wk-whole-kernel/git-mmap-agent-current.json'
sys.path[:0]=[str(ROOT),str(ROOT/'tools/eval/whole_image')]
from runtime.measure.measure import run_plan
from runtime.measure.measurement import rows,table
from publication import submit

def check_outputs(parent,arm):
 s=json.loads(STATE.read_text());boot=parent/'kvm'/arm;checked=[]
 for job in rows(boot/'measurement-jobs.csv.gz'):
  for role,suffix in [('selected','.log.gz'),('native-peer','-peer.log.gz')]:
   payload=gzip.decompress((boot/('job-'+job['job']+suffix)).read_bytes())
   if job['workload']in ['git-grep','git-trace']:
    assert hashlib.sha256(payload).hexdigest()==s['expected_output_sha256'],(arm,job,role,payload[:400])
    checked.append(dict(boot=arm,job=job['job'],workload=job['workload'],variant=job['variant'],role=role,files=128,matching_lines=8192,output_match=True))
   else:
    fields=payload.decode().split();assert len(fields)==5 and fields[:2]==['MAPPING','256']and fields[3]==str(256*16*65),(job,payload)
    expected=16 if role=='selected'and job['variant']=='proposal'and job['linked']=='1'else 0
    assert int(fields[4])==expected,(arm,job,role,fields)
 return checked

def main():
 s=json.loads(STATE.read_text());assert s.get('rc')==0
 work,raw=Path(s['build']),Path(s['raw']);plan=json.loads((HERE/'plan.json').read_text());session=json.loads((HERE/'session.json').read_text())
 if not(raw/'preflight').exists():
  pilot=json.loads(json.dumps(plan));pilot.update(rounds=1,samples=1);pilot['evolution']['future_jobs']=8
  git=pilot['workloads'][0]['argv'];pilot['workloads'].append(dict(name='git-trace',argv=['/ld.so','--library-path','/','/strace','-f','-e','trace=mmap','-o','@OUTPUT@',*git]))
  pp=work/'pilot-plan.json';pp.write_text(json.dumps(pilot));counted=json.loads(json.dumps(session));counted['files']['plan.json']=str(pp)
  s.update(phase='real counted Git preflight running',actual_KVM_boots=1);STATE.write_text(json.dumps(s));begin=time.monotonic_ns()
  run_plan(counted,ROOT,work/'pilot-runs',raw/'preflight','counted');check_outputs(raw/'preflight','counted')
  measured=int(rows(raw/'preflight/kvm/counted/measurement-summary.csv.gz')[0]['round_ns']);known=s['preparation_ns']+measured
  (work/'known-cost.ns').write_text(str(known));table(HERE,'charged-preparation',[dict(whole_current_host_preparation_ns=s['preparation_ns'],counted_guest_round_ns=measured,charged_known_ns=known,counted_host_wall_ns=time.monotonic_ns()-begin,clock='CLOCK_MONOTONIC',scope='allcurrentauthoring/setup failures fromfirststate+guestqualification;outerboot/export andhistorical construction separate/unamortized')])
 else:assert gzip.decompress((raw/'preflight/kvm/counted/controller.rc.gz').read_bytes()).strip()==b'0'
 spec=importlib.util.spec_from_file_location('git_policy_readback',HERE/'report.py');reader=importlib.util.module_from_spec(spec);spec.loader.exec_module(reader)
 reader.readback(raw,HERE,check_outputs)
 if sys.argv[1:]==['--preflight']:return
 for arm in ['native-before','priced','native-after','priced-2','priced-3']:
  boot=raw/'main/kvm'/arm
  if boot.exists():assert gzip.decompress((boot/'controller.rc.gz').read_bytes()).strip()==b'0'
  else:
   s.update(phase='real Git KVM running: '+arm);STATE.write_text(json.dumps(s));run_plan(session,ROOT,work/'main-runs',raw/'main',arm)
  check_outputs(raw/'main',arm);reader.readback(raw,HERE,check_outputs)
 s.update(phase='complete:3Git prices,2native shams;decisions retained',rc=0,actual_KVM_boots=6);STATE.write_text(json.dumps(s))

if __name__=='__main__':
 try:main()
 except Exception as error:
  s=json.loads(STATE.read_text());s.update(phase='actual Git attempt stopped;retained',rc=1,error=repr(error));STATE.write_text(json.dumps(s));raw=Path(s['raw']);destination=raw/'run-failure.json.gz';attempt=1
  while destination.exists():attempt+=1;destination=raw/('run-failure-'+str(attempt)+'.json.gz')
  destination.write_bytes(gzip.compress(json.dumps(s).encode(),mtime=0))
  with(HERE/'analysis.md').open('a')as f:f.write('\nActual attempt stop: `'+repr(error).replace('`','')+'`. No failed/unexecuted suffix result credited.\n')
  table(HERE,'progress',[dict(stage=s['phase'],actual_KVM_boots=s.get('actual_KVM_boots',0),error=repr(error),new_linked_names=0)])
  submit(ROOT,[p for p in HERE.rglob('*')if p.is_file()and p.suffix in {'.py','.cpp','.c','.json','.csv','.md'}]);raise
