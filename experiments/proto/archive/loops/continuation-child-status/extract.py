#!/usr/bin/env python3
"""Extract stock admission, failed resumes and restored source comparisons."""
import argparse,csv,gzip,io,json,re,struct,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent

def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);p.add_argument('--failed',type=Path,required=True);a=p.parse_args();raw=a.raw
 def read(name):return gzip.decompress((raw/(name+'.gz')).read_bytes()).decode()
 def table(name):return list(csv.DictReader(io.StringIO(read(name))))
 def blob(name):return gzip.decompress((raw/(name+'.gz')).read_bytes())
 assert all(read(m+'/control.rc').strip()=='0' for m in ('native','compiled'))
 native=table('native/cases.csv');trials=table('compiled/cases.csv');failures=table('compiled/failures.csv');admissions=table('compiled/admission.csv')
 assert len(native)==6 and len(trials)==96 and len(failures)==288 and len(admissions)==4
 assert table('compiled/verdict.csv')==[dict(trials='96',restored_comparisons='48',expected_false_completions='48',failed_entries='288',errors='0')]
 assert all(r['result']==r['observed_result']==r['reference'] and r['errors']==r['input_errors']=='0' for r in native)
 def stream(name,rows,calls=False,trial=False):
  data=blob(name);offset=0;out=[]
  for row in rows:
   ident=int(row['trial' if trial else 'id']);count=int(row['callee_calls' if calls else 'reads'])
   if calls:h=struct.unpack_from('<2Q',data,offset);offset+=16;assert h==(ident,count);width=count*4
   else:h=struct.unpack_from('<3Q',data,offset);offset+=24;assert h==(ident,int(row['final_result' if trial else 'result']),count);width=count
   values=struct.unpack_from('<'+str(width)+'Q',data,offset);offset+=width*8;out.append(tuple(values[i:i+4] for i in range(0,width,4)) if calls else values)
  assert offset==len(data);return out
 nativeEvents=stream('native/oracle.bin',native);nativeCalls=stream('native/oracle-calls.bin',native,True);events=stream('compiled/events.bin',trials,trial=True);calls=stream('compiled/calls.bin',trials,True,True)
 copies=blob('compiled/child-copies.bin');offset=0
 for number,(row,ev,cs) in enumerate(zip(trials,events,calls)):
  r={k:int(v) for k,v in row.items()};assert r['trial']==number and r['actual_depth']>=r['requested_depth'] and r['errors']==0
  assert all(r[k]==0 for k in ('failed_reads','failed_calls','child_changes','input_changes','commit_errors'))
  good=r['variant']<200;assert r['restored']==good and r['false_completion']==(not good)
  ident=r['id'];assert ev==nativeEvents[ident][:len(ev)] and cs==nativeCalls[ident][:len(cs)]
  if good:assert ev==nativeEvents[ident] and cs==nativeCalls[ident] and r['final_result']==r['oracle']==int(native[ident]['result']) and all(r[k]==2 for k in ('status0','status1','status2')) and r['caller_phase_failed']==r['caller_phase_before'] and r['result_failed']==0xdeadbeef
  else:assert r['final_result']==r['result_failed']==2 and r['final_result']!=r['oracle'] and all(r[k]==1 for k in ('status0','status1','status2'))
  trial,size,count=struct.unpack_from('<3Q',copies,offset);offset+=24;assert trial==number and count==4 and size==[80,192][r['child']]
  saved=copies[offset:offset+size];assert struct.unpack_from('<Q',saved,32)[0]==99 and struct.unpack_from('<Q',saved,40)[0]==0xdeadbeef
  for i in range(count):assert copies[offset+i*size:offset+(i+1)*size]==saved
  offset+=size*count
  for attempt,f in enumerate(failures[number*3:number*3+3]):
   assert int(f['trial'])==number and int(f['attempt'])==attempt and f['errors']==f['reads']==f['calls']==f['child_changed']==f['input_changed']=='0'
   assert int(f['status'])==r[f'status{attempt}'] and int(f['caller_phase'])==r['caller_phase_failed'] and int(f['caller_result'])==r['result_failed'] and f['child_phase']=='99'
 assert offset==len(copies)
 work=raw/'btf-report-work';work.mkdir(exist_ok=True);src=(HERE / 'btf-layout.cpp').read_bytes();(work/'btf-layout.cpp').write_bytes(src);(raw/'btf-layout.cpp.gz').write_bytes(gzip.compress(src));root=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file())
 argv=['clang++-18','-O2','-std=c++17','-Wall','-Wextra','-Werror','-static','-I',str(root/'kernel/tools/lib'),'-I',str(root/'kernel/tools/include'),str(work/'btf-layout.cpp'),'/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a','-lelf','-lz','-lzstd','-o',str(work/'btf-layout')]
 b=subprocess.run(argv,capture_output=True);(raw/'btf-layout-build.log.gz').write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=b.returncode)).encode()+b'\n'+b.stdout+b.stderr));b.check_returncode()
 metrics=[];fields=[];functions=[];layouts=[];execution=[]
 for row in admissions:
  v=int(row['variant']);assert row['rc']=='0';text=read(f'shape-{v}.log');obj=work/f'{v}.o';obj.write_bytes(blob(f'{v}.o'));out=work/f'{v}-functions.csv'
  argv=[str(work/'btf-layout'),str(obj),str(out)];b=subprocess.run(argv,capture_output=True);(raw/f'btf-{v}.log.gz').write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=b.returncode)).encode()+b'\n'+b.stdout+b.stderr));b.check_returncode()
  fs=list(csv.DictReader(io.StringIO(b.stdout.decode())));ns=list(csv.DictReader(io.StringIO(out.read_text())));fields.extend(dict(variant=v,**f) for f in fs);functions.extend(dict(variant=v,**f) for f in ns)
  assert all(f['linkage']=='1' for f in ns);expected={'option_step':512,'strlen_step':80,'strncmp_step':192}
  if v%100==16:expected['parser_group_16']=512
  log=read(f'compiled/{v}-verifier.log');stats=re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',log);processed,limit,maximum,total,peak=map(int,stats[-1]);assert limit==1000000
  for name,size in expected.items():
   assert {f['record_bytes'] for f in fs if f['function']==name}=={str(size)} and f"('{name}') is safe for any args" in log
   assert re.search(r'Validating '+name+r'\(\).*?R1=mem_or_null\([^\n]*sz='+str(size)+r'\)',log,re.S)
  for name in ('probe_read','probe_call'):assert f"('{name}') is safe for any args" in log
  frame=re.findall(r'^call_frame,([^,]+),(\d+),(\d+)$',text,re.M);assert frame==[('strlen','240','80'),('strncmp','320','192')]
  done=int(re.search(r'parent_done_phase,(\d+)',text)[1]);assert done==5
  for name,start,size in frame:
   phase=int(re.search(r'call_parent_phase,'+name+r',(\d+)',text)[1]);layouts.append(dict(variant=v,callee=name,offset=start,bytes=size,caller_poll_phase=phase,caller_complete_phase=done))
  metrics.append(dict(variant=v,restore_protocol_status=int(v<200),parent_calls_per_entry=v%100,rc=0,instructions=row['instructions'],jit_bytes=row['jit_bytes'],processed=processed,limit=limit,total_states=total,peak_states=peak,max_states_per_insn=maximum,parent_own_bytes=240,parent_total_bytes=512,strlen_bytes=80,strncmp_bytes=192,map_bytes=row['map_bytes'],independent_parent=1,independent_children=1,raw=str(raw)))
  rows=[{k:int(x) for k,x in r.items()} for r in trials if int(r['variant'])==v]
  e=dict(variant=v,trials=len(rows),failed_entries=len(rows)*3,restored_comparisons=sum(r['restored'] for r in rows),expected_false_completions=sum(r['false_completion'] for r in rows),reads=sum(r['reads'] for r in rows),callee_calls=sum(r['callee_calls'] for r in rows),entries=sum(r['entries'] for r in rows),errors=sum(r['errors'] for r in rows),minimum_actual_depth=min(r['actual_depth'] for r in rows),maximum_actual_depth=max(r['actual_depth'] for r in rows),raw=str(raw));execution.append(e)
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
  for name in ('option_step','strlen_step','strncmp_step','probe_read','probe_call'):
   g,b=good[name],bad[name];assert g[:2]==b[:2]==(1,0);equal=g[2]==b[2];assert equal==(name!='option_step');shared.append(dict(correct=one,negative=two,function=name,correct_bytes=len(g[2]),negative_bytes=len(b[2]),body_equal=int(equal),elf_binding=g[0],elf_visibility=g[1]))
 failedLog=gzip.decompress((a.failed/'control-build.log.gz').read_bytes()).decode();assert json.loads(failedLog.splitlines()[0])['rc']==1 and 'misleading indentation' in failedLog and not (a.failed/'native-command.json.gz').exists()
 attempts=[dict(attempt=1,build_rc=1,native_rc='not_run',compiled_rc='not_run',trials=0,errors='not_run',diagnostic='controller loop indentation warning treated as error; no guest ran',raw=str(a.failed)),dict(attempt=2,build_rc=0,native_rc=0,compiled_rc=0,trials=96,errors=0,diagnostic='explicit controller loop braces; all loads and status controls pass',raw=str(raw))]
 for name,rows in [('attempts.csv',attempts),('measurements.csv',metrics),('execution.csv',execution),('native.csv',native),('trials.csv',trials),('failures.csv',failures),('btf-fields.csv',fields),('functions.csv',functions),('frame-layout.csv',layouts),('code-comparison.csv',shared)]:
  with (HERE/name).open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=rows[0].keys(),lineterminator='\n');w.writeheader();w.writerows(rows)
  assert (HERE/name).stat().st_size<=1000000
 print('96 trials; 288 failed entries; 48 restored Linux comparisons; 48 expected false completions; zero unexpected errors')
 print(json.dumps(dict(measurements=metrics,execution=execution),indent=2))
if __name__=='__main__':main()
