"""Run immutable packaged-CLI controls and priced deployments through RT."""
from pathlib import Path
import argparse,csv,gzip,io,json,sys,time
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT));from runtime.measure import run_plan
from runtime.measurement import rows,table,table_rows
STATE=ROOT/'.build/wk-whole-kernel/sqlite-cli-current.json'

def check_outputs(root,work):
 jobs=rows(root/'measurement-jobs.csv.gz');assert jobs
 expected={name:(work/(name+'.expected')).read_bytes()for name in ['scan','lookup']}
 for j in jobs:
  selected='lookup'if j['workload']=='sqlite-lookup'else'scan'
  roles=[('',selected)]
  if(root/('job-'+j['job']+'-peer-receipt.csv.gz')).exists():roles.append(('-peer','lookup'))
  for suffix,which in roles:
   actual=gzip.decompress((root/('job-'+j['job']+suffix+'.log.gz')).read_bytes())
   if j['workload']=='ordinary-mmap':
    result=list(csv.DictReader(io.StringIO(actual.decode())));assert len(result)==1
    assert result[0]['calls']=='128'and result[0]['checksum']=='10624'and result[0]['clock']=='CLOCK_MONOTONIC'and int(result[0]['elapsed_ns'])>0
    continue
   assert actual==expected[which],(j['job'],suffix,actual[:400],expected[which][:400])
 return len(jobs)

def main():
 p=argparse.ArgumentParser();p.add_argument('--pilot',action='store_true');p.add_argument('--global-pilot',action='store_true');p.add_argument('--arm',required=True,choices=['native-before','counted','priced','native-after','priced-2','priced-3']);a=p.parse_args()
 state=json.loads(STATE.read_text());raw=Path(state['raw']);work=Path(state['build']);session=json.loads((HERE/'session.json').read_text())
 if a.pilot or a.global_pilot:
  plan=json.loads((work/'plan.json').read_text());plan.update(rounds=1,samples=1,warmups=0);plan.pop('evolution')
  target=work/('global-pilot-plan.json'if a.global_pilot else'pilot-plan.json')
  if not target.exists():target.write_text(json.dumps(plan))
  session['files']['plan.json']=str(target)
  if a.pilot:session['files'].pop('mmap-cost',None)
  out=raw/('global-pilot'if a.global_pilot else'pilot')
 else:
  out=raw/'measurement';known=work/'known-cost.ns'
  if not known.exists():
   assert gzip.decompress((raw/'global-pilot/kvm/counted/controller.rc.gz').read_bytes()).strip()==b'0','actual counted qualification required'
   costs=[]
   for path in [raw/'original-command.json.gz',raw/'original-aa8331-command.json.gz',raw/'sqlite-packages.json.gz',raw/'mmap-cost-build.json.gz',*raw.glob('pilot/*-host.json.gz'),*raw.glob('global-pilot/*-host.json.gz')]:
    row=json.loads(gzip.decompress(path.read_bytes()).split(b'\n',1)[0]);costs.append(dict(stage=str(path.relative_to(raw)),elapsed_ns=int(row['elapsed_ns'])))
   costs.extend(dict(stage=r['stage'],elapsed_ns=int(r['elapsed_ns']))for r in table_rows(HERE,'deployment-preparation'))
   known.write_text(str(sum(r['elapsed_ns']for r in costs))+'\n');table(HERE,'charged-preparation',costs)
  session['files']['known-cost.ns']=str(known)
 begin=time.monotonic_ns()
 try:run_plan(session,HERE,work/'transport',out,a.arm)
 finally:
  (raw/('pilot-'if a.pilot else'global-pilot-'if a.global_pilot else'primary-')/(a.arm+'-wrapper.json.gz')).parent.mkdir(exist_ok=True)
  (raw/('pilot-'if a.pilot else'global-pilot-'if a.global_pilot else'primary-')/(a.arm+'-wrapper.json.gz')).write_bytes(gzip.compress(json.dumps(dict(elapsed_ns=time.monotonic_ns()-begin,clock='CLOCK_MONOTONIC')).encode(),mtime=0))
 n=check_outputs(out/'kvm'/a.arm,work)
 table(HERE,'progress',[dict(stage=('pilot 'if a.pilot else'global-pilot 'if a.global_pilot else'primary ')+a.arm+' completed andall CLI stdout checked',jobs=n,new_linked_names=0)])
 state['phase']=('pilot 'if a.pilot else'global-pilot 'if a.global_pilot else'primary ')+a.arm+' actual KVM/output checks pass';STATE.write_text(json.dumps(state));print(state['phase'],n,flush=True)

if __name__=='__main__':main()
