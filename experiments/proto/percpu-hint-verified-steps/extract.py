#!/usr/bin/env python3
"""Extract one allocator metadata scan's stock loads and native comparisons."""
import argparse,csv,gzip,io,json,re,struct
from pathlib import Path
HERE=Path(__file__).resolve().parent
def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);p.add_argument('--failed-build',type=Path,required=True);p.add_argument('--failed-load',type=Path,required=True);p.add_argument('--failed-writer',type=Path,required=True);args=p.parse_args();raw=args.raw
 def read(name):return gzip.decompress((raw/(name+'.gz')).read_bytes()).decode()
 for mode in ('native','compiled'):assert read(mode+'/control.rc').strip()=='0'
 native=list(csv.DictReader(io.StringIO(read('native/cases.csv'))));cases=list(csv.DictReader(io.StringIO(read('compiled/cases.csv'))))
 assert len(native)==480 and len(cases)==960
 assert all(n['original_errors']=='0' and n['model_errors']=='0' and n['faults']=='0' for n in native)
 assert all(int(v)==0 for c in cases for k,v in c.items() if k.endswith('_errors') or k=='faults')
 for c in cases:
  n=native[int(c['id'])];assert all(c[k]==n[k] for k in ('blocks','pattern','mode','events','reads','writes','contig_start','contig_size'))
 assert list(csv.DictReader(io.StringIO(read('compiled/verdict.csv'))))==[dict(cases='960',errors='0')]
 data=gzip.decompress((raw/'native/oracle.bin.gz').read_bytes());pos=0
 for n in native:
  count=struct.unpack_from('<Q',data,pos)[0];pos+=8;assert count==int(n['events'])
  final=data[pos:pos+32768];assert len(final)==32768;pos+=32768
  events=[struct.unpack_from('<QQQ',data,pos+24*i) for i in range(count)];pos+=count*24
  assert sum(bool(flags&256) for _,flags,_ in events)==int(n['writes'])
  assert all(width in (4,8) for _,flags,_ in events for width in [(flags&255)>>1])
  assert all(20<=offset<52 and flags==264 for offset,flags,_ in events if flags&256)
 assert pos==len(data)
 rows=[]
 for a in csv.DictReader(io.StringIO(read('compiled/admission.csv'))):
  q=int(a['quantum']);log=read(f'compiled/{q}-verifier.log');matches=re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',log)
  work,limit,maximum,total,peak=map(int,matches[-1]);assert limit==1000000
  lines=read(f'shape-{q}.log').splitlines();label=lines.index('slots,bytes,source_loops,step_loops,cuts,spill_values');slots,record,source_loops,remaining_loops,cuts,spills=map(int,lines[label+1].split(','))
  selected=[c for c in cases if int(c['quantum'])==q];independent=int("('hint_step') is safe for any args" in log)
  if q:assert int(a['rc'])==0 and independent and remaining_loops==0
  else:assert int(a['rc'])!=0
  rows.append(dict(quantum=q,load_rc=a['rc'],instructions=a['instructions'],jit_bytes=a['jit_bytes'],map_bytes=a['map_bytes'],record_bytes=int(a['record_slots'])*8,spills=spills,source_loops=source_loops,remaining_loops=remaining_loops,cuts=cuts,processed=work,limit=limit,total_states=total,peak_states=peak,max_states_per_insn=maximum,independently_verified_step=independent,independently_verified_group=int(f"('parser_group_{q}') is safe for any args" in log),cases=len(selected),pending=sum(int(c['pending']) for c in selected),calls=sum(int(c['calls']) for c in selected),pending_with_writes=sum(int(c['pending_with_writes']) for c in selected),events=sum(int(c['events']) for c in selected),reads=sum(int(c['reads']) for c in selected),writes=sum(int(c['writes']) for c in selected),maximum_events=max([int(c['events']) for c in selected] or [0]),errors=0,rejection=next((line for line in log.splitlines() if 'infinite loop detected' in line or 'too complex' in line),''),raw=str(raw)))
 failed=json.loads(gzip.decompress((args.failed_build/'codegen-0.log.gz').read_bytes()).decode().splitlines()[0]);assert failed['rc']==-6
 badlog=gzip.decompress((args.failed_load/'compiled/control.log.gz').read_bytes()).decode();assert 'missing .BTF.ext function info' in badlog
 assert gzip.decompress((args.failed_load/'native/control.rc.gz').read_bytes()).strip()==b'0'
 assert gzip.decompress((args.failed_load/'compiled/control.rc.gz').read_bytes()).strip()==b'4'
 assert not gzip.decompress((args.failed_load/'compiled/1-verifier.log.gz').read_bytes())
 writerlog=gzip.decompress((args.failed_writer/'compiled/1-verifier.log.gz').read_bytes()).decode();assert "('hint_step') is safe" in writerlog and 'unbounded min value' in writerlog
 assert gzip.decompress((args.failed_writer/'native/control.rc.gz').read_bytes()).strip()==b'0'
 reuse=json.loads(read('reuse.json'));assert Path(reuse['native_run']).resolve()==args.failed_writer.resolve()
 failed_rows=[]
 for attempt,path in [(2,args.failed_load),(3,args.failed_writer)]:
  for a in csv.DictReader(io.StringIO(gzip.decompress((path/'compiled/admission.csv.gz').read_bytes()).decode())):
   log=gzip.decompress((path/f"compiled/{a['quantum']}-verifier.log.gz").read_bytes()).decode();m=re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',log)
   failed_rows.append(dict(attempt=attempt,quantum=a['quantum'],load_rc=a['rc'],verifier_ran=int(bool(m)),processed=m[-1][0] if m else '',limit=m[-1][1] if m else '',total_states=m[-1][3] if m else '',peak_states=m[-1][4] if m else '',independently_verified_step=int("('hint_step') is safe" in log),rejection=next((line for line in log.splitlines() if 'infinite loop detected' in line or 'unbounded min value' in line),'missing .BTF.ext function info; libbpf relocation'),raw=str(path)))
 attempts=[dict(attempt=1,codegen_rc=-6,native_rc='',compiled_rc='',native_guest_ran=0,jit_completions=0,diagnostic='LLVM unimplemented opcode 191; omitted existing portable cttz pass; adapter observation also corrected before execution',raw=str(args.failed_build)),dict(attempt=2,codegen_rc=0,native_rc=0,compiled_rc=4,native_guest_ran=1,jit_completions=0,diagnostic='480 original and observed calls pass; libbpf cannot relocate calls: diagnostic function info was cleared; verifier never reached',raw=str(args.failed_load)),dict(attempt=3,codegen_rc=0,native_rc=0,compiled_rc=4,native_guest_ran=1,jit_completions=0,diagnostic='480 original and observed calls pass; cut function and reader verify independently; writer loses checked-offset correspondence and rejects',raw=str(args.failed_writer)),dict(attempt=4,codegen_rc=0,native_rc=0,compiled_rc=0,native_guest_ran=0,jit_completions=960,diagnostic='reuse attempt 3 native observations with identical native object; corrected diagnostic writer; both returning forms admit and execute',raw=str(raw))]
 layout=[dict(field=r[0],offset=r[1],bytes=r[2]) for r in csv.reader(read('shape-1.log').splitlines()) if len(r)==3 and r[0] in ('chunk','chunk_md','md_blocks','nr_pages')]
 for name,data in [('measurements.csv',rows),('cases.csv',cases),('native.csv',native),('attempts.csv',attempts),('layout.csv',layout),('failed-admission.csv',failed_rows)]:
  with (HERE/name).open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=data[0].keys(),lineterminator='\n');w.writeheader();w.writerows(data)
  assert (HERE/name).stat().st_size<=1000000
 print('480 original Linux / observed calls; 960 JIT completions; all metadata and ordered accesses match')
if __name__=='__main__':main()
