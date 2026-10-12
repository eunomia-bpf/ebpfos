#!/usr/bin/env python3
"""Compare complete sample/read streams; extract one retry measurement."""
import argparse,csv,gzip,io,json,re,struct
from pathlib import Path
HERE=Path(__file__).resolve().parent
def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);p.add_argument('--attempt',type=Path,action='append',default=[]);a=p.parse_args();raw=a.raw
 def read(n,r=raw):return gzip.decompress((r/(n+'.gz')).read_bytes()).decode()
 for mode in ('native','compiled'):assert read(mode+'/control.rc').strip()=='0'
 native=list(csv.DictReader(io.StringIO(read('native/cases.csv'))));cases=list(csv.DictReader(io.StringIO(read('compiled/cases.csv'))))
 assert len(native)==974 and len(cases)==1948
 assert all(n['result']==n['replayed']==n['expected'] and n['errors']=='0' and n['input_errors']=='0' for n in native)
 assert all(int(v)==0 for c in cases for k,v in c.items() if k.endswith('_errors'))
 assert list(csv.DictReader(io.StringIO(read('compiled/verdict.csv'))))==[dict(cases='1948',errors='0')]
 def retry(x,y,z):
  x&=0xffffff;y&=0xffffff;z&=0xffffff
  return (x>y and x<z) or (y>z and y<x) or (z>x and z<y)
 data=gzip.decompress((raw/'native/oracle.bin.gz').read_bytes());offset=0;traces=[];samples=[]
 for n in native:
  ident,hardware,port,result,baseline,count,reads,retries=struct.unpack_from('<8Q',data,offset);offset+=64
  assert ident==int(n['id']) and hardware==int(n['kind']=='hardware') and port==int(n['port_word']) and result==int(n['result']) and baseline==int(n['baseline']) and count==int(n['samples']) and reads==int(n['reads']) and retries==int(n['retries'])
  values=list(struct.unpack_from('<'+str(count)+'Q',data,offset));offset+=count*8;trace=[struct.unpack_from('<4Q',data,offset+32*i) for i in range(reads)];offset+=reads*32
  assert count%3==0 and reads==count*2 and retries==count//3-1
  for i in range(count):assert trace[i*2:i*2+2]==[(0,i%3,4,port&0xffffffff),(1,i%3,port&0xffff,values[i])]
  assert all(retry(*values[i:i+3]) for i in range(0,count-3,3)) and not retry(*values[-3:]) and result==values[-2]&0xffffff
  samples.append(values);traces.append(trace)
 assert offset==len(data)
 data=gzip.decompress((raw/'compiled/events.bin.gz').read_bytes());offset=0
 for c in cases:
  ident,result,count,reads=struct.unpack_from('<4Q',data,offset);offset+=32;n=native[ident]
  assert all(c[k]==n[k] for k in ('id','kind','port_word','result','samples','reads','retries')) and c['oracle']==n['result']
  assert ident==int(c['id']) and result==int(c['result']) and count==int(c['samples']) and reads==int(c['reads'])
  trace=[struct.unpack_from('<4Q',data,offset+32*i) for i in range(reads)];offset+=reads*32;assert trace==traces[ident]
  assert int(c['pending'])==int(c['retries'])//int(c['quantum'])
 assert offset==len(data)
 rows=[];sites=[]
 for v in csv.DictReader(io.StringIO(read('compiled/admission.csv'))):
  q=int(v['quantum']);log=read(f'compiled/{q}-verifier.log');stats=re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',log);assert stats
  work,limit,maximum,total,peak=map(int,stats[-1]);assert limit==1000000
  lines=read(f'shape-{q}.log').splitlines();i=lines.index('slots,bytes,source_loops,step_loops,cuts,spill_values');slots,record,loops,remaining,cuts,spills=map(int,lines[i+1].split(','))
  selected=[c for c in cases if int(c['quantum'])==q];independent=int("('pm_step') is safe for any args" in log)
  if q:assert int(v['rc'])==0 and remaining==0
  else:assert int(v['rc'])!=0
  for kind in ('hardware','scripted') if q else ('none',):
   cohort=[c for c in selected if c['kind']==kind]
   rows.append(dict(quantum=q,kind=kind,load_rc=v['rc'],instructions=v['instructions'],jit_bytes=v['jit_bytes'],map_bytes=v['map_bytes'],record_bytes=record,source_loops=loops,remaining_loops=remaining,cuts=cuts,spills=spills,processed=work,limit=limit,total_states=total,peak_states=peak,max_states_per_insn=maximum,independently_verified_step=independent,independently_verified_group=int(f"('parser_group_{q}') is safe for any args" in log),cases=len(cohort),port_reads=sum(int(c['samples']) for c in cohort),global_reads=sum(int(c['samples']) for c in cohort),pending=sum(int(c['pending']) for c in cohort),calls=sum(int(c['calls']) for c in cohort),maximum_retries=max([int(c['retries']) for c in cohort] or [0]),errors=0,rejection=next((l for l in log.splitlines() if 'infinite loop detected' in l or 'too complex' in l),''),raw=str(raw)))
  this=[dict(port_site=r[0],opcode=r[1],uses=r[2],defines=r[3]) for r in csv.reader(lines) if len(r)==4 and r[1]=='IN32rr'];assert len(this)==3
  if sites:assert sites==this
  sites=this
 attempts=[]
 for r in [*a.attempt,raw]:
  failed=(r/'failure.log.gz').exists();build=(r/'control-build.log.gz').exists();native_rc=read('native/control.rc',r).strip() if (r/'native/control.rc.gz').exists() else '';compiled_rc=read('compiled/control.rc',r).strip() if (r/'compiled/control.rc.gz').exists() else ''
  diagnostic=next((s for s in reversed(read('failure.log',r).splitlines()) if s),'') if failed else 'selected build and separate native/JIT guests complete'
  if failed and build and 'redefinition' in read('control-build.log',r) and 'misleading indentation' in read('control-build.log',r):diagnostic='controller port variable defined twice and loop indentation rejected; no guest ran'
  if not failed and "('pm_step') is safe for any args" not in read('compiled/1-verifier.log',r):diagnostic='separate native/JIT guests pass; hidden step is checked in caller context'
  attempts.append(dict(attempt=len(attempts)+1,controller_build_rc=json.loads(read('control-build.log',r).splitlines()[0])['rc'] if build else '',native_rc=native_rc,compiled_rc=compiled_rc,diagnostic=diagnostic,raw=str(r)))
 hardware=list(csv.DictReader(io.StringIO(read('native/hardware.csv'))))
 for name,values in [('measurements.csv',rows),('cases.csv',cases),('native.csv',native),('port-sites.csv',sites),('hardware.csv',hardware),('attempts.csv',attempts)]:
  with (HERE/name).open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=values[0].keys(),lineterminator='\n');w.writeheader();w.writerows(values)
  assert (HERE/name).stat().st_size<=1000000
 print('974 native cases; 1,948 JIT completions; all complete global/port sample streams and source retry decisions match')
if __name__=='__main__':main()
