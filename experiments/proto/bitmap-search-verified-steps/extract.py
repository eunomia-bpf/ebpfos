#!/usr/bin/env python3
"""Extract the real bitmap search's stock loads and separate-native pairs."""
import argparse,csv,gzip,io,json,re
from pathlib import Path
HERE=Path(__file__).resolve().parent
def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);a=p.parse_args();raw=a.raw
 def read(n,root=raw):return gzip.decompress((root/(n+'.gz')).read_bytes()).decode()
 for mode in ('native','compiled'):assert read(mode+'/control.rc').strip()=='0'
 native=list(csv.DictReader(io.StringIO(read('native/cases.csv'))));cases=list(csv.DictReader(io.StringIO(read('compiled/cases.csv'))))
 assert len(native)==1228 and len(cases)==2456
 assert all(int(r['errors'])==0 and r['result']==r['traced_result']==r['reference'] for r in native)
 assert all(int(v)==0 for r in cases for k,v in r.items() if k.endswith('_errors'))
 for r in cases:
  n=native[int(r['id'])];assert r['result']==n['result'] and r['read_count']==n['read_count']
  assert r['bits']==n['bits'] and r['start']==n['start'] and r['words']==n['words']
 rows=[]
 for r in csv.DictReader(io.StringIO(read('compiled/admission.csv'))):
  q=int(r['quantum']);log=read(f'compiled/{q}-verifier.log');stats=re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',log);assert stats
  work,limit,maximum,total,peak=map(int,stats[-1]);assert limit==1000000
  selected=[c for c in cases if int(c['quantum'])==q]
  rows.append(dict(quantum=q,load_rc=r['rc'],instructions=r['instructions'],jit_bytes=r['jit_bytes'],record_bytes=int(r['record_slots'])*8,processed=work,limit=limit,total_states=total,peak_states=peak,max_states_per_insn=maximum,
                   independently_verified_step=int("('bitmap_search_step') is safe for any args" in log),independently_verified_group=int(f"('parser_group_{q}') is safe for any args" in log),cases=len(selected),pending=sum(int(c['pending']) for c in selected),calls=sum(int(c['calls']) for c in selected),word_reads=sum(int(c['read_count']) for c in selected),maximum_reads=max([int(c['read_count']) for c in selected] or [0]),errors=0,rejection='infinite loop at insn 42' if not q else '',raw=str(raw)))
 attempts=[]
 prefix=raw.name.rsplit('-',1)[0]
 for number in range(1,int(raw.name.rsplit('-',1)[1])+1):
  root=raw.parent/f'{prefix}-{number:02d}';native_path=root/'native/control.rc.gz';compiled_path=root/'compiled/control.rc.gz'
  diagnostic=''
  host=root/'shape-0.log.gz'
  if number==1:diagnostic=read('shape-0.log',root).splitlines()[-1]
  elif number in (2,3):
   log=read('compiled/1-verifier.log',root);diagnostic=next(line for line in log.splitlines() if 'invalid mem access' in line)
  elif number==4:diagnostic='native observation clone still inherited source nofree; corrected in final attempt'
  attempts.append(dict(attempt=number,host_shape_rc=json.loads(read('shape-0.log',root).splitlines()[0])['rc'],native_rc=read('native/control.rc',root).strip() if native_path.exists() else '',compiled_rc=read('compiled/control.rc',root).strip() if compiled_path.exists() else '',reported=int(root==raw),diagnostic=diagnostic,raw=str(root)))
 for n,data in [('measurements.csv',rows),('cases.csv',cases),('native.csv',native),('attempts.csv',attempts)]:
  with (HERE/n).open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=data[0].keys());w.writeheader();w.writerows(data)
  assert (HERE/n).stat().st_size<=1000000
 print('1228 native cases / 2456 JIT completions match results and word-read order; zero errors')
if __name__=='__main__':main()
