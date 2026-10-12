#!/usr/bin/env python3
"""Compare complete reads and source-call arguments across separate steps."""
import argparse,csv,gzip,io,json,re,struct,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent

def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);p.add_argument('--failed',type=Path,required=True);p.add_argument('--caller-context',type=Path,required=True);a=p.parse_args();raw=a.raw
 def read(name,directory=raw):return gzip.decompress((directory/(name+'.gz')).read_bytes()).decode()
 def table(name,directory=raw):return list(csv.DictReader(io.StringIO(read(name,directory))))
 for mode in ('native','compiled'):assert read(mode+'/control.rc').strip()=='0'
 native=table('native/cases.csv');cases=table('compiled/cases.csv');admissions=table('compiled/admission.csv')
 assert len(native)==1471 and len(cases)==4413 and len(admissions)==3
 assert table('compiled/verdict.csv')==[dict(cases='4413',errors='0')]
 assert all(n['result']==n['observed_result']==n['reference'] and n['errors']==n['input_errors']=='0' for n in native)
 assert all(int(value)==0 for c in cases for k,value in c.items() if k.endswith('_errors'))
 def stream(name,rows,calls=False,directory=raw):
  data=gzip.decompress((directory/(name+'.gz')).read_bytes());offset=0;out=[]
  for row in rows:
   if calls:
    ident,count=struct.unpack_from('<2Q',data,offset);offset+=16;assert (ident,count)==(int(row['id']),int(row['callee_calls']));width=count*4
   else:
    ident,result,count=struct.unpack_from('<3Q',data,offset);offset+=24;assert (ident,result,count)==tuple(int(row[k]) for k in ('id','result','reads'));width=count
   trace=struct.unpack_from('<'+str(width)+'Q',data,offset);offset+=width*8;out.append([trace[i:i+4] for i in range(0,width,4)] if calls else trace)
  assert offset==len(data);return out
 traces=stream('native/oracle.bin',native);call_traces=stream('native/oracle-calls.bin',native,True)
 roles=('length_reads','compare_list_reads','compare_option_reads','control_reads')
 for ident,(n,trace,cs) in enumerate(zip(native,traces,call_traces)):
  assert int(n['id'])==ident;events=[(e>>32,(e>>8)&0xffffff,e&255) for e in trace]
  assert events[0][:2]==(3,0) and all(role<4 and index<8192 for role,index,byte in events)
  assert [sum(e[0]==role for e in events) for role in range(4)]==[int(n[k]) for k in roles]
  length=[e for e in events if e[0]==0]
  if events[0][2]==0:assert events==[(3,0,0)] and not cs and n['result']=='0'
  else:
   assert n['null_option']=='0' and length and cs[0]==(0,0,0,0)
   assert events[1:1+len(length)]==length
   assert length==[(0,i,e[2]) for i,e in enumerate(length)] and length[-1][2]==0 and all(e[2] for e in length[:-1])
   assert all(kind==1 and b==0 and count==len(length)-1 and 0<=x<8192 for kind,x,b,count in cs[1:])
   assert cs[1][1]==0 and all(left[1]<right[1] for left,right in zip(cs[1:],cs[2:]))
  for i,event in enumerate(events):
   if event[0]==1:assert events[i+1][0]==2
   if event[0]==2:assert events[i-1][0]==1
  if n['null_option']=='1':assert ident in (156,157) and not cs
 actual=stream('compiled/events.bin',cases);actual_calls=stream('compiled/calls.bin',cases,True)
 for c,trace,cs in zip(cases,actual,actual_calls):
  ident=int(c['id']);n=native[ident];assert all(c[k]==n[k] for k in ('id','list_bytes','option_bytes','null_option','result','reads','callee_calls',*roles))
  assert c['oracle']==n['result'] and trace==traces[ident] and cs==call_traces[ident]
  assert int(c['calls'])==int(c['pending'])+3
  if int(c['variant'])>=100:
   starts=[sum(e[0]==kind for e in cs) for kind in (0,1)]
   assert int(c['child_initializations'])==sum(starts)
   assert all(int(c[f'child{k}_calls'])-int(c[f'child{k}_pending'])==starts[k] for k in (0,1))
   assert int(c['child0_calls'])==int(c['length_reads'])
   assert int(c['child1_pending'])==int(c['compare_list_reads'])-(starts[1] if int(c['length_reads'])>1 else 0)
  else:assert all(c[k]=='0' for k in ('child0_calls','child0_pending','child1_calls','child1_pending','child_initializations'))
 by={v:[c for c in cases if int(c['variant'])==v] for v in (1,101,116)}
 for one,sixteen in zip(by[101],by[116]):
  assert one['id']==sixteen['id'] and int(sixteen['pending'])==int(one['pending'])//16
  assert all(one[k]==sixteen[k] for k in ('child0_calls','child0_pending','child1_calls','child1_pending','child_initializations','callee_calls'))
 work=raw/'btf-report-work';work.mkdir(exist_ok=True);src=(HERE/'btf-layout.cpp').read_bytes();(work/'btf-layout.cpp').write_bytes(src);(raw/'btf-layout.cpp.gz').write_bytes(gzip.compress(src));root=HERE.parents[2]
 argv=['clang++-18','-O2','-std=c++17','-Wall','-Wextra','-Werror','-static','-I',str(root/'kernel/tools/lib'),'-I',str(root/'kernel/tools/include'),str(work/'btf-layout.cpp'),'/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a','-lelf','-lz','-lzstd','-o',str(work/'btf-layout')]
 b=subprocess.run(argv,capture_output=True);(raw/'btf-layout-build.log.gz').write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=b.returncode)).encode()+b'\n'+b.stdout+b.stderr));b.check_returncode()
 def sections(data):
  offset=struct.unpack_from('<Q',data,40)[0];size,count,names=struct.unpack_from('<3H',data,58);hs=[struct.unpack_from('<IIQQQQIIQQ',data,offset+i*size) for i in range(count)];ss=data[hs[names][4]:hs[names][4]+hs[names][5]]
  return {ss[h[0]:].split(b'\0',1)[0].decode():data[h[4]:h[4]+h[5]] for h in hs if h[2]&4}
 def symbols(data):
  offset=struct.unpack_from('<Q',data,40)[0];size,count,names=struct.unpack_from('<3H',data,58);hs=[struct.unpack_from('<IIQQQQIIQQ',data,offset+i*size) for i in range(count)]
  sym=next(h for h in hs if h[1]==2);ss=hs[sym[6]];strings=data[ss[4]:ss[4]+ss[5]];out={}
  for i in range(sym[4],sym[4]+sym[5],sym[9]):
   name,info,other,section,value,length=struct.unpack_from('<IBBHQQ',data,i)
   if info&15==2 and section and section<len(hs):
    h=hs[section];text=data[h[4]+value:h[4]+value+length];name=strings[name:].split(b'\0',1)[0].decode();out[name]=dict(binding=info>>4,visibility=other&3,body=text)
  return out
 metrics=[];execution=[];fields=[];functions=[];layout=[];payloads={};attempt_equal=1

 for row in admissions:
  v=int(row['variant']);assert row['rc']=='0';text=read(f'shape-{v}.log');nested=v>=100
  obj=work/f'{v}.o';data=gzip.decompress((raw/f'{v}.o.gz').read_bytes());obj.write_bytes(data);payloads[v]=sections(data)
  attempt_equal &= int(payloads[v]==sections(gzip.decompress((a.failed/f'{v}.o.gz').read_bytes())))
  out=work/f'{v}-functions.csv';argv=[str(work/'btf-layout'),str(obj),str(out)];b=subprocess.run(argv,capture_output=True);(raw/f'btf-{v}.log.gz').write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=b.returncode)).encode()+b'\n'+b.stdout+b.stderr));b.check_returncode()
  fs=list(csv.DictReader(io.StringIO(b.stdout.decode())));ns=list(csv.DictReader(io.StringIO(out.read_text())));fields.extend(dict(variant=v,**f) for f in fs);functions.extend(dict(variant=v,**f) for f in ns)
  named={f['function']:f for f in ns};assert all(f['linkage']=='1' for f in ns)
  expected={'option_step':512 if nested else 360}
  if nested:expected.update(strlen_step=80,strncmp_step=192)
  if v==116:expected['parser_group_16']=512
  for name,size in expected.items():assert {f['record_bytes'] for f in fs if f['function']==name}=={str(size)}
  log=read(f'compiled/{v}-verifier.log');stats=re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',log);processed,limit,maximum,total,peak=map(int,stats[-1]);assert limit==1000000
  for name in ('option_step','probe_read','probe_call',*(['strlen_step','strncmp_step'] if nested else []),*(['parser_group_16'] if v==116 else [])):
   assert f"('{name}') is safe for any args" in log
  for name,size in expected.items():assert re.search(r'Validating '+name+r'\(\).*?R1=mem_or_null\([^\n]*sz='+str(size)+r'\)',log,re.S)
  metrics.append(dict(variant=v,separate_callees=int(nested),parent_calls_per_entry=v-100 if nested else v,rc=row['rc'],instructions=row['instructions'],jit_bytes=row['jit_bytes'],processed=processed,limit=limit,total_states=total,peak_states=peak,max_states_per_insn=maximum,parent_own_bytes=240 if nested else 360,parent_total_bytes=512 if nested else 360,strlen_bytes=80 if nested else 0,strncmp_bytes=192 if nested else 0,map_bytes=row['map_bytes'],independent_parent=1,independent_callees=int(nested),raw=str(raw)))
  rows=by[v];e=dict(variant=v,cases=len(rows));e.update({k:sum(int(c[k]) for c in rows) for k in ('reads',*roles,'calls','pending','callee_calls','child0_calls','child0_pending','child1_calls','child1_pending','child_initializations')});e.update(maximum_reads=max(int(c['reads']) for c in rows),maximum_pending=max(int(c['pending']) for c in rows),errors=0,raw=str(raw));execution.append(e)
  if nested:
   frames=re.findall(r'^call_frame,([^,]+),(\d+),(\d+)$',text,re.M);assert frames==[('strlen','240','80'),('strncmp','320','192')]
   layout.extend(dict(variant=v,callee=name,offset=int(offset),bytes=int(size),parent_own_bytes=240,parent_total_bytes=512,raw=str(raw)) for name,offset,size in frames)
 assert attempt_equal==1
 shared=[]
 for name in ('option_step','strlen_step','strncmp_step','probe_read','probe_call'):
  one=symbols(gzip.decompress((raw/'101.o.gz').read_bytes()))[name];sixteen=symbols(gzip.decompress((raw/'116.o.gz').read_bytes()))[name]
  assert one['body']==sixteen['body']
  shared.append(dict(function=name,one_bytes=len(one['body']),sixteen_bytes=len(sixteen['body']),equal=1))
 comparisons=[dict(initial_executable_equal=attempt_equal,inline_text_bytes=len(payloads[1]['.text']),separate_one_text_bytes=len(payloads[101]['.text']),separate_sixteen_text_bytes=len(payloads[116]['.text']))]
 context=a.caller_context
 assert table('native/cases.csv',context)==native and table('compiled/cases.csv',context)==cases
 assert table('compiled/verdict.csv',context)==[dict(cases='4413',errors='0')]
 assert stream('native/oracle.bin',native,directory=context)==traces and stream('native/oracle-calls.bin',native,True,directory=context)==call_traces
 assert stream('compiled/events.bin',cases,directory=context)==actual and stream('compiled/calls.bin',cases,True,directory=context)==actual_calls
 context_metrics=[];visibility=[]
 for r in table('compiled/admission.csv',context):
  v=int(r['variant']);assert r['rc']=='0';log=read(f'compiled/{v}-verifier.log',context);stats=re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',log);work,limit,maximum,total,peak=map(int,stats[-1])
  child_flags=[int(f"('{name}') is safe for any args" in log) for name in ('strlen_step','strncmp_step')];assert child_flags==[0,0]
  context_metrics.append(dict(variant=v,rc=r['rc'],instructions=r['instructions'],jit_bytes=r['jit_bytes'],processed=work,limit=limit,total_states=total,peak_states=peak,independent_children=0,cases=1471,errors=0,raw=str(context)))
  old=gzip.decompress((context/f'{v}.o.gz').read_bytes());new=gzip.decompress((raw/f'{v}.o.gz').read_bytes());assert sections(old)==sections(new)
  if v>=100:
   for name in ('strlen_step','strncmp_step','option_step'):
    o=symbols(old)[name];n=symbols(new)[name];assert o['binding']==n['binding']==1 and o['visibility']==(0 if name=='option_step' else 2) and n['visibility']==0
    visibility.append(dict(variant=v,function=name,old_binding=o['binding'],old_visibility=o['visibility'],new_binding=n['binding'],new_visibility=n['visibility'],body_equal=int(o['body']==n['body']),caller_context_raw=str(context),independent_raw=str(raw)))
 failed=json.loads(read('control-build.log',a.failed).splitlines()[0]);assert failed['rc']==1 and not (a.failed/'native-command.json.gz').exists()
 attempts=[dict(attempt=1,build_rc=1,native_rc='not_run',compiled_rc='not_run',cases=0,errors='not_run',diagnostic='controller started before native call observer connected; undefined native_call; no guest ran',raw=str(a.failed)),dict(attempt=2,build_rc=0,native_rc=0,compiled_rc=0,cases=len(cases),errors=0,diagnostic='all comparisons pass; hidden child symbols lack independent checks; report assertion catches boundary',raw=str(context)),dict(attempt=3,build_rc=0,native_rc=0,compiled_rc=0,cases=len(cases),errors=0,diagnostic='public child visibility; parent and children independently verify; all source and argument streams match',raw=str(raw))]
 examples=[]
 for ident in (149,153,156,157):
  cs=call_traces[ident];examples.append(dict(id=ident,result=native[ident]['result'],strlen_calls=sum(e[0]==0 for e in cs),strncmp_calls=sum(e[0]==1 for e in cs),compare_list_offsets=';'.join(str(e[1]) for e in cs if e[0]==1),compare_lengths=';'.join(str(e[3]) for e in cs if e[0]==1)))
 tables=[('measurements.csv',metrics),('execution.csv',execution),('native.csv',native),('functions.csv',functions),('btf-fields.csv',fields),('frame-layout.csv',layout),('code-comparison.csv',comparisons),('attempts.csv',attempts),('selected-calls.csv',examples),('shared-bodies.csv',shared),('caller-context-measurements.csv',context_metrics),('visibility.csv',visibility)]
 tables.extend((f'variant-{v}-cases.csv',rows) for v,rows in by.items())
 for name,rows in tables:
  with (HERE/name).open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=rows[0].keys(),lineterminator='\n');w.writeheader();w.writerows(rows)
  assert (HERE/name).stat().st_size<=1000000
 print(f'{len(native):,} native cases; {len(cases):,} final BPF comparisons; {sum(int(c["reads"]) for c in cases):,} ordered reads; {sum(int(c["callee_calls"]) for c in cases):,} source-call arguments; zero errors')
if __name__=='__main__':main()
