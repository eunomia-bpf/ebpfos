#!/usr/bin/env python3
"""Extract the selected retry reader's real stock loads and native comparisons."""
import argparse,csv,gzip,io,json,re
from pathlib import Path
HERE=Path(__file__).resolve().parent
def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);raw=p.parse_args().raw
 def read(name,root=raw):return gzip.decompress((root/(name+'.gz')).read_bytes()).decode()
 for mode in ('native','compiled'):assert read(mode+'/control.rc').strip()=='0'
 native=list(csv.DictReader(io.StringIO(read('native/cases.csv'))));cases=list(csv.DictReader(io.StringIO(read('compiled/cases.csv'))))
 assert len(native)==160 and len(cases)==320
 assert sum(int(n['original_checked']) for n in native)==100
 assert all(n['result']==n['expected'] and int(n['errors'])==0 and (n['original_checked']=='0' or n['original_result']==n['result']) for n in native)
 assert all(int(v)==0 for c in cases for k,v in c.items() if k.endswith('_errors'))
 for c in cases:
  n=native[int(c['id'])]
  assert all(c[k]==n[k] for k in ('sequence','failures','kind','result','attempts','reads'))
  assert c['result']==c['oracle']
 verdict=list(csv.DictReader(io.StringIO(read('compiled/verdict.csv'))));assert verdict==[{'cases':'320','errors':'0'}]
 rows=[]
 for a in csv.DictReader(io.StringIO(read('compiled/admission.csv'))):
  q=int(a['quantum']);log=read(f'compiled/{q}-verifier.log')
  matches=re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',log)
  work,limit,maximum,total,peak=map(int,matches[-1]);assert limit==1000000
  shape=read(f'shape-{q}.log').splitlines()[-1];slots,record,source_loops,remaining_loops,local_slots,spills=map(int,shape.split(','))
  selected=[c for c in cases if int(c['quantum'])==q]
  independent=int("('sequence_step') is safe for any args" in log)
  if q:assert int(a['rc'])==0 and independent
  else:assert int(a['rc'])!=0 and 'infinite loop detected at insn 61' in log
  rows.append(dict(quantum=q,load_rc=a['rc'],instructions=a['instructions'],jit_bytes=a['jit_bytes'],map_bytes=a['map_bytes'],record_bytes=record,local_slots=local_slots,spills=spills,source_loops=source_loops,remaining_loops=remaining_loops,processed=work,limit=limit,total_states=total,peak_states=peak,max_states_per_insn=maximum,independently_verified_step=independent,independently_verified_group=int(f"('parser_group_{q}') is safe for any args" in log),cases=len(selected),pending=sum(int(c['pending']) for c in selected),calls=sum(int(c['calls']) for c in selected),reads=sum(int(c['reads']) for c in selected),maximum_reads=max([int(c['reads']) for c in selected] or [0]),errors=0,rejection='infinite loop at insn 61' if not q else '',raw=str(raw)))
 attempts=[];prefix=raw.name.rsplit('-',1)[0]
 descriptions={1:'shape-build: missing InlineAsm definition',2:'shape-build: missing InlineAsm definition after selective loop-cut preparation',3:'reader-link: wchar_size module flag mismatch',4:'source observer also instrumented the synthetic record input load; scalar argument rejected',5:'all comparisons pass; source hidden visibility still checks primitive in caller context',6:'primitive visibility corrected; final reported run'}
 for number in range(1,int(raw.name.rsplit('-',1)[1])+1):
  root=raw.parent/f'{prefix}-{number:02d}';failed='';host_rc=0
  for stage in ('shape-build','reader-build','reader-link','shape-0','codegen-0','shape-1','codegen-1','shape-16','codegen-16','native-shape','native-codegen','control-build'):
   if (root/(stage+'.log.gz')).exists():
    code=json.loads(read(stage+'.log',root).splitlines()[0])['rc']
    if code:failed=stage;host_rc=code;break
  def rc(mode):return read(mode+'/control.rc',root).strip() if (root/(mode+'/control.rc.gz')).exists() else ''
  attempts.append(dict(attempt=number,failed_host_stage=failed,host_rc=host_rc,native_rc=rc('native'),compiled_rc=rc('compiled'),reported=int(root==raw),diagnostic=descriptions.get(number,''),raw=str(root)))
 for name,data in [('measurements.csv',rows),('cases.csv',cases),('native.csv',native),('attempts.csv',attempts)]:
  with (HERE/name).open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=data[0].keys(),lineterminator='\n');w.writeheader();w.writerows(data)
  assert (HERE/name).stat().st_size<=1000000
 print('160 native / 320 JIT cases; 100 uninstrumented native originals; zero comparison errors')
if __name__=='__main__':main()
