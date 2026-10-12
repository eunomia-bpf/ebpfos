#!/usr/bin/env python3
"""Extract stock verifier costs and complete native string/table comparisons."""
import argparse,csv,gzip,io,json,re,struct
from pathlib import Path
HERE=Path(__file__).resolve().parent
def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);p.add_argument('--missing-input',type=Path,required=True);args=p.parse_args();raw=args.raw
 def data(n,root=raw):return gzip.decompress((root/(n+'.gz')).read_bytes())
 def read(n,root=raw):return data(n,root).decode()
 for mode in ('native','compiled'):assert read(mode+'/control.rc').strip()=='0'
 native=list(csv.DictReader(io.StringIO(read('native/cases.csv'))));cases=list(csv.DictReader(io.StringIO(read('compiled/cases.csv'))))
 assert len(native)==1910 and len(cases)==3820
 assert all(r['result']==r['traced_result']==r['reference'] and r['errors']=='0' for r in native)
 assert all(int(v)==0 for r in cases for k,v in r.items() if k.endswith('_errors'))
 for r in cases:
  n=native[int(r['id'])];assert all(r[k]==n[k] for k in ('a_bytes','b_bytes','result','read_count'))
 assert list(csv.DictReader(io.StringIO(read('compiled/verdict.csv'))))==[dict(cases='3820',errors='0')]
 oracle=data('native/events.bin');assert data('compiled/events.bin')==oracle+oracle
 offset=0;counts=[];table={}
 for r in native:
  ident,count=struct.unpack_from('<II',oracle,offset);offset+=8;assert ident==int(r['id']) and count==int(r['read_count']) and count%4==0
  events=struct.unpack_from('<'+'I'*count,oracle,offset);offset+=count*4
  assert [v&3 for v in events]==[0,2,1,3]*(count//4)
  for v in events:
   if (v&3)>=2:
    index=v>>10;value=(v>>2)&255;assert index<256
    if index in table:assert table[index]==value
    table[index]=value
  counts.append((count//2,count//2))
 assert offset==len(oracle) and len(table)==256
 rows=[]
 for r in csv.DictReader(io.StringIO(read('compiled/admission.csv'))):
  q=int(r['quantum']);log=read(f'compiled/{q}-verifier.log');stats=re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',log);assert stats
  work,limit,maximum,total,peak=map(int,stats[-1]);assert limit==1000000
  lines=read(f'shape-{q}.log').splitlines();label=lines.index('slots,bytes,source_loops,step_loops,cuts,spill_values');slots,record,loops,remaining,cuts,spills=map(int,lines[label+1].split(','))
  selected=[c for c in cases if int(c['quantum'])==q];independent=int("('strcasecmp_step') is safe for any args" in log)
  if q:assert int(r['rc'])==0 and independent and remaining==0
  else:assert int(r['rc'])!=0
  rows.append(dict(quantum=q,load_rc=r['rc'],instructions=r['instructions'],jit_bytes=r['jit_bytes'],map_bytes=r['map_bytes'],record_bytes=record,source_loops=loops,remaining_loops=remaining,cuts=cuts,spills=spills,processed=work,limit=limit,total_states=total,peak_states=peak,max_states_per_insn=maximum,independently_verified_step=independent,independently_verified_group=int(f"('parser_group_{q}') is safe for any args" in log),cases=len(selected),pending=sum(int(c['pending']) for c in selected),calls=sum(int(c['calls']) for c in selected),string_reads=sum(counts[int(c['id'])][0] for c in selected),table_reads=sum(counts[int(c['id'])][1] for c in selected),maximum_reads=max([int(c['read_count']) for c in selected] or [0]),errors=0,rejection=next((l for l in log.splitlines() if 'infinite loop detected' in l or 'too complex' in l or 'processed 1000001' in l),''),raw=str(raw)))
 missing=json.loads(read('source-extraction.log',args.missing_input).splitlines()[0]);assert missing['rc']!=0 and 'No such file' in read('source-extraction.log',args.missing_input)
 attempts=[dict(attempt=1,source_rc=missing['rc'],native_rc='',compiled_rc='',diagnostic='prepared WK module absent before compilation; no guest ran',raw=str(args.missing_input)),dict(attempt=2,source_rc=0,native_rc=0,compiled_rc=0,diagnostic='durable canonical original selected; first build and separate native/JIT guests pass',raw=str(raw))]
 classification=[dict(byte=index,classification=table[index],uppercase=table[index]&1,folded=index+32 if table[index]&1 else index) for index in range(256)]
 for name,records in [('measurements.csv',rows),('cases.csv',cases),('native.csv',native),('attempts.csv',attempts),('classification.csv',classification)]:
  with (HERE/name).open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=records[0].keys(),lineterminator='\n');w.writeheader();w.writerows(records)
  assert (HERE/name).stat().st_size<=1000000
 print('1910 original/observed native calls and 3820 JIT comparisons; all ordered string/table reads match; zero errors')
if __name__=='__main__':main()
