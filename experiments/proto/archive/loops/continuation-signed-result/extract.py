#!/usr/bin/env python3
"""Extract complete signed results, source observations and stock checks."""
import argparse,csv,gzip,io,json,re,struct,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent

def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);p.add_argument('--failed',type=Path,required=True);a=p.parse_args();raw=a.raw
 def read(name,directory=raw):return gzip.decompress((directory/(name+'.gz')).read_bytes()).decode()
 def blob(name,directory=raw):return gzip.decompress((directory/(name+'.gz')).read_bytes())
 def table(name,directory=raw):return list(csv.DictReader(io.StringIO(read(name,directory))))
 assert all(read(m+'/control.rc').strip()=='0' for m in ('native','compiled'))
 native=table('native/cases.csv');rows=table('compiled/cases.csv');admissions=table('compiled/admission.csv');by={v:[r for r in rows if int(r['variant'])==v] for v in (101,116,201,216)}
 assert len(native)==2579 and len(rows)==10316 and all(len(rs)==2579 for rs in by.values()) and len(admissions)==4
 assert table('compiled/verdict.csv')==[dict(comparisons='10316',correct_comparisons='5158',expected_full_word_mismatches='2558',errors='0')]
 assert all(r['result']==r['observed_result']==r['reference'] and r['errors']==r['input_errors']=='0' for r in native)
 assert {int(r['signed_result']) for r in native}=={-1,0,1}
 assert all(int(r[k])==0 for r in rows for k in r if k.endswith('_errors'))
 def stream(name,records,calls=False,directory=raw):
  data=blob(name,directory);offset=0;out=[]
  for r in records:
   ident=int(r['id']);count=int(r['callee_calls' if calls else 'reads'])
   if calls:h=struct.unpack_from('<2Q',data,offset);offset+=16;assert h==(ident,count);width=count*4
   else:h=struct.unpack_from('<3Q',data,offset);offset+=24;assert h==(ident,int(r['result']),count);width=count
   trace=struct.unpack_from('<'+str(width)+'Q',data,offset);offset+=width*8;out.append(tuple(trace[i:i+4] for i in range(0,width,4)) if calls else trace)
  assert offset==len(data);return out
 ne=stream('native/oracle.bin',native);nc=stream('native/oracle-calls.bin',native,True);ev=stream('compiled/events.bin',rows);cs=stream('compiled/calls.bin',rows,True)
 for ident,(r,events,calls) in enumerate(zip(native,ne,nc)):
  assert int(r['id'])==ident and calls==((1,0,0,int(r['count32'])),) and int(r['count32'])==int(r['count64'])&0xffffffff
  assert len(events)%2==0
  for i in range(0,len(events),2):assert (events[i]>>32,events[i+1]>>32)==(1,2) and ((events[i]>>8)&0xffffff)==((events[i+1]>>8)&0xffffff)==i//2
 for r,events,calls in zip(rows,ev,cs):
  n=native[int(r['id'])];good=int(r['variant'])<200;negative=int(n['signed_result'])<0;wrong=not good and negative;expected=int(n['result']) if good else int(n['result'])&0xffffffff
  assert int(r['result'])==expected and r['oracle']==n['result'] and r['child_word']==str(int(n['result'])&0xffffffff) and r['low_word_equal']=='1' and int(r['full_word_equal'])==int(not wrong) and int(r['expected_mismatch'])==wrong
  assert r['prefix']==n['prefix'] and r['count64']==n['count64'] and r['count32']==n['count32'] and events==ne[int(r['id'])] and calls==nc[int(r['id'])]
  assert int(r['child_steps'])==int(r['child_pending'])+1 and r['initializations']=='1' and int(r['entries'])==int(r['pending'])+3
 for first,last in ((101,116),(201,216)):
  for one,sixteen in zip(by[first],by[last]):
   assert all(one[k]==sixteen[k] for k in ('id','result','oracle','child_word','reads','callee_calls','child_steps','child_pending')) and int(sixteen['pending'])==int(one['pending'])//16
 old=table('native/cases.csv',a.failed);assert len(old)==2579 and read('native/control.rc',a.failed).strip()=='3' and not (a.failed/'compiled-command.json.gz').exists()
 assert all(r['result']==r['observed_result'] for r in old) and sum(int(r['errors']) for r in old)==2548
 assert stream('native/oracle.bin',old,directory=a.failed)==ne and stream('native/oracle-calls.bin',old,True,directory=a.failed)==nc
 for previous,final in zip(old,native):assert all(previous[k]==final[k] for k in previous if k not in ('reference','errors'))
 work=raw/'btf-report-work';work.mkdir(exist_ok=True);src=(HERE / 'btf-layout.cpp').read_bytes();(work/'btf-layout.cpp').write_bytes(src);(raw/'btf-layout.cpp.gz').write_bytes(gzip.compress(src));root=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file())
 argv=['clang++-18','-O2','-std=c++17','-Wall','-Wextra','-Werror','-static','-I',str(root/'kernel/tools/lib'),'-I',str(root/'kernel/tools/include'),str(work/'btf-layout.cpp'),'/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a','-lelf','-lz','-lzstd','-o',str(work/'btf-layout')]
 b=subprocess.run(argv,capture_output=True);(raw/'btf-layout-build.log.gz').write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=b.returncode)).encode()+b'\n'+b.stdout+b.stderr));b.check_returncode()
 metrics=[];execution=[];functions=[];fields=[];layouts=[]
 for row in admissions:
  v=int(row['variant']);assert row['rc']=='0';obj=work/f'{v}.o';obj.write_bytes(blob(f'{v}.o'));out=work/f'{v}-functions.csv';argv=[str(work/'btf-layout'),str(obj),str(out)];b=subprocess.run(argv,capture_output=True);(raw/f'btf-{v}.log.gz').write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=b.returncode)).encode()+b'\n'+b.stdout+b.stderr));b.check_returncode()
  fs=list(csv.DictReader(io.StringIO(b.stdout.decode())));ns=list(csv.DictReader(io.StringIO(out.read_text())));fields.extend(dict(variant=v,**f) for f in fs);functions.extend(dict(variant=v,**f) for f in ns);assert all(f['linkage']=='1' for f in ns)
  shape=read(f'shape-{v}.log');own,total,children=map(int,re.search(r'parent_layout,(\d+),(\d+),(\d+)',shape).groups());assert (own,total,children)==(80,272,1);start,size=map(int,re.search(r'call_frame,strncmp,(\d+),(\d+)',shape).groups());phase=int(re.search(r'call_parent_phase,strncmp,(\d+)',shape)[1]);done=int(re.search(r'parent_done_phase,(\d+)',shape)[1]);assert (start,size,phase,done)==(80,192,1,2)
  log=read(f'compiled/{v}-verifier.log');stats=re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',log);processed,limit,maximum,totalStates,peak=map(int,stats[-1]);assert limit==1000000;expected={'compare_step':272,'strncmp_step':192}
  if v%100==16:expected['parser_group_16']=272
  for name,bounds in expected.items():
   assert {f['record_bytes'] for f in fs if f['function']==name}=={str(bounds)} and f"('{name}') is safe for any args" in log
   assert re.search(r'Validating '+name+r'\(\).*?R1=mem_or_null\([^\n]*sz='+str(bounds)+r'\)',log,re.S)
  for name in ('probe_read','probe_call'):assert f"('{name}') is safe for any args" in log
  metrics.append(dict(variant=v,reconstruct_i32=int(v<200),parent_calls_per_entry=v%100,rc=0,instructions=row['instructions'],jit_bytes=row['jit_bytes'],processed=processed,limit=limit,total_states=totalStates,peak_states=peak,max_states_per_insn=maximum,parent_own_bytes=own,parent_total_bytes=total,child_bytes=size,map_bytes=row['map_bytes'],independent_parent=1,independent_child=1,raw=str(raw)));layouts.append(dict(variant=v,caller_bytes=own,child_offset=start,child_bytes=size,total_bytes=total,caller_poll_phase=phase,caller_complete_phase=done,child_complete_phase=2))
  rs=by[v];execution.append(dict(variant=v,cases=len(rs),full_matches=sum(int(r['full_word_equal']) for r in rs),low_matches=sum(int(r['low_word_equal']) for r in rs),expected_full_mismatches=sum(int(r['expected_mismatch']) for r in rs),reads=sum(int(r['reads']) for r in rs),callee_calls=sum(int(r['callee_calls']) for r in rs),entries=sum(int(r['entries']) for r in rs),pending=sum(int(r['pending']) for r in rs),child_steps=sum(int(r['child_steps']) for r in rs),child_pending=sum(int(r['child_pending']) for r in rs),maximum_pending=max(int(r['pending']) for r in rs),errors=0,raw=str(raw)))
 def symbols(data):
  start=struct.unpack_from('<Q',data,40)[0];width,count,_=struct.unpack_from('<3H',data,58);hs=[struct.unpack_from('<IIQQQQIIQQ',data,start+i*width) for i in range(count)];sym=next(h for h in hs if h[1]==2);ss=hs[sym[6]];strings=data[ss[4]:ss[4]+ss[5]];out={}
  for i in range(sym[4],sym[4]+sym[5],sym[9]):
   name,info,other,section,value,length=struct.unpack_from('<IBBHQQ',data,i)
   if info&15==2 and section and section<len(hs):
    h=hs[section];name=strings[name:].split(b'\0',1)[0].decode();out[name]=(info>>4,other&3,data[h[4]+value:h[4]+value+length])
  return out
 shared=[]
 for one,two in ((101,201),(116,216)):
  good=symbols(blob(f'{one}.o'));bad=symbols(blob(f'{two}.o'))
  for name in ('compare_step','strncmp_step','probe_read','probe_call'):
   g,b=good[name],bad[name];assert g[:2]==b[:2]==(1,0);equal=g[2]==b[2];assert equal==(name!='compare_step');shared.append(dict(correct=one,negative=two,function=name,correct_bytes=len(g[2]),negative_bytes=len(b[2]),body_equal=int(equal),elf_binding=g[0],elf_visibility=g[1]))
 for v in by:assert symbols(blob(f'{v}.o',a.failed))==symbols(blob(f'{v}.o'))
 attempts=[dict(attempt=1,native_rc=3,compiled_rc='not_run',native_cases=2579,native_observation_mismatches=0,reference_mismatches=2548,diagnostic='fixture expected byte difference; original Linux returns only -1/0/1; no BPF guest ran',raw=str(a.failed)),dict(attempt=2,native_rc=0,compiled_rc=0,native_cases=2579,native_observation_mismatches=0,reference_mismatches=0,diagnostic='corrected source reference; identical native streams and BPF function bodies; full-width controls pass',raw=str(raw))]
 examples=[r for r in rows if r['id'] in ('0','255','256','2044','2555','2559','2571')]
 tables=[('measurements.csv',metrics),('execution.csv',execution),('native.csv',native),('functions.csv',functions),('btf-fields.csv',fields),('frame-layout.csv',layouts),('code-comparison.csv',shared),('attempts.csv',attempts),('selected-cases.csv',examples),('initial-reference-failures.csv',[r for r in old if r['errors']!='0'])];tables.extend((f'variant-{v}-cases.csv',rs) for v,rs in by.items())
 for name,rs in tables:
  with (HERE/name).open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=rs[0].keys(),lineterminator='\n');w.writeheader();w.writerows(rs)
  assert (HERE/name).stat().st_size<=1000000
 print('5,158 correct comparisons; 2,558 expected negative full-word mismatches; all 10,316 low words and source streams match; zero unexpected errors')
 print(json.dumps(dict(measurements=metrics,execution=execution),indent=2))
if __name__=='__main__':main()
