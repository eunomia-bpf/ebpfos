#!/usr/bin/env python3
"""Compare isolated source calls and replay observed interleavings of local stores."""
import argparse,csv,gzip,io,json,re,struct,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent

def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);args=p.parse_args();raw=args.raw
 def blob(name):return gzip.decompress((raw/(name+'.gz')).read_bytes())
 def read(name):return blob(name).decode()
 def table(name):return list(csv.DictReader(io.StringIO(read(name))))
 assert all(read(mode+'/control.rc').strip()=='0' for mode in ('native','compiled'))
 native=table('native/cases.csv');cases=table('compiled/cases.csv');admissions=table('compiled/admission.csv');entries=table('compiled/entries.csv');by={v:[r for r in cases if int(r['variant'])==v] for v in (101,116,201,216)}
 assert len(native)==16 and len(cases)==256 and len(entries)==25000 and all(len(r)==64 for r in by.values())
 assert table('compiled/verdict.csv')==[dict(cases='256',correct_comparisons='128',wrong_outputs='64',destination_mismatches='64',cross_writes='64',other_mutations='58',errors='0')]
 assert all(r['errors']=='0' and r['calls']=='1' and int(r['stores'])==(2 if int(r['result']) else 3) and int(r['local_loads'])==int(int(r['result'])==0) for r in native)
 assert all(int(r[k])==0 for r in cases for k in r if k.endswith('_errors') or k=='errors')
 def streams(name,rows,compiled=False):
  data=blob(name);offset=0;out=[]
  for r in rows:
   h=struct.unpack_from('<8Q',data,offset);offset+=64;counts=tuple(int(r[k]) for k in ('reads','stores','calls','local_loads'))
   assert h==(int(r['id']),int(r['result'])&0xffffffff,int(r['value']),int(r['local_after'] if compiled else r['local_value']),*counts)
   vectors=[]
   for count,width in zip(counts,(1,6,3,2)):
    values=struct.unpack_from('<'+str(count*width)+'Q',data,offset);offset+=count*width*8;vectors.append(values if width==1 else tuple(values[i:i+width] for i in range(0,len(values),width)))
   out.append(tuple(vectors))
  assert offset==len(data);return out
 ns=streams('native/oracle.bin',native);actual=streams('compiled/events.bin',cases,True);indexed={};storeRows=[];loadRows=[]
 for ident,(n,(reads,stores,calls,loads)) in enumerate(zip(native,ns)):
  assert int(n['id'])==ident and stores[0]==(0,0,0,0,1,0) and stores[1][:3]==(0,int(n['local_value']),int(n['local_value'])) and all(e[4:]==(1,0) for e in stores) and calls[0][2]==2147483647
  assert loads==(() if int(n['result']) else ((int(n['value']),len(reads)),))
  if not int(n['result']):assert stores[2][:4]==(1,int(n['value']),int(n['value']),len(reads))
 for r,stream in zip(cases,actual):
  v,schedule,pair,call,ident=map(lambda k:int(r[k]),('variant','schedule','pair','call','id'));n=native[ident];reads,stores,calls,loads=stream
  assert ident==pair*2+call and r['result']==r['oracle_result']==n['result'] and reads==ns[ident][0] and calls==ns[ident][2]
  assert len(stores)==len(ns[ident][1]) and len(loads)==len(ns[ident][3])
  assert int(r['entries'])==int(r['pending'])+1 and r['address_checks']==r['inactive_checks'] and int(r['address_checks'])==int(r['entries'])+3
  assert int(r['destination_mismatches'])==int(v>=200 and call==1) and int(r['cross_writes'])==int(v>=200 and call==1)
  assert int(r['output_match'])==int(r['value']==n['value']) and int(r['load_match'])==int(loads==ns[ident][3]) and int(r['store_values_match'])==int([e[:4] for e in stores]==[e[:4] for e in ns[ident][1]])
  if v<200:assert r['output_match']==r['load_match']==r['store_values_match']=='1' and int(r['local_after'])==int(n['local_value'])
  for i,e in enumerate(stores):
   assert e[0]==int(i==2) and e[2]==e[1] and e[3]==ns[ident][1][i][3] and e[4]==int(not(v>=200 and call==1 and i==1))
   if i<2:assert e[1]==ns[ident][1][i][1]
   storeRows.append(dict(variant=v,schedule=schedule,pair=pair,call=call,id=ident,store=i,kind=e[0],value=e[1],observed=e[2],reads_before_store=e[3],destination_match=e[4],other_local_at_store=e[5],native_values_match=int(e[:4]==ns[ident][1][i][:4])))
  for i,e in enumerate(loads):loadRows.append(dict(variant=v,schedule=schedule,pair=pair,call=call,id=ident,value=e[0],native_value=n['value'],reads_before_load=e[1],native_match=int(e==ns[ident][3][i])))
  indexed[(v,schedule,pair,call)]=(r,stream)
 # Replay only the observed source local stores in entry order. The native
 # callee supplies each parsed value; the compiler control selects its object.
 states={};selectedEntries=[];phaseCounts={};sums={}
 for r in entries:
  v,schedule,pair,call=map(lambda k:int(r[k]),('variant','schedule','pair','call'));key=(v,schedule,pair)
  state=states.setdefault(key,dict(local=[0x2468ace013579bdf]*2,output=[0x2468ace013579bdf]*2,phase=[0,0],stores=[0,0],loads=[0,0],entry=0))
  case,(_,stores,_,loads)=indexed[(*key,call)];other=1-call;n=native[pair*2+call];state['entry']+=1
  assert int(r['entry'])==state['entry'] and int(r['phase_before'])==state['phase'][call] and int(r['other_phase'])==state['phase'][other] and int(r['other_local_before'])==state['local'][other]
  before=state['local'][other];mismatches=0
  for _ in range(int(r['stores_added'])):
   i=state['stores'][call];e=stores[i];destination=0 if v>=200 and i==1 else call
   wanted=0 if i==0 else int(n['local_value']) if i==1 else state['local'][call]
   assert e[1]==e[2]==wanted and e[4]==int(destination==call)
   if i<2:state['local'][destination]=wanted
   else:state['output'][call]=wanted
   assert e[5]==state['local'][other];mismatches+=int(destination!=call);state['stores'][call]+=1
  for _ in range(int(r['loads_added'])):
   i=state['loads'][call];assert loads[i]==(state['local'][call],int(n['reads']));state['loads'][call]+=1
  changed=int(before!=state['local'][other]);assert r['errors']=='0' and int(r['destination_mismatches'])==mismatches and int(r['other_changed'])==int(r['expected_other_changed'])==changed
  assert int(r['other_local_after'])==state['local'][other] and int(r['local_after'])==state['local'][call] and int(r['output'])==state['output'][call]
  state['phase'][call]=int(r['phase_after']);assert (int(r['status'])==0)==(state['phase'][call] in (1,2))
  if mismatches:phaseCounts[state['phase'][other]]=phaseCounts.get(state['phase'][other],0)+1
  if mismatches or int(r['loads_added']) or (int(r['phase_after'])==2 and int(r['phase_before'])!=2):selectedEntries.append(r)
  k=(*key,call);old=sums.setdefault(k,[0,0,0]);old[0]+=1;old[1]+=mismatches;old[2]+=changed
 for key,state in states.items():
  assert state['phase']==[3,3]
  for call in range(2):
   r,(_,stores,_,loads)=indexed[(*key,call)];assert state['stores'][call]==len(stores) and state['loads'][call]==len(loads) and state['local'][call]==int(r['local_after']) and state['output'][call]==int(r['value'])
   assert sums[(*key,call)]==[int(r['entries'])+3,int(r['destination_mismatches']),int(r['other_mutations'])]
 assert phaseCounts=={0:3,1:21,2:24,3:16}
 work=raw/'btf-report-work';work.mkdir(exist_ok=True);src=(HERE / 'btf-layout.cpp').read_bytes();(work/'btf-layout.cpp').write_bytes(src);(raw/'btf-layout.cpp.gz').write_bytes(gzip.compress(src));root=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file())
 argv=['clang++-18','-O2','-std=c++17','-Wall','-Wextra','-Werror','-static','-I',str(root/'kernel/tools/lib'),'-I',str(root/'kernel/tools/include'),str(work/'btf-layout.cpp'),'/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a','-lelf','-lz','-lzstd','-o',str(work/'btf-layout')]
 b=subprocess.run(argv,capture_output=True);(raw/'btf-layout-build.log.gz').write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=b.returncode)).encode()+b'\n'+b.stdout+b.stderr));b.check_returncode();metrics=[];execution=[];fields=[];functions=[];layout=[]
 for row in admissions:
  v=int(row['variant']);assert row['rc']=='0';obj=work/f'{v}.o';obj.write_bytes(blob(f'{v}.o'));out=work/f'{v}-functions.csv';argv=[str(work/'btf-layout'),str(obj),str(out)];b=subprocess.run(argv,capture_output=True);(raw/f'btf-{v}.log.gz').write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=b.returncode)).encode()+b'\n'+b.stdout+b.stderr));b.check_returncode();fs=list(csv.DictReader(io.StringIO(b.stdout.decode())));nsf=list(csv.DictReader(io.StringIO(out.read_text())));fields.extend(dict(variant=v,**r) for r in fs);functions.extend(dict(variant=v,**r) for r in nsf);assert all(r['linkage']=='1' for r in nsf)
  shape=read(f'shape-{v}.log');own,total,children=map(int,re.search(r'parent_layout,(\d+),(\d+),(\d+)',shape).groups());start,size=map(int,re.search(r'call_frame,_parse_integer_limit,(\d+),(\d+)',shape).groups());assert (own,total,children,start,size)==(128,400,1,128,272)
  assert 'source_output,2,1,8' in shape and 'observed_source,parser_child,1,1,0' in shape
  log=read(f'compiled/{v}-verifier.log');stats=re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',log);processed,limit,maximum,totalStates,peak=map(int,stats[-1]);assert limit==1000000;expected={'parser_parent':400,'parser_child':272}
  if v%100==16:expected.update(parent_group_16=400)
  for name,bounds in expected.items():
   assert f"('{name}') is safe for any args" in log and {r['record_bytes'] for r in fs if r['function']==name and r['argument']=='1'}=={str(bounds)} and {r['record_bytes'] for r in fs if r['function']==name and r['argument']=='2'}=={'8'}
   assert re.search(r'Validating '+name+r'\(\).*?R1=mem_or_null\([^\n]*sz='+str(bounds)+r'\).*?R2=mem_or_null\([^\n]*sz=8\)',log,re.S)
  for name in ('probe_read','probe_store','probe_call','probe_local_load'):assert f"('{name}') is safe for any args" in log
  metrics.append(dict(variant=v,separate_local_destinations=int(v<200),steps_per_entry=v%100,rc=0,instructions=row['instructions'],jit_bytes=row['jit_bytes'],processed=processed,limit=limit,total_states=totalStates,peak_states=peak,max_states_per_insn=maximum,parent_own_bytes=own,parent_total_bytes=total,child_bytes=size,output_bytes=8,map_bytes=row['map_bytes'],independent_parent=1,independent_child=1,raw=str(raw)));layout.append(dict(variant=v,caller_bytes=own,child_offset=start,child_bytes=size,total_bytes=total,output_argument=2,output_bytes=8,extra_argument_word=6,child_spill_start_word=7,local_radix_offset=48,local_value_offset=56,parent_spill_start_word=8,returned_phase=2,done_phase=3,source_limit=2147483647))
  assert 'local_object,0,32,48' in shape and 'local_object,1,64,56' in shape and 'record_addresses,45' in shape and 'fixture_layout,550,1100,1101,64,457,8816' in shape
  for schedule in range(4):
   rs=[r for r in by[v] if int(r['schedule'])==schedule];execution.append(dict(variant=v,schedule=schedule,calls=len(rs),numeric_result_matches=len(rs),wrong_outputs=sum(1-int(r['output_match']) for r in rs),wrong_first_call_outputs=sum(1-int(r['output_match']) for r in rs if r['call']=='0'),wrong_second_call_outputs=sum(1-int(r['output_match']) for r in rs if r['call']=='1'),destination_mismatches=sum(int(r['destination_mismatches']) for r in rs),cross_writes=sum(int(r['cross_writes']) for r in rs),other_mutations=sum(int(r['other_mutations']) for r in rs),reads=sum(int(r['reads']) for r in rs),stores=sum(int(r['stores']) for r in rs),source_calls=sum(int(r['calls']) for r in rs),local_loads=sum(int(r['local_loads']) for r in rs),source_entries=sum(int(r['entries']) for r in rs),pending=sum(int(r['pending']) for r in rs),maximum_pending=max(int(r['pending']) for r in rs),returned_handoffs=sum(int(r['returned_handoffs']) for r in rs),address_checks=sum(int(r['address_checks']) for r in rs),inactive_checks=sum(int(r['inactive_checks']) for r in rs),completed_entries=len(rs)*3,errors=0,raw=str(raw)))
 def symbols(data):
  start=struct.unpack_from('<Q',data,40)[0];width,count,_=struct.unpack_from('<3H',data,58);hs=[struct.unpack_from('<IIQQQQIIQQ',data,start+i*width) for i in range(count)];sym=next(h for h in hs if h[1]==2);ss=hs[sym[6]];strings=data[ss[4]:ss[4]+ss[5]];out={}
  for i in range(sym[4],sym[4]+sym[5],sym[9]):
   name,info,other,section,value,length=struct.unpack_from('<IBBHQQ',data,i)
   if info&15==2 and section and section<len(hs):
    h=hs[section];name=strings[name:].split(b'\0',1)[0].decode();out[name]=(info>>4,other&3,data[h[4]+value:h[4]+value+length])
  return out
 comparison=[]
 for a,b in ((101,201),(116,216)):
  sa=symbols(blob(f'{a}.o'));sb=symbols(blob(f'{b}.o'))
  for name in ('parser_parent','parser_child','probe_read','probe_store','probe_call','probe_local_load'):
   one,two=sa[name],sb[name];assert one[:2]==two[:2]==(1,0);same=one[2]==two[2];assert same==(name!='parser_parent');comparison.append(dict(correct=a,negative=b,function=name,correct_bytes=len(one[2]),negative_bytes=len(two[2]),body_equal=int(same),elf_binding=1,elf_visibility=0))
 attempts=[dict(attempt=1,native_rc=0,compiled_rc=0,cases=256,errors=0,diagnostic='first build; separate native and BPF KVM; pointer-equality observations and whole-other-call checks pass',raw=str(raw))]
 phases=[dict(other_phase=phase,cross_writes=count) for phase,count in sorted(phaseCounts.items())]
 tables=[('attempts.csv',attempts),('measurements.csv',metrics),('execution.csv',execution),('native.csv',native),('stores.csv',storeRows),('local-loads.csv',loadRows),('selected-entries.csv',selectedEntries),('cross-write-phases.csv',phases),('functions.csv',functions),('btf-fields.csv',fields),('frame-layout.csv',layout),('code-comparison.csv',comparison)];tables.extend((f'variant-{v}-cases.csv',rs) for v,rs in by.items())
 for name,rs in tables:
  with (HERE/name).open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=rs[0].keys(),lineterminator='\n');w.writeheader();w.writerows(rs)
  assert (HERE/name).stat().st_size<=1000000
 print('128 correct call comparisons; 64 wrong outputs, 64 wrong destinations and 58 observed other-call mutations; 25000 entries replayed; zero unexpected errors')
 print(json.dumps(dict(measurements=metrics,execution=execution),indent=2))
if __name__=='__main__':main()
