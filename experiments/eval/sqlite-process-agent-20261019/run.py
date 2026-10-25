"""Run the frozen task-view deployment through the shared public runtime."""
from pathlib import Path
import argparse,gzip,json,subprocess,sys,time
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT));from runtime.measure.measurement import table
sys.path.insert(0,str(ROOT/'tools/eval/whole_image'));from publication import submit
STATE=ROOT/'.build/wk-whole-kernel/sqlite-process-agent-current.json'
def packed(p,v):p.write_bytes(gzip.compress(json.dumps(v).encode(),mtime=0))
def run(name):
 s=json.loads(STATE.read_text());w=Path(s['build']);raw=Path(s['raw']);pilot=name.startswith('counted');blocks=1 if pilot else 32;future=8 if pilot else 10000;prep=s['prep_ns']if pilot else s['charged_preparation_ns'];units=[s.get('scan_units',8),s.get('lookup_units',100)]
 runraw=raw/name;assert not runraw.exists(),'never repeat an existing arm';planroot=w/(name+'-plan');planroot.mkdir();files=dict(s['files'])
 commands=[dict(op='link',functions=['__x64_sys_mmap'],catalog=s['original'],require_all=True),dict(op='link',functions=['__x64_sys_mmap'],catalog=s['eager'],require_all=True),dict(op='exec',argv=['/ld.so','--library-path','/','/sqlite-app',str(blocks),str(future),str(prep),'counted'if pilot else'priced'],inherit_views=[0,1,2],stdout='/output/workload.stdout'),dict(op='rollback'),dict(op='rollback')]
 path=planroot/'commands.jsonl';path.write_text(''.join(json.dumps(r)+'\n'for r in commands));session=dict(scope='task',catalog=s['original'],commands=str(path))
 if pilot:
  sample=planroot/'sample.json';sample.write_text(json.dumps([dict(function='__x64_sys_mmap',slot=0,result_bits=64,scalar_differential=False)]));files.update({'sample.json':str(sample),'observer.o':s['observer']});session['environment']='RT_LINK_COUNT_PLAN=/sample.json RT_LINK_COUNT_OBJECT=/observer.o'
 checks=[]
 for arm in ['native','compiled']:
  for group in [0,1]:
   checks.extend([dict(arm=arm,file=f'applications-{group}.csv',equals=dict(errors=0,units=units[group],queries=units[group])),dict(arm=arm,file=f'ordinary-{group}.csv',equals=dict(errors=0,units=128,queries=128)),dict(arm=arm,file=f'checks-{group}.csv',equals=dict(errors=0)),dict(arm=arm,file=f'selection-{group}.csv',equals=dict(rc=0))])
  checks.append(dict(arm=arm,file='decision.csv',equals=dict(errors=0,blocks=blocks,future_pairs=future)))
 args=f'{blocks} {future} {prep} '+('counted'if pilot else'priced')
 plan=dict(image=s['image'],controller='controller',manager='manager.o',task_manager='task-manager.o',files=files,sessions=[session],native='/ld.so --library-path / /sqlite-app '+args+' > /output/workload.stdout\n',compare=[dict(native='workload.stdout',compiled='workload.stdout'),dict(native='database-before.sha256',compiled='database-before.sha256'),dict(native='database-after.sha256',compiled='database-after.sha256'),dict(native='database-before.sha256',compiled='database-after.sha256')],table_checks=checks,compare_tables=[dict(file=f'applications-{g}.csv',columns=['block','sequence','group','units','queries','checksum','errors'])for g in [0,1]],memory_mib=4096,timeout_seconds=s.get('guest_wall_timeout_seconds',900),policy_oracle='Separate native Linux executes identical immutable CLI queries andcompatibility checks;MAP_POPULATE changes residency/work andis not resource-equivalent.')
 (planroot/'plan.json').write_text(json.dumps(plan,indent=2));argv=[sys.executable,'tools/rt.py','run','--plan',str(planroot/'plan.json'),'--work',str(w/(name+'-runtime')),'--out',str(runraw),'--guest-jobs','1'];packed(raw/(name+'-start.json.gz'),dict(argv=argv,plan=plan));s.pop('rc',None);s.update(phase='real KVM pair running;verdicts pending',active=name);STATE.write_text(json.dumps(s))
 start=time.monotonic_ns()
 with(w/(name+'-runtime.log')).open('ab')as log:result=subprocess.run(argv,cwd=ROOT,stdout=log,stderr=subprocess.STDOUT)
 packed(raw/(name+'-exit.json.gz'),dict(rc=result.returncode,wall_ns=time.monotonic_ns()-start));s.update(phase='KVM pair returned;readback pending'if result.returncode==0 else'KVM pair failed;no acceptance claim',rc=result.returncode);STATE.write_text(json.dumps(s))
 if result.returncode:raise RuntimeError('shared runtime failed;inspect '+str(w/(name+'-runtime.log')))
 print(name,'complete',flush=True)
def main():
 global HERE,STATE
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('name',choices=['counted','counted-2','counted-3','priced-1','priced-2','priced-3']);p.add_argument('--directory',type=Path,default=HERE);p.add_argument('--state',type=Path,default=STATE);a=p.parse_args();HERE=a.directory.resolve();STATE=a.state.resolve();run(a.name)
if __name__=='__main__':main()
