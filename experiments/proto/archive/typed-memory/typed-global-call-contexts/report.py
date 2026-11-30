#!/usr/bin/env python3
"""Extract only completed KVM observations; compare all result words."""
from pathlib import Path
import csv,gzip,json,re,subprocess
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'tools/jobs/__init__.py').is_file())
R=ROOT/'results/proto-typed-global-contexts-20261014-02'
SELECTED=[('3120','ptrace_may_access'),('4530','cputime_adjust'),('4774','swake_up_one')]
def read(p):return gzip.decompress(p.read_bytes()).decode()
def table(name,rows):
 with (HERE/name).open('w') as f:
  w=csv.DictWriter(f,list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
def main():
 assert read(R/'native/module.rc.gz').strip()=='0'
 native={}
 for line in read(R/'native/records.gz').splitlines():
  if 'RESULT,' not in line:continue
  row=line[line.index('RESULT,'):].split(',');key=(row[1],int(row[2]));assert key not in native;native[key]=row[3:]
 assert len(native)==768
 verdicts=[];pairs=[]
 for id,name in SELECTED:
  for arm in ('map','typed'):
   label=name+'-'+arm;assert read(R/'compiled'/(label+'.rc.gz')).strip()=='0'
   log=read(R/'compiled'/(label+'.verifier.gz'));summary=re.search(r'processed (\d+) insns \(limit (\d+)\)',log);assert summary and summary[2]=='1000000'
   admitted=arm=='typed';assert ('LOAD,'+label+(','+'0'if admitted else ',-13'))in read(R/'compiled'/(label+'.csv.gz'))
   assert ("safe for any args that match its prototype"in log)==admitted
   if not admitted:assert 'type=map_value expected=ptr_, trusted_ptr_, rcu_ptr_'in log
   verdicts.append(dict(function=name,wk_id=id,representation=arm,admitted=int(admitted),processed=summary[1],limit=summary[2],executed=256 if admitted else 0,raw=str(R.relative_to(ROOT)/'compiled'/(label+'.verifier.gz'))))
  lines=[s.split(',')for s in read(R/'compiled'/(name+'-typed.csv.gz')).splitlines()if s.startswith('RESULT,')];assert len(lines)==256
  for row in lines:
   expected=native[(name,int(row[2]))];assert row[3:]==expected
   pairs.append(dict(function=name,case=row[2],matches=1,**{'word'+str(i):v for i,v in enumerate(row[3:])}))
  # The bytecode of each Linux definition is identical in both representations.
  bodies=[]
  for arm in ('map','typed'):
   data=gzip.decompress((R/(id+'-'+arm+'.o.gz')).read_bytes());tmp=R/'work'/('compare-'+id+'-'+arm+'.o');tmp.write_bytes(data)
   text=subprocess.check_output(['llvm-objdump-18','-d',tmp],text=True)
   begin=text.index('<'+name+'>:');body=text[begin:];body=body.split('\n\nDisassembly of section',1)[0]
   # Root is the only function in .text. Normalize printed instruction addresses.
   bodies.append('\n'.join(re.sub(r'^\s*[0-9a-f]+:',':',l)for l in body.splitlines()))
  assert bodies[0]==bodies[1],name
 table('verdicts.csv',verdicts);table('differential.csv',pairs)
 print('3 typed admits, 3 map refusals, 768 exact nine-word matches, 3 unchanged source bodies')
if __name__=='__main__':main()
