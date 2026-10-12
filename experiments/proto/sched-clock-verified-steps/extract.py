#!/usr/bin/env python3
"""Extract one saved-counter loop, including complete GS-field read streams."""
import argparse,csv,gzip,io,json,re,struct
from pathlib import Path
HERE=Path(__file__).resolve().parent
def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);p.add_argument('--attempt',type=Path,action='append',default=[]);a=p.parse_args();raw=a.raw
 def read(n,r=raw):return gzip.decompress((r/(n+'.gz')).read_bytes()).decode()
 for mode in ('native','compiled'):assert read(mode+'/control.rc').strip()=='0'
 native=list(csv.DictReader(io.StringIO(read('native/cases.csv'))));cases=list(csv.DictReader(io.StringIO(read('compiled/cases.csv'))));assert len(native)==1652 and len(cases)==3304
 assert all(n['result']==n['expected'] and n['errors']=='0' and n['input_errors']=='0' and n['bracket_errors']=='0' for n in native)
 assert all(int(v)==0 for c in cases for k,v in c.items() if k.endswith('_errors'))
 assert list(csv.DictReader(io.StringIO(read('compiled/verdict.csv'))))==[dict(cases='3304',errors='0')]
 mask64=(1<<64)-1;data=gzip.decompress((raw/'native/oracle.bin.gz').read_bytes());offset=0;traces=[]
 for n in native:
  ident,result,tsc,reads,attempts=struct.unpack_from('<5Q',data,offset);offset+=40;area=struct.unpack_from('<8Q',data,offset);offset+=64;control=struct.unpack_from('<16Q',data,offset);offset+=128
  assert ident==int(n['id']) and result==int(n['result']) and tsc==int(n['counter']) and reads==int(n['reads']) and attempts==int(n['attempts'])
  trace=[struct.unpack_from('<3Q',data,offset+24*i) for i in range(reads)];offset+=reads*24;traces.append(trace)
  key=int(n['key']);retries=int(n['retries']);delta=int(n['delta']);sequence=int(n['sequence']);mult=int(n['mult']);shift=int(n['shift']);base=int(n['offset']);assert trace[0]==(64,516,key&0xffffffff)
  if key>0:
   assert trace[1]==(128,1032,tsc) and reads==2+5*(retries+1) and attempts==retries+1 and control[7]==1 and control[10]==retries
   for i in range(retries+1):
    seq=(sequence+delta*i)&0xffffffff;bank=seq&1;m=(mult+i*(bank+1)+(0x80000000 if bank else 0))&0xffffffff;s=(shift+bank)&127;o=(base+i*0x1234567+bank*0x1122334455667788)&mask64;end=(seq+(delta if i<retries else 0))&0xffffffff
    assert trace[2+i*5:2+(i+1)*5]==[(32,260,seq),(bank*16+8,264,o),(bank*16,260,m),(bank*16+4,260,s),(32,260,end)]
   answer=(((tsc*m)>>s)+o)&mask64;assert answer==result
   lo=((int(n['before_counter'])*m)>>s)+o;hi=((int(n['after_counter'])*m)>>s)+o;assert hi>=lo and ((int(n['fresh_original'])-lo)&mask64)<=hi-lo
  else:
   assert trace==[(64,516,key&0xffffffff),(72,8,int(n['jiffies']))] and attempts==0 and control[7]==0 and tsc==0
   assert result==(int(n['jiffies'])*4000000-17179569184000000)&mask64 and n['fresh_original']==n['result']
 assert offset==len(data)
 data=gzip.decompress((raw/'compiled/events.bin.gz').read_bytes());offset=0
 for c in cases:
  ident,result,reads,tsc=struct.unpack_from('<4Q',data,offset);offset+=32;trace=[struct.unpack_from('<3Q',data,offset+24*i) for i in range(reads)];offset+=reads*24;n=native[ident]
  assert all(c[k]==n[k] for k in ('id','key','sequence','mult','shift','offset','retries','delta','jiffies','counter','result','attempts','reads','tsc_reads','generations')) and c['oracle']==n['result']
  assert ident==int(c['id']) and result==int(c['result']) and tsc==int(c['counter']) and trace==traces[ident]
  assert int(c['pending'])==int(c['retries'])//int(c['quantum']) and int(c['calls'])==int(c['pending'])+3
 assert offset==len(data)
 rows=[];instructions=[];layout=[]
 for v in csv.DictReader(io.StringIO(read('compiled/admission.csv'))):
  q=int(v['quantum']);log=read(f'compiled/{q}-verifier.log');stats=re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',log);assert stats
  work,limit,maximum,total,peak=map(int,stats[-1]);assert limit==1000000;lines=read(f'shape-{q}.log').splitlines();i=lines.index('slots,bytes,source_loops,step_loops,cuts,spill_values');slots,record,loops,remaining,cuts,spills=map(int,lines[i+1].split(','));independent=int("('clock_step') is safe for any args" in log)
  if q:assert int(v['rc'])==0 and independent and remaining==0
  else:assert int(v['rc'])!=0
  selected=[c for c in cases if int(c['quantum'])==q]
  rows.append(dict(quantum=q,load_rc=v['rc'],instructions=v['instructions'],jit_bytes=v['jit_bytes'],map_bytes=v['map_bytes'],record_bytes=record,source_loops=loops,remaining_loops=remaining,cuts=cuts,spills=spills,processed=work,limit=limit,total_states=total,peak_states=peak,max_states_per_insn=maximum,independently_verified_step=independent,independently_verified_group=int(f"('parser_group_{q}') is safe for any args" in log),cases=len(selected),tsc_cases=sum(int(c['key'])>0 for c in selected),jiffies_cases=sum(int(c['key'])<=0 for c in selected),reads=sum(int(c['reads']) for c in selected),counter_reads=sum(int(c['tsc_reads']) for c in selected),gs_reads=sum(int(c['attempts'])*5 for c in selected),pending=sum(int(c['pending']) for c in selected),calls=sum(int(c['calls']) for c in selected),same_parity_retry_cases=sum(int(c['delta'])==2 and int(c['retries'])>0 for c in selected),maximum_retries=max([int(c['retries']) for c in selected] or [0]),fresh_original_different=sum(int(native[int(c['id'])]['fresh_diff']) for c in selected),errors=0,rejection=next((l for l in log.splitlines() if 'infinite loop detected' in l or 'too complex' in l),''),raw=str(raw)))
  if not instructions:
   instructions=[dict(instruction=r[0],operand_bits=r[1],segment=r[2],count=r[3]) for r in csv.reader(lines) if len(r)==4 and r[0] in ('RDTSC','MOV32rm','MOV64rm')]
   layout=[dict(field=r[0],offset=r[1],bytes=r[2]) for r in csv.reader(lines) if len(r)==3 and r[0] in ('cyc2ns','data0','data1','sequence')]
 attempts=[]
 for r in [*a.attempt,raw]:
  failed=(r/'failure.log.gz').exists();build=(r/'control-build.log.gz').exists();diagnostic=next((s for s in reversed(read('failure.log',r).splitlines()) if s),'') if failed else 'native result and separate stock-JIT guest pass'
  stage='';stage_rc=''
  if failed and not build and (r/'shape-0.log.gz').exists():stage='shape-0';stage_rc=json.loads(read('shape-0.log',r).splitlines()[0])['rc'];diagnostic='dead per-CPU address GEPs retain unresolved source global; no BPF object or guest'
  if failed and (r/'compiled/admission.csv.gz').exists():
   load=list(csv.DictReader(io.StringIO(read('compiled/admission.csv',r))))[-1];stage_rc=load['rc']
   if stage_rc=='-4005':stage='libbpf-relocation';diagnostic='cloned native .noinstr.text is not a BPF subprogram section; no verifier analysis'
   else:stage='verifier';diagnostic='diagnostic GS-field reader loses index range after combined range/alignment test'
  attempts.append(dict(attempt=len(attempts)+1,failed_stage=stage,stage_rc=stage_rc,controller_build_rc=json.loads(read('control-build.log',r).splitlines()[0])['rc'] if build else '',native_rc=read('native/control.rc',r).strip() if (r/'native/control.rc.gz').exists() else '',native_reused=int((r/'native-reuse.json.gz').exists()),compiled_rc=read('compiled/control.rc',r).strip() if (r/'compiled/control.rc.gz').exists() else '',diagnostic=diagnostic,raw=str(r)))
 gs=list(csv.DictReader(io.StringIO(read('native/gs.csv'))));assert int(gs[0]['area_address'])-int(gs[0]['origin_address'])==int(gs[0]['gs_delta'])
 for name,values in [('measurements.csv',rows),('cases.csv',cases),('native.csv',native),('instructions.csv',instructions),('layout.csv',layout),('gs.csv',gs),('attempts.csv',attempts)]:
  with (HERE/name).open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=values[0].keys(),lineterminator='\n');w.writeheader();w.writerows(values)
  assert (HERE/name).stat().st_size<=1000000
 print('1,652 native cases; 3,304 JIT completions; all source events, saved counters, selected fields and wide conversion results match')
if __name__=='__main__':main()
