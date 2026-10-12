#!/usr/bin/env python3
"""Extract verifier costs and complete separate-native read comparisons."""
import argparse,csv,gzip,io,re,struct
from pathlib import Path
HERE=Path(__file__).resolve().parent
def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);raw=p.parse_args().raw
 def data(n,root=raw):return gzip.decompress((root/(n+'.gz')).read_bytes())
 def read(n,root=raw):return data(n,root).decode()
 for mode in ('native','compiled'):assert read(mode+'/control.rc').strip()=='0'
 native=list(csv.DictReader(io.StringIO(read('native/cases.csv'))));cases=list(csv.DictReader(io.StringIO(read('compiled/cases.csv'))))
 assert len(native)==1052 and len(cases)==2104
 assert all(r['result']==r['traced_result']==r['reference'] and r['errors']=='0' for r in native)
 assert all(int(v)==0 for r in cases for k,v in r.items() if k.endswith('_errors'))
 for r in cases:
  n=native[int(r['id'])]
  assert all(r[k]==n[k] for k in ('bytes','needle','result','read_count'))
 oracle=data('native/events.bin');assert data('compiled/events.bin')==oracle+oracle
 offset=0;counts=[]
 for r in native:
  ident,count=struct.unpack_from('<II',oracle,offset);offset+=8;assert ident==int(r['id']) and count==int(r['read_count'])
  events=struct.unpack_from('<'+'I'*count,oracle,offset);offset+=count*4
  assert all(v>>8==i for i,v in enumerate(events));counts.append(count)
 assert offset==len(oracle)
 rows=[]
 for r in csv.DictReader(io.StringIO(read('compiled/admission.csv'))):
  q=int(r['quantum']);log=read(f'compiled/{q}-verifier.log')
  stats=re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',log);assert stats
  work,limit,maximum,total,peak=map(int,stats[-1]);assert limit==1000000
  selected=[c for c in cases if int(c['quantum'])==q]
  rows.append(dict(quantum=q,load_rc=r['rc'],instructions=r['instructions'],jit_bytes=r['jit_bytes'],record_bytes=int(r['record_slots'])*8,processed=work,limit=limit,total_states=total,peak_states=peak,max_states_per_insn=maximum,
   independently_verified_step=int("('strrchr_step') is safe for any args" in log),independently_verified_group=int(f"('parser_group_{q}') is safe for any args" in log),cases=len(selected),pending=sum(int(c['pending']) for c in selected),calls=sum(int(c['calls']) for c in selected),byte_reads=sum(counts[int(c['id'])] for c in selected),maximum_reads=max([int(c['read_count']) for c in selected] or [0]),errors=0,rejection=next((l for l in log.splitlines() if 'infinite loop detected' in l or 'too complex' in l or 'processed 1000001' in l),''),raw=str(raw)))
 attempts=[];prefix=raw.name.rsplit('-',1)[0]
 for number in range(1,int(raw.name.rsplit('-',1)[1])+1):
  root=raw.parent/f'{prefix}-{number:02d}'
  def optional(n):return read(n,root).strip() if (root/(n+'.gz')).exists() else ''
  attempts.append(dict(attempt=number,native_rc=optional('native/control.rc'),compiled_rc=optional('compiled/control.rc'),reported=int(root==raw),diagnostic=optional('failure.log'),raw=str(root)))
 for name,records in [('measurements.csv',rows),('cases.csv',cases),('native.csv',native),('attempts.csv',attempts)]:
  with (HERE/name).open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=records[0].keys(),lineterminator='\n');w.writeheader();w.writerows(records)
  assert (HERE/name).stat().st_size<=1000000
 assert list(csv.DictReader(io.StringIO(read('compiled/verdict.csv'))))==[dict(cases='2104',errors='0')]
 print(f'{len(native)} native / {len(cases)} JIT comparisons; full ordered read streams match; zero errors')
if __name__=='__main__':main()
