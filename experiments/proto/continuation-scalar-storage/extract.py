#!/usr/bin/env python3
"""Compare wide and original-width scalar storage across repeated Linux parser calls."""
import argparse,csv,gzip,io,json,re,struct,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent

def elf(data):
 start=struct.unpack_from('<Q',data,40)[0];width,count,_=struct.unpack_from('<3H',data,58);hs=[struct.unpack_from('<IIQQQQIIQQ',data,start+i*width) for i in range(count)];sym=next(h for h in hs if h[1]==2);ss=hs[sym[6]];strings=data[ss[4]:ss[4]+ss[5]];symbols=[];functions={}
 for i in range(sym[4],sym[4]+sym[5],sym[9]):
  offset,info,other,section,value,length=struct.unpack_from('<IBBHQQ',data,i);name=strings[offset:].split(b'\0',1)[0].decode();symbols.append(name)
  if info&15==2 and section and section<len(hs):
   h=hs[section];functions[name]=(info>>4,other&3,section,value,data[h[4]+value:h[4]+value+length])
 calls=[]
 for h in hs:
  if h[1]!=9:continue
  for i in range(h[4],h[4]+h[5],h[9]):
   offset,info=struct.unpack_from('<QQ',data,i)
   if info&0xffffffff!=10:continue
   for caller,f in functions.items():
    if h[7]==f[2] and f[3]<=offset<f[3]+len(f[4]):
     assert f[4][offset-f[3]]==0x85;calls.append((caller,symbols[info>>32],offset-f[3]))
 return functions,calls

def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);a=p.parse_args();raw=a.raw
 def blob(name):return gzip.decompress((raw/(name+'.gz')).read_bytes())
 def read(name):return blob(name).decode()
 def table(name):return list(csv.DictReader(io.StringIO(read(name))))
 assert all(read(mode+'/control.rc').strip()=='0' for mode in ('native','compiled'))
 native=table('native/cases.csv');cases=table('compiled/cases.csv');entries=table('compiled/entries.csv');admissions=table('compiled/admission.csv')
 assert len(native)==62 and len(cases)==496 and all(r['errors']=='0' for r in native+cases+entries)
 assert table('compiled/verdict.csv')==[dict(comparisons='496',correct_comparisons='496',wrong_returns='0',wrong_outputs='0',errors='0')]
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
  v,ident=int(r['variant']),int(r['id']);n=native[ident];reads,stores,calls,loads=stream
  assert stream==ns[ident] and len(calls)==2 and calls[0][0] in (0,1) and calls[0][3]==0 and calls[1][0]==2 and calls[1][3]==2147483647
  assert int(r['entries'])==int(r['pending'])+1 and r['oracle_result']==n['result'] and r['oracle_value']==n['value'] and r['result']==n['result'] and r['value']==n['value']
  assert r['return_match']==r['output_match']==r['store_match']==r['load_match']=='1'
  assert [e[0] for e in stores[:3]]==[0,1,1] and stores[0][2]==stores[1][2]==0
  if len(loads):
   assert [e[0] for e in loads]==[1,0] and loads[0][1]==loads[1][1] and stores[3][0]==0 and stores[3][2]==loads[0][1]
  if int(n['result'])==0:
   assert stores[-1][0]==2 and stores[-1][2]==int(n['value'])
   expectedValue=loads[-1][1] if calls[0][0]==1 else (-loads[-1][1])&0xffffffffffffffff;assert expectedValue==int(n['value'])
  for i,e in enumerate(stores):
   assert e[2]==e[3] and e[1]==64
   storeRows.append(dict(variant=v,sequence=int(r['sequence']),id=ident,site=calls[0][0],store=i,kind=e[0],bits=e[1],value=e[2],observed=e[3],reads_before=e[4]))
  for i,e in enumerate(loads):loadRows.append(dict(variant=v,sequence=int(r['sequence']),id=ident,site=calls[0][0],load=i,level=e[0],value=e[1],reads_before=e[2],native_match=1))
  indexed[(v,int(r['sequence']),ident)]=(r,stream)
 # Track source stores only; no source or BPF instruction interpretation.
 states={};selected=[]
 for r in entries:
  key=(int(r['variant']),int(r['sequence']),int(r['id']));case,(reads,stores,calls,loads)=indexed[key];state=states.setdefault(key,dict(entry=0,store=0,load=0,reads=0,local=[0,0xcdcdcdcdcdcdcdcd],output=0x2468ace013579bdf))
  state['entry']+=1;assert int(r['entry'])==state['entry'];state['reads']+=int(r['reads_added'])
  for _ in range(int(r['stores_added'])):
   e=stores[state['store']];state['store']+=1
   if e[0]<2:state['local'][e[0]]=e[2]
   else:state['output']=e[2]
  state['load']+=int(r['loads_added'])
  assert int(r['outer_local'])==state['local'][0] and int(r['inner_local'])==state['local'][1] and int(r['output'])==state['output']
  assert (int(r['status'])==0)==(int(r['outer_phase']) in (1,2,3,4))
  site=calls[0][0];assert int(r['outer_phase']) in ((2,3,5) if site==0 else (1,4,5)) and int(r['inner_phase']) in (1,2,3) and int(r['leaf_phase']) in (1,2)
  if int(r['stores_added']) or int(r['loads_added']) or int(r['outer_phase']) in (3,4) or int(r['inner_phase'])==2:selected.append(r)
 for key,state in states.items():
  r,(reads,stores,calls,loads)=indexed[key];assert state['entry']==int(r['entries'])+3 and state['store']==len(stores) and state['load']==len(loads) and state['reads']==len(reads)
 work=raw/'btf-report-work';work.mkdir(exist_ok=True);source=(HERE/'btf-layout.cpp').read_bytes();(work/'btf-layout.cpp').write_bytes(source);(raw/'btf-layout.cpp.gz').write_bytes(gzip.compress(source));root=HERE.parents[2]
 argv=['clang++-18','-O2','-std=c++17','-Wall','-Wextra','-Werror','-static','-I',str(root/'kernel/tools/lib'),'-I',str(root/'kernel/tools/include'),str(work/'btf-layout.cpp'),'/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a','-lelf','-lz','-lzstd','-o',str(work/'btf-layout')]
 b=subprocess.run(argv,capture_output=True);(raw/'btf-layout-build.log.gz').write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=b.returncode)).encode()+b'\n'+b.stdout+b.stderr));b.check_returncode()
 metrics=[];execution=[];fields=[];functions=[];layouts=[];exclusive=[];callRows=[];initializers=[];summaries=[];storage=[]
 for r in admissions:
  v=int(r['variant']);assert r['rc']=='0';obj=work/f'{v}.o';obj.write_bytes(blob(f'{v}.o'));out=work/f'{v}-functions.csv';argv=[str(work/'btf-layout'),str(obj),str(out)];b=subprocess.run(argv,capture_output=True);(raw/f'btf-{v}.log.gz').write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=b.returncode)).encode()+b'\n'+b.stdout+b.stderr));b.check_returncode();fs=list(csv.DictReader(io.StringIO(b.stdout.decode())));fn=list(csv.DictReader(io.StringIO(out.read_text())));assert all(row['linkage']=='1' for row in fn);functions.extend(dict(variant=v,**row) for row in fn);fields.extend(dict(variant=v,**row) for row in fs)
  childBytes=232 if v>=200 else 272;innerBytes=128+childBytes;total=136+innerBytes;shape=read(f'shape-{v}.log');parent=[tuple(map(int,match)) for match in re.findall(r'parent_layout,(\d+),(\d+),(\d+)',shape)];assert parent==[(128,innerBytes,1),(136,total,2)]
  pair=re.search(r'exclusive_pair,parser_outer,(\d+),(\d+),(\d+),(\d+),(\d+),(\d+)',shape);assert tuple(map(int,pair.groups()))==(0,1,0,0,1,1);exclusive.append(dict(variant=v,caller='parser_outer',site_a=0,site_b=1,a_reaches_b=0,b_reaches_a=0,same_callee=1,shared=1))
  records=[tuple(map(int,row)) for row in re.findall(r'call_frame,_kstrtoull,(\d+),(\d+)',shape)];assert records==[(136,innerBytes),(136,innerBytes)]
  init=[(caller,callee,*map(int,(site,words,clear,args,mode))) for caller,callee,site,words,clear,args,mode in re.findall(r'child_initialization,([^,]+),([^,]+),(\d+),(\d+),(\d+),(\d+),(\d+)',shape)]
  assert init==[('parser_inner','_parse_integer_limit',0,childBytes//8,1,3,1),('parser_outer','_kstrtoull',0,innerBytes//8,1,2,1),('parser_outer','_kstrtoull',1,innerBytes//8,1,2,1)]
  for caller,callee,site,words,clear,args,mode in init:initializers.append(dict(variant=v,caller=caller,callee=callee,site=site,record_words=words,clearing_stores=clear,argument_stores=args,minimal=mode))
  sf=[(name,*map(int,(word,need,writes))) for name,word,need,writes in re.findall(r'initialization_field,([^,]+),(\d+),(\d+),(\d+)',shape)]
  for name in ('parser_child','parser_inner'):
   assert {word for function,word,need,writes in sf if function==name and need}==({1,2,4,6} if name=='parser_child' else {1,2,4})
  for name,word,need,writes in sf:summaries.append(dict(variant=v,function=name,word=word,byte_offset=word*8,read_before_write_bytes=need,guaranteed_completion_write_bytes=writes))
  st=[(name,*map(int,row)) for name,*row in re.findall(r'scalar_storage_field,([^,]+),(\d+),(\d+),(\d+),(\d+),(\d+),(\d+)',shape)]
  assert len(st)==34
  for name,slot,old,offset,sourceBits,bits,pointer in st:
   assert bits==(64 if v<200 or slot<7 or pointer else max(8,sourceBits)) and offset%(bits//8)==0
   bf=[row for row in fs if row['function']==name and row['argument']=='1' and row['field']==f'slot{slot}'];assert len(bf)==1 and int(bf[0]['byte_offset'])==offset and int(bf[0]['storage_bits'])==bits
   storage.append(dict(variant=v,function=name,slot=slot,old_offset=old,offset=offset,source_bits=sourceBits,storage_bits=bits,pointer=pointer))
  log=read(f'compiled/{v}-verifier.log');stats=re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',log);processed,limit,maximum,totalStates,peak=map(int,stats[-1]);assert limit==1000000
  expected={'parser_outer':total,'parser_inner':innerBytes,'parser_child':childBytes}
  if v%100==16:expected['outer_group_16']=total
  for name,record in expected.items():
   assert f"('{name}') is safe for any args" in log and {row['record_bytes'] for row in fs if row['function']==name and row['argument']=='1'}=={str(record)} and {row['record_bytes'] for row in fs if row['function']==name and row['argument']=='2'}=={'8'}
   assert re.search(r'Validating '+name+r'\(\).*?R1=mem_or_null\([^\n]*sz='+str(record)+r'\).*?R2=mem_or_null\([^\n]*sz=8\)',log,re.S)
  for name in ('probe_read','probe_store64','probe_call','probe_local_load'):assert f"('{name}') is safe for any args" in log
  syms,ecalls=elf(blob(f'{v}.o'));assert sum(caller=='parser_outer' and callee=='parser_inner' for caller,callee,_ in ecalls)==2
  assert sum(caller=='parser_inner' and callee=='parser_child' for caller,callee,_ in ecalls)==1
  for caller,callee,offset in ecalls:callRows.append(dict(variant=v,caller=caller,callee=callee,byte_offset=offset))
  metrics.append(dict(variant=v,compact_scalars=int(v>=200),steps_per_entry=v%100,instructions=r['instructions'],jit_bytes=r['jit_bytes'],processed=processed,limit=limit,total_states=totalStates,peak_states=peak,max_states_per_insn=maximum,outer_own_bytes=136,inner_own_bytes=128,child_bytes=childBytes,total_bytes=total,child_records=1,clearing_stores_per_invocation=2,argument_stores_per_invocation=5,output_bytes=8,map_bytes=r['map_bytes'],emitted_inner_call_sites=2,raw=str(raw)))
  rows=[row for row in cases if int(row['variant'])==v]
  for sequence in (0,1):
   rs=[row for row in rows if int(row['sequence'])==sequence];assert [int(row['id']) for row in rs]==list(range(62))[::1 if sequence==0 else -1]
   execution.append(dict(variant=v,sequence=sequence,calls=len(rs),matches=len(rs),reads=sum(int(row['reads']) for row in rs),stores=sum(int(row['stores']) for row in rs),source_calls=sum(int(row['calls']) for row in rs),local_loads=sum(int(row['loads']) for row in rs),source_entries=sum(int(row['entries']) for row in rs),pending=sum(int(row['pending']) for row in rs),inner_return_snapshots=sum(int(row['inner_returns']) for row in rs),outer_return_snapshots=sum(int(row['outer_returns']) for row in rs),completed_entries=len(rs)*3,retained_child_invocations=len(rs)-(1 if sequence==0 else 0),errors=0))
  for site,(offset,size) in enumerate(records):layouts.append(dict(variant=v,site=site,outer_bytes=136,inner_offset=offset,inner_own_bytes=128,leaf_offset=offset+128,leaf_bytes=childBytes,total_bytes=total,outer_local_offset=48,inner_local_offset=offset+56,output_bits=64,poll_phase=2 if site==0 else 1,returned_phase=3 if site==0 else 4,done_phase=5))
 assert sum(int(r['entries'])+3 for r in cases)==len(entries)
 comparison=[]
 for a,b in ((101,201),(116,216)):
  sa,_=elf(blob(f'{a}.o'));sb,_=elf(blob(f'{b}.o'));assert sa.keys()==sb.keys()
  for name,one in sa.items():
   two=sb[name];assert one[:2]==two[:2]==(1,0);same=one[4]==two[4];assert same==(name!='parser_child');comparison.append(dict(full=a,minimal=b,function=name,full_bytes=len(one[4]),minimal_bytes=len(two[4]),body_equal=int(same),elf_binding=1,elf_visibility=0))
 attempts=[dict(attempt=1,native_rc='not-run',compiled_rc='not-run',comparisons=0,errors='interrupted',diagnostic='turn interrupted after shaping; no KVM output',raw=str(raw).removesuffix('03')+'01'),dict(attempt=2,native_rc=0,compiled_rc=0,comparisons=496,errors=0,diagnostic='completed separate native/BPF KVM while tool session was lost to steering',raw=str(raw).removesuffix('03')+'02'),dict(attempt=3,native_rc=0,compiled_rc=0,comparisons=496,errors=0,diagnostic='repeat launched before recovering attempt 02 completion; same compiler and corpus',raw=str(raw))]
 tables=[('measurements.csv',metrics),('execution.csv',execution),('native.csv',native),('cases.csv',cases),('stores.csv',storeRows),('local-loads.csv',loadRows),('selected-entries.csv',selected),('functions.csv',functions),('btf-fields.csv',fields),('frame-layout.csv',layouts),('code-comparison.csv',comparison),('exclusive-pairs.csv',exclusive),('call-sites.csv',callRows),('attempts.csv',attempts),('initializers.csv',initializers),('initialization-fields.csv',summaries),('scalar-storage.csv',storage)]
 for name,rows in tables:
  with (HERE/name).open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=rows[0].keys(),lineterminator='\n');w.writeheader();w.writerows(rows)
  assert (HERE/name).stat().st_size<=1000000
 print(json.dumps(dict(native_cases=len(native),comparisons=len(cases),entries=len(entries),measurements=metrics,execution=execution),indent=2))
if __name__=='__main__':main()
