#!/usr/bin/env python3
"""Extract one two-key mount walk and compare allocation-relative reads."""
import argparse,csv,gzip,io,json,re,struct
from pathlib import Path
HERE=Path(__file__).resolve().parent
def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);p.add_argument('--failed-build',type=Path,required=True);args=p.parse_args();raw=args.raw
 def read(n,root=raw):return gzip.decompress((root/(n+'.gz')).read_bytes()).decode()
 for mode in ('native','compiled'):assert read(mode+'/control.rc').strip()=='0'
 native=list(csv.DictReader(io.StringIO(read('native/cases.csv'))));cases=list(csv.DictReader(io.StringIO(read('compiled/cases.csv'))))
 assert len(native)==380 and len(cases)==760
 assert all(n['result']==n['traced_result']==n['expected'] and n['errors']=='0' and n['input_errors']=='0' for n in native)
 assert all(int(v)==0 for n in cases for k,v in n.items() if k.endswith('_errors'))
 for c in cases:
  n=native[int(c['id'])];assert all(c[k]==n[k] for k in ('bits','nodes','mode','low','pattern','result','reads','point_reads'));assert c['native_bucket']==n['bucket']
 assert list(csv.DictReader(io.StringIO(read('compiled/verdict.csv'))))==[dict(cases='760',errors='0')]
 def events(path,rows):
  data=gzip.decompress(path.read_bytes());offset=0;out=[]
  for r in rows:
   ident,result,count,bucket=struct.unpack_from('<QQQQ',data,offset);offset+=32
   assert ident==int(r['id']) and result==int(r['result']) and count==int(r['reads']) and bucket==int(r['bucket'])
   trace=[struct.unpack_from('<QQQQ',data,offset+32*i) for i in range(count)];offset+=count*32;out.append(trace)
  assert offset==len(data);return out
 oracle=events(raw/'native/oracle.bin.gz',native);actual=events(raw/'compiled/events.bin.gz',cases);counts=[]
 for n,trace in zip(native,oracle):
  assert trace[:3]==[(0,4,int(n['bits']),0),(16,264,64,0),(8,4,(1<<int(n['bits']))-1,0)]
  heads=[v for v in trace if 64<=v[0]<320];assert len(heads)==1 and heads[0][0]==64+int(n['bucket'])*8 and heads[0][1]==776
  counts.append(dict(parent_reads=sum(v[0]>=528384 and (v[0]-528384)%320==16 for v in trace),point_reads=sum(v[0]>=528384 and (v[0]-528384)%320==24 for v in trace),next_reads=sum(v[0]>=528384 and (v[0]-528384)%320==0 for v in trace),volatile_reads=sum(bool(v[1]&512) for v in trace)))
 for c,trace in zip(cases,actual):
  ref=oracle[int(c['id'])];assert len(trace)==len(ref)
  for a,b in zip(trace,ref):
   if 64<=a[0]<320 or 64<=b[0]<320:
    assert a[0]==64+int(c['bucket'])*8 and b[0]==64+int(c['native_bucket'])*8
    assert a[1:]==b[1:]
   else:assert a==b
 rows=[]
 for a in csv.DictReader(io.StringIO(read('compiled/admission.csv'))):
  q=int(a['quantum']);log=read(f'compiled/{q}-verifier.log');stats=re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',log);assert stats
  work,limit,maximum,total,peak=map(int,stats[-1]);assert limit==1000000
  lines=read(f'shape-{q}.log').splitlines();i=lines.index('slots,bytes,source_loops,step_loops,cuts,spill_values');slots,record,loops,remaining,cuts,spills=map(int,lines[i+1].split(','))
  selected=[c for c in cases if int(c['quantum'])==q];independent=int("('mount_step') is safe for any args" in log)
  if q:assert int(a['rc'])==0 and independent and remaining==0
  else:assert int(a['rc'])!=0
  rows.append(dict(quantum=q,load_rc=a['rc'],instructions=a['instructions'],jit_bytes=a['jit_bytes'],map_bytes=a['map_bytes'],record_bytes=record,source_loops=loops,remaining_loops=remaining,cuts=cuts,spills=spills,processed=work,limit=limit,total_states=total,peak_states=peak,max_states_per_insn=maximum,independently_verified_step=independent,independently_verified_group=int(f"('parser_group_{q}') is safe for any args" in log),cases=len(selected),reads=sum(int(c['reads']) for c in selected),pending=sum(int(c['pending']) for c in selected),calls=sum(int(c['calls']) for c in selected),different_bucket_cases=sum(c['bucket']!=c['native_bucket'] for c in selected),parent_reads=sum(counts[int(c['id'])]['parent_reads'] for c in selected),point_reads=sum(counts[int(c['id'])]['point_reads'] for c in selected),next_reads=sum(counts[int(c['id'])]['next_reads'] for c in selected),volatile_reads=sum(counts[int(c['id'])]['volatile_reads'] for c in selected),global_reads=len(selected)*3,maximum_reads=max([int(c['reads']) for c in selected] or [0]),errors=0,rejection=next((l for l in log.splitlines() if 'infinite loop detected' in l or 'too complex' in l),''),raw=str(raw)))
 failed=json.loads(read('control-build.log',args.failed_build).splitlines()[0]);assert failed['rc']==1 and "'cases.h' file not found" in read('control-build.log',args.failed_build)
 attempts=[dict(attempt=1,controller_build_rc=1,native_rc='',compiled_rc='',diagnostic='frozen controller omitted cases.h; objects emitted but no guest ran',raw=str(args.failed_build)),dict(attempt=2,controller_build_rc=0,native_rc=0,compiled_rc=0,diagnostic='complete local include snapshot; separate native/JIT guests pass',raw=str(raw))]
 layout=[dict(field=v[0],offset=v[1],bytes=v[2]) for v in csv.reader(read('shape-1.log').splitlines()) if len(v)==3 and v[0] in ('mount','mnt_hash','mnt_parent','mnt_mountpoint','mnt')]
 for name,data in [('measurements.csv',rows),('cases.csv',cases),('native.csv',native),('attempts.csv',attempts),('layout.csv',layout)]:
  with (HERE/name).open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=data[0].keys(),lineterminator='\n');w.writeheader();w.writerows(data)
  assert (HERE/name).stat().st_size<=1000000
 print('380 native original/observed calls; 760 JIT completions; exact per-allocation hash selection and relative reads match')
if __name__=='__main__':main()
