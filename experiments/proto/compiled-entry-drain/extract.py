#!/usr/bin/env python3
"""Extract compiled closure/drain observations and separate native comparison."""
import argparse,csv,gzip,io,re
from pathlib import Path
HERE=Path(__file__).resolve().parent
def read(p):return gzip.decompress(p.read_bytes()).decode()
def rows(p):return list(csv.DictReader(io.StringIO(read(p))))
def write(out,name,data):
 with (out/name).open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(data[0]),lineterminator='\n');w.writeheader();w.writerows(data)
def main():
 p=argparse.ArgumentParser();p.add_argument('--run',type=Path,required=True);p.add_argument('--out',type=Path,default=HERE);a=p.parse_args()
 cases=[];stages=[];summary=[];admissions=[];attempts=[];functional={};stage_functional={}
 for mode in ('native','compiled'):
  raw=a.run/mode;records=rows(raw/'cases.csv.gz');observations=rows(raw/'stages.csv.gz')
  assert read(raw/'insmod.rc.gz').strip()==read(raw/'control.rc.gz').strip()=='0'
  verdict=rows(raw/'verdict.csv.gz');assert len(verdict)==1 and all(int(v)==0 for v in verdict[0].values())
  assert len(records)==32 and len(observations)==288
  for policy in ('close_only','drain_before_patch'):
   selected=[r for r in records if r['policy']==policy];assert len(selected)==16
   drained=int(policy=='drain_before_patch');old_a=1-drained
   for trial,r in enumerate(selected):
    assert r['mode']==mode and int(r['trial'])==trial
    expected={'active_at_close':1,'active_before_publication':old_a,'caller_done_before_publication':drained,'old_a_generation':old_a,'old_b_generation':0,'rollback_new_a':old_a,'rollback_new_b':0,'restored_a_generation':0,'restored_b_generation':0,'final_a_generation':1,'final_b_generation':1,'final_new_a':old_a+1,'final_new_b':1,'attempts':51,'denied_closed':48,'denied_contended':0,'admitted':3,'calls':3,'helper_calls':6,'local_errors':0,'close_calls':2,'open_calls':2,'open_errors':0,'gate':0,'timeouts':0,'errors':0}
    for k,v in expected.items():assert int(r[k])==v,(mode,policy,trial,k,r[k],v)
    assert r['second_attach_error']==('-16' if mode=='compiled' else '')
    ss=[s for s in observations if s['policy']==policy and int(s['trial'])==trial]
    definitions=[('closed_with_old_caller',1,1,0,0,0,1,0),('late_before_publication',1,1,16,0,0,1,0),('before_publication',1,old_a,16,drained,0,1,0),('second_attachment_rejected',1,old_a,32,drained,0,1,0),('old_caller_returned',1,0,32,1,old_a,1,0),('rollback_still_closed',1,0,48,1,old_a,1,0),('restored_entry',0,0,48,2,old_a,1,1),('success_before_publication',1,0,48,2,old_a,2,1),('new_entry',0,0,48,3,old_a+1,2,2)]
    assert len(ss)==9
    for s,(phase,closed,active,denied,calls,new_a,closes,opens) in zip(ss,definitions):
     assert s['phase']==phase and s['mode']==mode
     admitted=1 if calls<2 else calls
     values={'closed':closed,'active':active,'attempts':admitted+denied,'denied_closed':denied,'denied_contended':0,'admitted':admitted,'calls':calls,'helper_calls':calls*2,'new_a':new_a,'new_b':int(phase=='new_entry'),'close_calls':closes,'open_calls':opens,'open_errors':0,'local_errors':0,'timeouts':0}
     for k,v in values.items():assert int(s[k])==v,(mode,policy,trial,phase,k,s[k],v)
   summary.append(dict(run=a.run.name,mode=mode,policy=policy,trials=16,entry_attempts=sum(int(r['attempts']) for r in selected),late_attempts_denied=sum(int(r['denied_closed']) for r in selected),completed_calls=sum(int(r['calls']) for r in selected),helper_calls=sum(int(r['helper_calls']) for r in selected),second_attach_ebusy=16 if mode=='compiled' else '',active_at_publication=sum(int(r['active_before_publication']) for r in selected),mixed_old_calls=sum(r['old_a_generation']!=r['old_b_generation'] for r in selected),state_changes_retained_after_rollback=sum(int(r['rollback_new_a'])+int(r['rollback_new_b']) for r in selected),restored_original_calls=16,successful_new_calls=16,final_active=0,denied_contended=0,open_errors=0,local_errors=0,timeouts=0,errors=0))
  cases.extend(dict(run=a.run.name,**r) for r in records);stages.extend(dict(run=a.run.name,**r) for r in observations)
  functional[mode]=[{k:v for k,v in r.items() if k not in ('mode','second_attach_error')} for r in records]
  stage_functional[mode]=[{k:v for k,v in r.items() if k!='mode'} for r in observations]
  attempts.append(dict(run=a.run.name,phase='KVM',mode=mode,rc=0,completed_calls=96,late_attempts_denied=1536,execution_errors=0,reason='completed'))
 assert functional['native']==functional['compiled'] and stage_functional['native']==stage_functional['compiled']
 raw=a.run/'compiled'
 for path in sorted(raw.glob('*-admission.csv.gz')):
  program=path.name.removesuffix('-admission.csv.gz');adm=rows(path);assert len(adm)==1 and adm[0]['error']=='0'
  log=read(raw/(program+'-verifier.log.gz'))
  m=re.search(r'processed (\d+) insns \(limit (\d+)\).*total_states (\d+) peak_states (\d+)',log);assert m and m[2]=='1000000'
  size=rows(raw/(program+'-program.csv.gz'));assert len(size)==1
  admissions.append(dict(run=a.run.name,program=program,error=0,processed=m[1],work_limit=m[2],total_states=m[3],peak_states=m[4],**size[0]))
 assert len(admissions)==97
 for prefix in ('a-','b-','incumbent-'):
  selected=[r for r in admissions if r['program'].startswith(prefix)];assert len(selected)==32
  assert len({tuple(r[k] for k in ('processed','total_states','peak_states','instructions','jit_bytes','functions')) for r in selected})==1
 assert read(raw/'control.log.gz').count('failed to attach to freplace: -EBUSY')==32
 # Retain earlier host-only failures when extracting the original publication run.
 if a.run.name=='proto-compiled-entry-drain-20261011-03':
  for suffix,reason in [('01','GATE_CALL collides with x86 descriptor enumerator'),('02','one GATE_OPEN reference missed by rename')]:
   earlier=a.run.with_name('proto-compiled-entry-drain-20261011-'+suffix)
   assert (earlier/'failure.log.gz').exists() and not (earlier/'native').exists()
   assert '"rc": 2' in read(earlier/'module-build.log.gz')
   attempts.insert(int(suffix)-1,dict(run=earlier.name,phase='module_build',mode='',rc=2,completed_calls=0,late_attempts_denied=0,execution_errors='',reason=reason))
  earlier=a.run.with_name('proto-compiled-entry-drain-20261011-02')
  assert '"rc": 0' in read(earlier/'controller-syntax-repair.log.gz')
  attempts.insert(2,dict(run=earlier.name,phase='controller_syntax',mode='',rc=0,completed_calls=0,late_attempts_denied=0,execution_errors='',reason='format and renamed commands checked before third build'))
 for name,data in [('cases.csv',cases),('stages.csv',stages),('summary.csv',summary),('admission.csv',admissions),('attempts.csv',attempts)]:write(a.out,name,data)
 print('64 cases and 576 stages match; 1536 late entries denied per guest; 97 unchanged-budget admissions.')
if __name__=='__main__':main()
