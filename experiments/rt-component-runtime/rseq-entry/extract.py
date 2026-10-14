#!/usr/bin/env python3
"""Extract the real-entry differential; unavailable native-body counts stay absent."""
import argparse,csv,gzip,json,re
from pathlib import Path

def read(run,name):return gzip.decompress((run/(name+'.gz')).read_bytes()).decode()
def rows(run,name):return list(csv.DictReader(read(run,name).splitlines()))
def main():
 p=argparse.ArgumentParser();p.add_argument('--run',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out;checks=[]
 def check(name,ok):checks.append(dict(check=name,pass_=int(bool(ok))));assert ok,name
 tables={}
 for mode in ('native','compiled'):
  for name in ('phases','operations','program','verdict','cases'):
   tables.setdefault(name,[]).extend(dict(r,implementation=mode) for r in rows(a.run/mode,name+'.csv'))
  check(mode+' control exit',read(a.run/mode,'control.rc').strip()=='0')
  check(mode+' verdict',int(rows(a.run/mode,'verdict.csv')[0]['failures'])==0)
  logs=read(a.run/mode,'component-verifier.log')
  check(mode+' original independently checked',"Validating __x64_sys_rseq()" in logs and "is safe for any args that match its prototype" in logs)
  check(mode+' unchanged verifier budget','limit 1000000' in logs)
  operations={r['name']:int(r['result']) for r in rows(a.run/mode,'operations.csv')}
  check(mode+' missing attachment refuses',operations['missing-attachment']==-22)
  check(mode+' wrong BTF kind refuses',operations['wrong-btf-kind']==-22)
  check(mode+' attached load',operations['load-attached']>=0)
  check(mode+' owned close',operations['close-program']==0)
  phases={r['phase']:r for r in rows(a.run/mode,'phases.csv')}
  check(mode+' BusyBox reached entry',int(phases['installed']['exits'])>64)
  check(mode+' all returns match',all(int(r['bad_returns'])==0 and int(r['compiled_bad'])==0 for r in phases.values()))
  check(mode+' component active only while registered',all(int(r['compiled_calls'])==(int(r['exits']) if mode=='compiled' and r['phase']=='installed' else 0) for r in phases.values()))
 check('explicit source results match',read(a.run/'native','cases.csv')==read(a.run/'compiled','cases.csv'))
 check('BusyBox output matches',read(a.run/'native','busybox.stdout')==read(a.run/'compiled','busybox.stdout'))
 check('whole source return domain nonzero',rows(a.run,'source-returns.csv')==[dict(kind='return',value='-38')])
 controls=json.loads(read(a.run,'host-unused-imports.json'));check('unused import controls',controls['failures']==0 and len(controls['checks'])==5)
 check('return controls',len(json.loads(read(a.run,'return-controls.json')))==5)
 for name,data in tables.items():
  target=out/(name+'.csv')
  with target.open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=list(data[0]),lineterminator='\n');w.writeheader();w.writerows(data)
  assert target.stat().st_size<=1_000_000
 with (out/'checks.csv').open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=['check','pass_'],lineterminator='\n');w.writeheader();w.writerows(checks)
 print(json.dumps(dict(checks=len(checks),failures=0)))
if __name__=='__main__':main()
