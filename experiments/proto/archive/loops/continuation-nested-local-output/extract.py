#!/usr/bin/env python3
"""Compare nested source effects with the separately executed Linux oracle."""
import argparse,csv,gzip,io,json,re,struct,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent

def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);a=p.parse_args();raw=a.raw
 def blob(name):return gzip.decompress((raw/(name+'.gz')).read_bytes())
 def read(name):return blob(name).decode()
 def table(name):return list(csv.DictReader(io.StringIO(read(name))))
 assert all(read(mode+'/control.rc').strip()=='0' for mode in ('native','compiled'))
 native=table('native/cases.csv');cases=table('compiled/cases.csv');entries=table('compiled/entries.csv');admissions=table('compiled/admission.csv')
 assert len(native)==44 and len(cases)==176 and all(r['errors']=='0' for r in native+cases+entries)
 assert table('compiled/verdict.csv')==[dict(comparisons='176',correct_comparisons='88',wrong_returns='34',wrong_outputs='34',errors='0')]
 def streams(name,rows):
  data=blob(name);offset=0;out=[]
  for r in rows:
   h=struct.unpack_from('<7Q',data,offset);offset+=56;counts=tuple(int(r[k]) for k in ('reads','stores','calls','loads'));assert h==(int(r['id']),int(r['result'])&0xffffffff,int(r['value']),*counts)
   vectors=[]
   for count,width in zip(counts,(1,5,4,3)):
    values=struct.unpack_from('<'+str(count*width)+'Q',data,offset);offset+=count*width*8;vectors.append(values if width==1 else tuple(values[i:i+width] for i in range(0,len(values),width)))
   out.append(tuple(vectors))
  assert offset==len(data);return out
 ns=streams('native/oracle.bin',native);bs=streams('compiled/events.bin',cases);indexed={};storeRows=[];loadRows=[]
 for r,stream in zip(cases,bs):
  v,ident=int(r['variant']),int(r['id']);n=native[ident];reads,stores,calls,loads=stream;nr,nst,nca,nlo=ns[ident]
  assert reads==nr and calls==nca and len(calls)==2 and calls[0][0]==0 and calls[0][3]==0 and calls[1][0]==1 and calls[1][3]==2147483647
  assert int(r['entries'])==int(r['pending'])+1 and r['oracle_result']==n['result'] and r['oracle_value']==n['value']
  if v<200:assert stream==ns[ident] and r['return_match']==r['output_match']==r['store_match']==r['load_match']=='1'
  else:
   # Retain every original 64-bit store. Only the transport truncation and
   # the original outer check/load/final store can differ from Linux.
   assert [e for e in stores if e[1]==64]==[e for e in nst if e[1]==64]
   assert [e for e in loads if e[0]==1]==[e for e in nlo if e[0]==1]
   assert [e for e in loads if e[0]==0]==[(kind,value&0xffffffff,count) for kind,value,count in nlo if kind==0]
   outer=[e for e in nlo if e[0]==0];wide=bool(outer and outer[0][1]>0xffffffff)
   assert int(r['return_match'])==int(r['output_match'])==int(not wide)
   if wide:
    assert int(r['result'])==0 and int(r['value'])==outer[0][1]&0xffffffff and int(n['result'])==-34
    assert stores[-1]==(2,32,outer[0][1]&0xffffffff,outer[0][1]&0xffffffff,len(reads))
   else:assert stores==nst and loads==nlo
  assert int(r['store_match'])==int(stores==nst) and int(r['load_match'])==int(loads==nlo)
  for i,e in enumerate(stores):
   assert e[2]==e[3] and e[1]==(32 if e[0]==2 else 64)
   storeRows.append(dict(variant=v,id=ident,store=i,kind=e[0],bits=e[1],value=e[2],observed=e[3],reads_before=e[4]))
  for i,e in enumerate(loads):loadRows.append(dict(variant=v,id=ident,load=i,level=e[0],value=e[1],native_value=nlo[i][1],reads_before=e[2],match=int(e==nlo[i])))
  indexed[(v,ident)]=(r,stream)
 # Entry observations include two independent source locals. Track actual
 # source stores; the negative compiler control narrows the outer local
 # exactly after the inner call returns, before the outer load and check.
 states={};selected=[]
 for r in entries:
  key=(int(r['variant']),int(r['id']));case,(reads,stores,calls,loads)=indexed[key];state=states.setdefault(key,dict(entry=0,store=0,load=0,reads=0,local=[0,0],output=0x13579bdf))
  state['entry']+=1;assert int(r['entry'])==state['entry'];state['reads']+=int(r['reads_added'])
  for _ in range(int(r['stores_added'])):
   e=stores[state['store']];state['store']+=1
   if e[0]<2:state['local'][e[0]]=e[2]
   else:state['output']=e[2]
  # Returning to the caller executes the generated narrowing on negative
  # forms even if the source check then takes its failure path.
  if key[0]>=200 and int(r['outer_phase'])==3:state['local'][0]&=0xffffffff
  for _ in range(int(r['loads_added'])):state['load']+=1
  assert int(r['outer_local'])==state['local'][0] and int(r['inner_local'])==state['local'][1] and int(r['output'])==state['output']
  assert (int(r['status'])==0)==(int(r['outer_phase']) in (1,2))
  if int(r['stores_added']) or int(r['loads_added']) or int(r['outer_phase'])==2 or int(r['inner_phase'])==2:selected.append(r)
 for key,state in states.items():
  r,(reads,stores,calls,loads)=indexed[key];assert state['entry']==int(r['entries'])+3 and state['store']==len(stores) and state['load']==len(loads) and state['reads']==len(reads)
 work=raw/'btf-report-work';work.mkdir(exist_ok=True);source=(HERE / 'btf-layout.cpp').read_bytes();(work/'btf-layout.cpp').write_bytes(source);(raw/'btf-layout.cpp.gz').write_bytes(gzip.compress(source));root=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file())
 argv=['clang++-18','-O2','-std=c++17','-Wall','-Wextra','-Werror','-static','-I',str(root/'kernel/tools/lib'),'-I',str(root/'kernel/tools/include'),str(work/'btf-layout.cpp'),'/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a','-lelf','-lz','-lzstd','-o',str(work/'btf-layout')]
 b=subprocess.run(argv,capture_output=True);(raw/'btf-layout-build.log.gz').write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=b.returncode)).encode()+b'\n'+b.stdout+b.stderr));b.check_returncode()
 metrics=[];execution=[];fields=[];functions=[];layouts=[]
 for r in admissions:
  v=int(r['variant']);assert r['rc']=='0';obj=work/f'{v}.o';obj.write_bytes(blob(f'{v}.o'));out=work/f'{v}-functions.csv';argv=[str(work/'btf-layout'),str(obj),str(out)];b=subprocess.run(argv,capture_output=True);(raw/f'btf-{v}.log.gz').write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=b.returncode)).encode()+b'\n'+b.stdout+b.stderr));b.check_returncode();fs=list(csv.DictReader(io.StringIO(b.stdout.decode())));functions.extend(dict(variant=v,**row) for row in csv.DictReader(io.StringIO(out.read_text())));fields.extend(dict(variant=v,**row) for row in fs)
  shape=read(f'shape-{v}.log');parent=[tuple(map(int,match)) for match in re.findall(r'parent_layout,(\d+),(\d+),(\d+)',shape)];assert parent==[(128,400,1),(104,504,1)] and 'source_output,2,1,4' in shape and 'local_object,0,64,48' in shape
  log=read(f'compiled/{v}-verifier.log');stats=re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',log);processed,limit,maximum,totalStates,peak=map(int,stats[-1]);assert limit==1000000
  expected={'parser_outer':(504,4),'parser_inner':(400,8),'parser_child':(272,8)}
  if v%100==16:expected['outer_group_16']=(504,4)
  for name,(record,output) in expected.items():
   assert f"('{name}') is safe for any args" in log and {row['record_bytes'] for row in fs if row['function']==name and row['argument']=='1'}=={str(record)} and {row['record_bytes'] for row in fs if row['function']==name and row['argument']=='2'}=={str(output)}
   assert re.search(r'Validating '+name+r'\(\).*?R1=mem_or_null\([^\n]*sz='+str(record)+r'\).*?R2=mem_or_null\([^\n]*sz='+str(output)+r'\)',log,re.S)
  for name in ('probe_read','probe_store64','probe_store32','probe_call','probe_local_load'):assert f"('{name}') is safe for any args" in log
  metrics.append(dict(variant=v,preserve_full_width=int(v<200),steps_per_entry=v%100,instructions=r['instructions'],jit_bytes=r['jit_bytes'],processed=processed,limit=limit,total_states=totalStates,peak_states=peak,max_states_per_insn=maximum,outer_own_bytes=104,inner_own_bytes=128,child_bytes=272,total_bytes=504,outer_output_bytes=4,inner_output_bytes=8,map_bytes=r['map_bytes'],raw=str(raw)))
  rows=[row for row in cases if int(row['variant'])==v];execution.append(dict(variant=v,calls=len(rows),return_matches=sum(int(row['return_match']) for row in rows),output_matches=sum(int(row['output_match']) for row in rows),store_matches=sum(int(row['store_match']) for row in rows),load_matches=sum(int(row['load_match']) for row in rows),reads=sum(int(row['reads']) for row in rows),stores=sum(int(row['stores']) for row in rows),source_calls=sum(int(row['calls']) for row in rows),local_loads=sum(int(row['loads']) for row in rows),source_entries=sum(int(row['entries']) for row in rows),pending=sum(int(row['pending']) for row in rows),inner_return_snapshots=sum(int(row['inner_returns']) for row in rows),outer_return_snapshots=sum(int(row['outer_returns']) for row in rows),completed_entries=len(rows)*3,errors=0))
  layouts.append(dict(variant=v,outer_bytes=104,inner_offset=104,inner_bytes=128,leaf_offset=232,leaf_bytes=272,total_bytes=504,outer_local_offset=48,inner_local_offset=160,outer_output_bits=32,inner_output_bits=64,returned_phase=2,done_phase=3))
 assert sum(int(r['entries'])+3 for r in cases)==len(entries)
 def symbols(data):
  start=struct.unpack_from('<Q',data,40)[0];width,count,_=struct.unpack_from('<3H',data,58);hs=[struct.unpack_from('<IIQQQQIIQQ',data,start+i*width) for i in range(count)];sym=next(h for h in hs if h[1]==2);ss=hs[sym[6]];strings=data[ss[4]:ss[4]+ss[5]];out={}
  for i in range(sym[4],sym[4]+sym[5],sym[9]):
   name,info,other,section,value,length=struct.unpack_from('<IBBHQQ',data,i)
   if info&15==2 and section and section<len(hs):
    h=hs[section];name=strings[name:].split(b'\0',1)[0].decode();out[name]=(info>>4,other&3,data[h[4]+value:h[4]+value+length])
  return out
 comparison=[]
 for a,b in ((101,201),(116,216)):
  sa=symbols(blob(f'{a}.o'));sb=symbols(blob(f'{b}.o'));assert sa.keys()==sb.keys()
  for name,one in sa.items():
   two=sb[name];assert one[:2]==two[:2]==(1,0);same=one[2]==two[2];assert same==(name!='parser_outer');comparison.append(dict(correct=a,negative=b,function=name,correct_bytes=len(one[2]),negative_bytes=len(two[2]),body_equal=int(same),elf_binding=1,elf_visibility=0))
 attempts=[dict(attempt=1,native_rc=0,compiled_rc=0,comparisons=176,errors=0,diagnostic='first builds; separate native and stock BPF KVM guests; source effects and memory guards pass',raw=str(raw))]
 tables=[('measurements.csv',metrics),('execution.csv',execution),('native.csv',native),('cases.csv',cases),('stores.csv',storeRows),('local-loads.csv',loadRows),('selected-entries.csv',selected),('functions.csv',functions),('btf-fields.csv',fields),('frame-layout.csv',layouts),('code-comparison.csv',comparison),('attempts.csv',attempts)]
 for name,rows in tables:
  with (HERE/name).open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=rows[0].keys(),lineterminator='\n');w.writeheader();w.writerows(rows)
  assert (HERE/name).stat().st_size<=1000000
 print(json.dumps(dict(native_cases=len(native),comparisons=len(cases),entries=len(entries),measurements=metrics,execution=execution),indent=2))
if __name__=='__main__':main()
