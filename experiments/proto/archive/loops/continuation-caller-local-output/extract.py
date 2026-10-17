#!/usr/bin/env python3
"""Compare saved caller-local objects, original loads and external effects."""
import argparse,csv,gzip,io,json,re,struct,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent

def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);p.add_argument('--attempts-prefix',type=Path,required=True);args=p.parse_args();raw=args.raw
 def blob(name):return gzip.decompress((raw/(name+'.gz')).read_bytes())
 def read(name):return blob(name).decode()
 def table(name):return list(csv.DictReader(io.StringIO(read(name))))
 assert all(read(mode+'/control.rc').strip()=='0' for mode in ('native','compiled'))
 native=table('native/cases.csv');cases=table('compiled/cases.csv');admissions=table('compiled/admission.csv');handoffs=table('compiled/handoffs.csv');by={v:[r for r in cases if int(r['variant'])==v] for v in (101,116,201,216)}
 assert len(native)==125 and len(cases)==500 and all(len(r)==125 for r in by.values())
 expectedWrong=2*sum(int(n['result'])==0 and int(n['value'])!=0 for n in native)
 assert table('compiled/verdict.csv')==[dict(cases='500',correct_comparisons='250',expected_value_mismatches=str(expectedWrong),errors='0')]
 assert all(r['errors']=='0' and r['calls']=='1' and int(r['stores'])==(2 if int(r['result']) else 3) and int(r['local_loads'])==int(int(r['result'])==0) for r in native)
 assert all(int(r[k])==0 for r in cases for k in r if k.endswith('_errors') or k=='errors')
 def streams(name,rows,compiled=False):
  data=blob(name);offset=0;out=[]
  for r in rows:
   h=struct.unpack_from('<8Q',data,offset);offset+=64;counts=tuple(int(r[k]) for k in ('reads','stores','calls','local_loads'))
   assert h==(int(r['id']),int(r['result'])&0xffffffff,int(r['value']),int(r['local_after'] if compiled else r['local_value']),*counts)
   vectors=[]
   for count,width in zip(counts,(1,4,3,2)):
    values=struct.unpack_from('<'+str(count*width)+'Q',data,offset);offset+=count*width*8;vectors.append(values if width==1 else tuple(values[i:i+width] for i in range(0,len(values),width)))
   out.append(tuple(vectors))
  assert offset==len(data);return out
 ns=streams('native/oracle.bin',native);actual=streams('compiled/events.bin',cases,True);storeRows=[];loadRows=[]
 for ident,(n,(reads,stores,calls,loads)) in enumerate(zip(native,ns)):
  assert int(n['id'])==ident and stores[0]==(0,0,0,0) and stores[1][0:3]==(0,int(n['local_value']),int(n['local_value'])) and stores[1][3]<=len(reads) and calls[0][2]==2147483647
  assert loads==(() if int(n['result']) else ((int(n['value']),len(reads)),))
  if not int(n['result']):assert stores[2]==(1,int(n['value']),int(n['value']),len(reads))
 for r,(reads,stores,calls,loads) in zip(cases,actual):
  ident=int(r['id']);n=native[ident];v=int(r['variant']);bad=v>=200 and int(n['result'])==0 and int(n['value'])!=0
  assert r['result']==n['result']==r['oracle_result'] and reads==ns[ident][0] and calls==ns[ident][2]
  wantedStores=list(ns[ident][1]);wantedLoads=ns[ident][3]
  if bad:wantedStores[2]=(1,0,0,wantedStores[2][3]);wantedLoads=((0,len(reads)),)
  assert stores==tuple(wantedStores) and loads==wantedLoads and int(r['expected_value_mismatch'])==int(bad)
  assert all(int(r[k])==int(not bad) for k in ('output_match','load_match','store_match'))
  assert int(r['value'])==(0 if bad else int(n['value'])) and int(r['local_after'])==(int(n['local_value']) if v<200 else 0)
  assert int(r['entries'])==int(r['pending'])+1
  if v%100==1:assert int(r['returned_handoffs'])==1
  for count,(kind,value,observed,readCount) in enumerate(stores):storeRows.append(dict(variant=v,id=ident,store=count,kind=kind,value=value,observed=observed,reads_before_store=readCount,native_match=int((kind,value,observed,readCount)==ns[ident][1][count])))
  for count,(value,readCount) in enumerate(loads):loadRows.append(dict(variant=v,id=ident,load=count,value=value,reads_before_load=readCount,native_value=int(n['value']),native_match=int(not bad)))
 for one,sixteen in ((101,116),(201,216)):
  for a,b in zip(by[one],by[sixteen]):assert all(a[k]==b[k] for k in ('id','result','value','local_after','reads','stores','calls','local_loads')) and int(b['pending'])==int(a['pending'])//16
 for r in handoffs:assert r['errors']=='0' and r['phase']=='2' and r['local_value']==r['oracle_local'] and r['output']==r['result']==str(0x2468ace013579bdf) and r['stores']=='2' and r['local_loads']=='0'
 assert len(handoffs)==sum(int(r['returned_handoffs']) for r in cases)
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
  metrics.append(dict(variant=v,retain_local_object=int(v<200),steps_per_entry=v%100,rc=0,instructions=row['instructions'],jit_bytes=row['jit_bytes'],processed=processed,limit=limit,total_states=totalStates,peak_states=peak,max_states_per_insn=maximum,parent_own_bytes=own,parent_total_bytes=total,child_bytes=size,output_bytes=8,map_bytes=row['map_bytes'],independent_parent=1,independent_child=1,raw=str(raw)));layout.append(dict(variant=v,caller_bytes=own,child_offset=start,child_bytes=size,total_bytes=total,output_argument=2,output_bytes=8,extra_argument_word=6,child_spill_start_word=7,local_radix_offset=48,local_value_offset=56,parent_spill_start_word=8,returned_phase=2,done_phase=3,source_limit=2147483647))
  assert 'local_object,0,32,48' in shape and 'local_object,1,64,56' in shape and 'record_addresses,45' in shape and 'call_return_phase,2' in shape and 'parent_done_phase,3' in shape
  rs=by[v];execution.append(dict(variant=v,cases=len(rs),numeric_result_matches=len(rs),output_matches=sum(int(r['output_match']) for r in rs),load_matches=sum(int(r['load_match']) for r in rs),store_history_matches=sum(int(r['store_match']) for r in rs),reads=sum(int(r['reads']) for r in rs),stores=sum(int(r['stores']) for r in rs),calls=sum(int(r['calls']) for r in rs),local_loads=sum(int(r['local_loads']) for r in rs),source_entries=sum(int(r['entries']) for r in rs),pending=sum(int(r['pending']) for r in rs),maximum_pending=max(int(r['pending']) for r in rs),returned_handoffs=sum(int(r['returned_handoffs']) for r in rs),completed_entries=len(rs)*3,errors=0,raw=str(raw)))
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
 attempts=[]
 reasons={1:'runner launched before controller source existed; no build or KVM',2:'reader compilation rejected missing C struct tag; no KVM',3:'fixed local classified by LLVM entry-block static-alloca test after cloning; no KVM',4:'license symbol shared its section name; BPF assembler rejected; no KVM'}
 for attempt,reason in reasons.items():
  failed=Path(str(args.attempts_prefix)+f'-{attempt:02d}');assert not (failed/'native').exists() and (failed/'failure.log.gz').exists()
  attempts.append(dict(attempt=attempt,native_rc='not_run',compiled_rc='not_run',cases=0,errors='not_measured',diagnostic=reason,raw=str(failed)))
 attempts.append(dict(attempt=5,native_rc=0,compiled_rc=0,cases=500,errors=0,diagnostic='separate native and compiled KVM; original local stores/loads and explicit child-return handoffs compared',raw=str(raw)))
 tables=[('attempts.csv',attempts),('measurements.csv',metrics),('execution.csv',execution),('native.csv',native),('stores.csv',storeRows),('local-loads.csv',loadRows),('handoffs.csv',handoffs),('functions.csv',functions),('btf-fields.csv',fields),('frame-layout.csv',layout),('code-comparison.csv',comparison)];tables.extend((f'variant-{v}-cases.csv',rs) for v,rs in by.items())
 for name,rs in tables:
  with (HERE/name).open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=rs[0].keys(),lineterminator='\n');w.writeheader();w.writerows(rs)
  assert (HERE/name).stat().st_size<=1000000
 print(f'250 correct comparisons; {expectedWrong} expected negative output/load mismatches; all 500 numeric results and read/call streams match; zero unexpected errors')
 print(json.dumps(dict(measurements=metrics,execution=execution),indent=2))
if __name__=='__main__':main()
