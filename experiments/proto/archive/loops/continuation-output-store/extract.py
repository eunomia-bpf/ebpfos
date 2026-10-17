#!/usr/bin/env python3
"""Compare real source stores and completed re-entry with separate Linux."""
import argparse,csv,gzip,io,json,re,struct,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent

def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);p.add_argument('--failed',type=Path,required=True);args=p.parse_args();raw=args.raw
 def blob(name):return gzip.decompress((raw/(name+'.gz')).read_bytes())
 def read(name):return blob(name).decode()
 def table(name):return list(csv.DictReader(io.StringIO(read(name))))
 assert all(read(mode+'/control.rc').strip()=='0' for mode in ('native','compiled'))
 native=table('native/cases.csv');cases=table('compiled/cases.csv');resumes=table('compiled/resumes.csv');admissions=table('compiled/admission.csv');by={v:[r for r in cases if int(r['variant'])==v] for v in (101,116,201,216)}
 assert len(native)==624 and len(cases)==2496 and len(resumes)==14976 and all(len(r)==624 for r in by.values())
 assert table('compiled/verdict.csv')==[dict(cases='2496',initial_native_matches='2496',extra_negative_stores='3744',errors='0')]
 assert all(r['result']==r['observed_result']==r['reference_result'] and r['value']==r['observed_value']==r['reference_value'] and r['errors']=='0' for r in native)
 assert all(int(r[k])==0 for r in cases for k in r if k.endswith('_errors') or k=='errors')
 def streams(name,rows,stage='native'):
  data=blob(name);offset=0;out=[]
  for r in rows:
   h=struct.unpack_from('<7Q',data,offset);offset+=56;counts=(int(r['reads']) if stage=='native' else int(r['reads_before' if stage=='initial' else 'reads_after']),int(r['stores']) if stage=='native' else int(r['stores_before' if stage=='initial' else 'stores_after']),int(r['calls']));assert h==(int(r['id']),int(r['result']),int(r['value']),*counts,0);vectors=[]
   for count,width in zip(counts,(1,3,4)):
    values=struct.unpack_from('<'+str(count*width)+'Q',data,offset);offset+=count*width*8;vectors.append(values if width==1 else tuple(values[i:i+width] for i in range(0,len(values),width)))
   out.append(tuple(vectors))
  assert offset==len(data);return out
 ns=streams('native/oracle.bin',native);initial=streams('compiled/initial.bin',cases,'initial');actual=streams('compiled/events.bin',cases,'after');storeRows=[]
 for ident,(n,(reads,stores,calls)) in enumerate(zip(native,ns)):
  assert int(n['id'])==ident and n['stores']==n['calls']=='1';assert all(e>>8==i for i,e in enumerate(reads));assert stores==((int(n['value']),int(n['value']),len(reads)),) and calls==((0,int(n['base']),0x2468ace013579bdf,2147483647),)
 for r,first,last in zip(cases,initial,actual):
  ident=int(r['id']);n=native[ident];v=int(r['variant']);good=v<200;repeats=1 if good else 4;assert first==ns[ident] and r['result']==n['result']==r['oracle_result'] and r['value']==n['value']==r['oracle_value'] and int(r['extra_stores'])==(0 if good else 3) and int(r['expected_store_mismatch'])==int(not good)
  reads,stores,calls=last;assert reads==ns[ident][0]*repeats and calls==ns[ident][2];expectedStores=tuple((int(n['value']),int(n['value']),len(ns[ident][0])*i) for i in range(1,repeats+1));assert stores==expectedStores
  assert int(r['entries_initial'])==int(r['pending_initial'])+1 and r['parent_completed_entries']=='3'
  if good:assert r['child_completed_entries']=='3'
  for i,(value,observed,count) in enumerate(stores):storeRows.append(dict(variant=v,id=ident,store=i+1,value=value,observed_output=observed,reads_before_store=count,replayed=int(i>0)))
 grouped={v:[] for v in by}
 for r in resumes:
  v=int(r['variant']);ident=int(r['id']);n=native[ident];good=v<200;attempt=int(r['attempt']);assert r['errors']=='0' and r['status']=='1' and r['result']==n['result'] and r['value']==n['value']
  expectedCount=1 if good else (attempt+2 if r['kind']=='child' else 4);assert int(r['stores'])==expectedCount and int(r['reads'])==int(n['reads'])*expectedCount;assert int(r['new_stores'])==(0 if good or r['kind']=='parent' else 1)
  assert int(r['entries'])==int(r['pending'])+1
  if good or r['kind']=='parent':assert r['entries']=='1' and r['pending']=='0'
  grouped[v].append(r)
 for v,rs in grouped.items():assert len(rs)==3744
 for one,sixteen in ((101,116),(201,216)):
  for a,b in zip(by[one],by[sixteen]):assert all(a[k]==b[k] for k in ('id','result','value','reads_before','reads_after','stores_before','stores_after','calls','extra_stores')) and int(b['pending_initial'])==int(a['pending_initial'])//16
 work=raw/'btf-report-work';work.mkdir(exist_ok=True);src=(HERE / 'btf-layout.cpp').read_bytes();(work/'btf-layout.cpp').write_bytes(src);(raw/'btf-layout.cpp.gz').write_bytes(gzip.compress(src));root=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file())
 argv=['clang++-18','-O2','-std=c++17','-Wall','-Wextra','-Werror','-static','-I',str(root/'kernel/tools/lib'),'-I',str(root/'kernel/tools/include'),str(work/'btf-layout.cpp'),'/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a','-lelf','-lz','-lzstd','-o',str(work/'btf-layout')]
 b=subprocess.run(argv,capture_output=True);(raw/'btf-layout-build.log.gz').write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=b.returncode)).encode()+b'\n'+b.stdout+b.stderr));b.check_returncode();metrics=[];execution=[];fields=[];functions=[];layout=[]
 for row in admissions:
  v=int(row['variant']);assert row['rc']=='0';obj=work/f'{v}.o';obj.write_bytes(blob(f'{v}.o'));out=work/f'{v}-functions.csv';argv=[str(work/'btf-layout'),str(obj),str(out)];b=subprocess.run(argv,capture_output=True);(raw/f'btf-{v}.log.gz').write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=b.returncode)).encode()+b'\n'+b.stdout+b.stderr));b.check_returncode();fs=list(csv.DictReader(io.StringIO(b.stdout.decode())));nsf=list(csv.DictReader(io.StringIO(out.read_text())));fields.extend(dict(variant=v,**r) for r in fs);functions.extend(dict(variant=v,**r) for r in nsf);assert all(r['linkage']=='1' for r in nsf)
  shape=read(f'shape-{v}.log');own,total,children=map(int,re.search(r'parent_layout,(\d+),(\d+),(\d+)',shape).groups());start,size=map(int,re.search(r'call_frame,_parse_integer_limit,(\d+),(\d+)',shape).groups());assert (own,total,children,start,size)==(72,344,1,72,272)
  assert 'source_output,2,1,8' in shape and 'observed_source,parser_child,1,1' in shape
  log=read(f'compiled/{v}-verifier.log');stats=re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',log);processed,limit,maximum,totalStates,peak=map(int,stats[-1]);assert limit==1000000;expected={'parser_parent':344,'parser_child':272}
  if v%100==16:expected.update(parent_group_16=344,child_group_16=272)
  for name,bounds in expected.items():
   assert f"('{name}') is safe for any args" in log and {r['record_bytes'] for r in fs if r['function']==name and r['argument']=='1'}=={str(bounds)} and {r['record_bytes'] for r in fs if r['function']==name and r['argument']=='2'}=={'8'}
   assert re.search(r'Validating '+name+r'\(\).*?R1=mem_or_null\([^\n]*sz='+str(bounds)+r'\).*?R2=mem_or_null\([^\n]*sz=8\)',log,re.S)
  for name in ('probe_read','probe_store','probe_call'):assert f"('{name}') is safe for any args" in log
  metrics.append(dict(variant=v,guard_completed_child=int(v<200),steps_per_entry=v%100,rc=0,instructions=row['instructions'],jit_bytes=row['jit_bytes'],processed=processed,limit=limit,total_states=totalStates,peak_states=peak,max_states_per_insn=maximum,parent_own_bytes=own,parent_total_bytes=total,child_bytes=size,output_bytes=8,map_bytes=row['map_bytes'],independent_parent=1,independent_child=1,raw=str(raw)));layout.append(dict(variant=v,caller_bytes=own,child_offset=start,child_bytes=size,total_bytes=total,output_argument=2,output_bytes=8,extra_argument_word=6,spill_start_word=7,source_limit=2147483647))
  rs=by[v];execution.append(dict(variant=v,cases=len(rs),initial_native_matches=len(rs),final_value_matches=len(rs),exact_store_histories=len(rs) if v<200 else 0,reads_initial=sum(int(r['reads_before']) for r in rs),reads_final=sum(int(r['reads_after']) for r in rs),stores_initial=sum(int(r['stores_before']) for r in rs),stores_final=sum(int(r['stores_after']) for r in rs),extra_stores=sum(int(r['extra_stores']) for r in rs),calls=sum(int(r['calls']) for r in rs),initial_entries=sum(int(r['entries_initial']) for r in rs),initial_pending=sum(int(r['pending_initial']) for r in rs),child_completed_entries=sum(int(r['child_completed_entries']) for r in rs),parent_completed_entries=sum(int(r['parent_completed_entries']) for r in rs),maximum_initial_pending=max(int(r['pending_initial']) for r in rs),errors=0,raw=str(raw)))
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
  for name in ('parser_parent','parser_child','probe_read','probe_store','probe_call'):
   one,two=sa[name],sb[name];assert one[:2]==two[:2]==(1,0);same=one[2]==two[2];assert same==(name!='parser_child');comparison.append(dict(correct=a,negative=b,function=name,correct_bytes=len(one[2]),negative_bytes=len(two[2]),body_equal=int(same),elf_binding=1,elf_visibility=0))
 failed=args.failed
 def oldBlob(name):return gzip.decompress((failed/(name+'.gz')).read_bytes())
 assert all(oldBlob(mode+'/control.rc').strip()==b'0' for mode in ('native','compiled'))
 assert oldBlob('native/cases.csv')==blob('native/cases.csv') and oldBlob('compiled/cases.csv')==blob('compiled/cases.csv') and oldBlob('compiled/resumes.csv')==blob('compiled/resumes.csv')
 for name in ('native/oracle.bin','compiled/initial.bin','compiled/events.bin'):assert oldBlob(name)==blob(name)
 assert b'AssertionError' in oldBlob('initial-extract.log') and b'AttributeError' in blob('extract-shadow-error.log')
 oldTypes=oldBlob('btf-116.log').decode().split('\n',1)[1];oldFields=list(csv.DictReader(io.StringIO(oldTypes)));assert {r['record_bytes'] for r in oldFields if r['function']=='parser_group_16' and r['argument']=='1'}=={'344','272'}
 oldLog=oldBlob('compiled/116-verifier.log').decode();assert oldLog.count("('parser_group_16') is safe for any args")==2
 for v in by:assert symbols(oldBlob(f'{v}.o'))==symbols(blob(f'{v}.o'))
 attempts=[dict(attempt=1,native_rc=0,compiled_rc=0,cases=2496,execution_errors=0,initial_report_rc=1,final_report_rc=1,diagnostic='ELF group rename followed BTF emission; duplicate parser_group_16 names; report assertion',raw=str(failed)),dict(attempt=2,native_rc=0,compiled_rc=0,cases=2496,execution_errors=0,initial_report_rc=1,final_report_rc=0,diagnostic='group names before BTF emission; report argument shadow fixed from same raw; identical bodies and execution streams',raw=str(raw))]
 tables=[('attempts.csv',attempts),('measurements.csv',metrics),('execution.csv',execution),('native.csv',native),('stores.csv',storeRows),('functions.csv',functions),('btf-fields.csv',fields),('frame-layout.csv',layout),('code-comparison.csv',comparison)];tables.extend((f'variant-{v}-cases.csv',rs) for v,rs in by.items());tables.extend((f'variant-{v}-resumes.csv',rs) for v,rs in grouped.items())
 for name,rs in tables:
  with (HERE/name).open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=rs[0].keys(),lineterminator='\n');w.writeheader();w.writerows(rs)
  assert (HERE/name).stat().st_size<=1000000
 print('2,496 initial Linux matches; 1,248 exact-store histories; 3,744 expected extra negative stores; all final values match; zero unexpected errors')
 print(json.dumps(dict(measurements=metrics,execution=execution),indent=2))
if __name__=='__main__':main()
