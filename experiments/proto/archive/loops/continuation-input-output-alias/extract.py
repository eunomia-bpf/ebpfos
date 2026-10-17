#!/usr/bin/env python3
"""Compare complete source memory images and effects with separate Linux."""
import argparse,csv,gzip,io,json,re,struct,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent

def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);p.add_argument('--failed',type=Path,required=True);args=p.parse_args();raw=args.raw
 def blob(name):return gzip.decompress((raw/(name+'.gz')).read_bytes())
 def read(name):return blob(name).decode()
 def table(name):return list(csv.DictReader(io.StringIO(read(name))))
 assert all(read(mode+'/control.rc').strip()=='0' for mode in ('native','compiled'))
 native=table('native/cases.csv');cases=table('compiled/cases.csv');admissions=table('compiled/admission.csv');by={v:[r for r in cases if int(r['variant'])==v] for v in (101,116,201,216)}
 assert len(native)==260 and len(cases)==1040 and all(len(r)==260 for r in by.values())
 assert table('compiled/verdict.csv')==[dict(cases='1040',correct_alias_comparisons='520',expected_alias_mismatches='416',errors='0')]
 assert all(r['errors']=='0' and r['stores']==r['calls']=='1' for r in native)
 assert all(int(r[k])==0 for r in cases for k in r if k.endswith('_errors') or k=='errors')
 def streams(name,rows,compiled=False):
  data=blob(name);offset=0;out=[]
  for r in rows:
   h=struct.unpack_from('<8Q',data,offset);offset+=64;image=data[offset:offset+1024];offset+=1024
   n=native[int(r['id'])];counts=tuple(int(r[k]) for k in ('reads','stores','calls'))
   assert h==(int(r['id']),int(r['result']),int(r['requested_value'] if compiled else r['value']),int(n['output_before']),int(r['separate_after']),*counts)
   vectors=[]
   for count,width in zip(counts,(1,4,4)):
    values=struct.unpack_from('<'+str(count*width)+'Q',data,offset);offset+=count*width*8;vectors.append(values if width==1 else tuple(values[i:i+width] for i in range(0,len(values),width)))
   out.append((image,*vectors))
  assert offset==len(data);return out
 ns=streams('native/oracle.bin',native);actual=streams('compiled/events.bin',cases,True);storeRows=[]
 for ident,(n,(image,reads,stores,calls)) in enumerate(zip(native,ns)):
  assert int(n['id'])==ident and all(e>>8==i for i,e in enumerate(reads))
  value=int(n['value']);assert stores==((value,value,value,len(reads)),) and calls==((0,int(n['base']),int(n['output_before']),2147483647),)
  word=int(n['word']);assert (int(n['read_overlap'])==int(word<128 and word*8<8+len(reads) and word*8+8>8))
  if word<128:assert struct.unpack_from('<Q',image,word*8)[0]==value
 for r,(image,reads,stores,calls) in zip(cases,actual):
  ident=int(r['id']);n=native[ident];v=int(r['variant']);bad=v>=200 and int(r['kind'])!=0;value=int(n['value']);requested=int(r['requested_value'])
  assert reads==ns[ident][1] and calls==ns[ident][3] and stores==((value,value,requested,len(reads)),)
  assert r['result']==n['result']==r['oracle_result'] and int(r['entries'])==int(r['pending'])+1
  assert int(r['expected_alias_mismatch'])==int(bad) and all(int(r[k])==int(not bad) for k in ('output_match','image_match','store_destination_match'))
  if bad:
   assert requested==int(n['output_before']) and int(r['separate_after'])==value
   # Recover the exact initial image from the native image by restoring its sole source-written word.
   expected=bytearray(ns[ident][0]);struct.pack_into('<Q',expected,int(r['word'])*8,int(n['output_before']));assert image==expected
  else:assert image==ns[ident][0] and requested==value and r['separate_after']==n['separate_after']
  storeRows.append(dict(variant=v,id=ident,kind=r['kind'],word=r['word'],value=value,written_word=stores[0][1],requested_word=stores[0][2],reads_before_store=len(reads),destination_match=int(not bad)))
 for one,sixteen in ((101,116),(201,216)):
  for a,b in zip(by[one],by[sixteen]):assert all(a[k]==b[k] for k in ('id','result','requested_value','separate_after','reads','stores','calls','image_match')) and int(b['pending'])==int(a['pending'])//16
 work=raw/'btf-report-work';work.mkdir(exist_ok=True);src=(HERE / 'btf-layout.cpp').read_bytes();(work/'btf-layout.cpp').write_bytes(src);(raw/'btf-layout.cpp.gz').write_bytes(gzip.compress(src));root=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file())
 argv=['clang++-18','-O2','-std=c++17','-Wall','-Wextra','-Werror','-static','-I',str(root/'kernel/tools/lib'),'-I',str(root/'kernel/tools/include'),str(work/'btf-layout.cpp'),'/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a','-lelf','-lz','-lzstd','-o',str(work/'btf-layout')]
 b=subprocess.run(argv,capture_output=True);(raw/'btf-layout-build.log.gz').write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=b.returncode)).encode()+b'\n'+b.stdout+b.stderr));b.check_returncode();metrics=[];execution=[];fields=[];functions=[];layout=[]
 for row in admissions:
  v=int(row['variant']);assert row['rc']=='0';obj=work/f'{v}.o';obj.write_bytes(blob(f'{v}.o'));out=work/f'{v}-functions.csv';argv=[str(work/'btf-layout'),str(obj),str(out)];b=subprocess.run(argv,capture_output=True);(raw/f'btf-{v}.log.gz').write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=b.returncode)).encode()+b'\n'+b.stdout+b.stderr));b.check_returncode();fs=list(csv.DictReader(io.StringIO(b.stdout.decode())));nsf=list(csv.DictReader(io.StringIO(out.read_text())));fields.extend(dict(variant=v,**r) for r in fs);functions.extend(dict(variant=v,**r) for r in nsf);assert all(r['linkage']=='1' for r in nsf)
  shape=read(f'shape-{v}.log');own,total,children=map(int,re.search(r'parent_layout,(\d+),(\d+),(\d+)',shape).groups());start,size=map(int,re.search(r'call_frame,_parse_integer_limit,(\d+),(\d+)',shape).groups());assert (own,total,children,start,size)==(72,344,1,72,272)
  assert 'source_output,2,1,8' in shape and 'observed_source,parser_child,1,1' in shape
  log=read(f'compiled/{v}-verifier.log');stats=re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',log);processed,limit,maximum,totalStates,peak=map(int,stats[-1]);assert limit==1000000;expected={'parser_parent':344,'parser_child':272}
  if v%100==16:expected.update(parent_group_16=344)
  for name,bounds in expected.items():
   assert f"('{name}') is safe for any args" in log and {r['record_bytes'] for r in fs if r['function']==name and r['argument']=='1'}=={str(bounds)} and {r['record_bytes'] for r in fs if r['function']==name and r['argument']=='2'}=={'8'}
   assert re.search(r'Validating '+name+r'\(\).*?R1=mem_or_null\([^\n]*sz='+str(bounds)+r'\).*?R2=mem_or_null\([^\n]*sz=8\)',log,re.S)
  for name in ('probe_read','probe_store','probe_call'):assert f"('{name}') is safe for any args" in log
  metrics.append(dict(variant=v,preserve_output_argument=int(v<200),steps_per_entry=v%100,rc=0,instructions=row['instructions'],jit_bytes=row['jit_bytes'],processed=processed,limit=limit,total_states=totalStates,peak_states=peak,max_states_per_insn=maximum,parent_own_bytes=own,parent_total_bytes=total,child_bytes=size,output_bytes=8,map_bytes=row['map_bytes'],independent_parent=1,independent_child=1,raw=str(raw)));layout.append(dict(variant=v,caller_bytes=own,child_offset=start,child_bytes=size,total_bytes=total,output_argument=2,output_bytes=8,extra_argument_word=6,spill_start_word=7,source_limit=2147483647))
  rs=by[v];execution.append(dict(variant=v,cases=len(rs),numeric_result_matches=len(rs),output_matches=sum(int(r['output_match']) for r in rs),memory_image_matches=sum(int(r['image_match']) for r in rs),store_destination_matches=sum(int(r['store_destination_match']) for r in rs),reads=sum(int(r['reads']) for r in rs),stores=sum(int(r['stores']) for r in rs),calls=sum(int(r['calls']) for r in rs),source_entries=sum(int(r['entries']) for r in rs),pending=sum(int(r['pending']) for r in rs),maximum_pending=max(int(r['pending']) for r in rs),completed_entries=len(rs)*3,errors=0,raw=str(raw)))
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
   one,two=sa[name],sb[name];assert one[:2]==two[:2]==(1,0);same=one[2]==two[2];assert same==(name!='parser_parent');comparison.append(dict(correct=a,negative=b,function=name,correct_bytes=len(one[2]),negative_bytes=len(two[2]),body_equal=int(same),elf_binding=1,elf_visibility=0))
 failed=args.failed
 assert b'misleading indentation' in gzip.decompress((failed/'control-build.log.gz').read_bytes()) and not (failed/'native').exists()
 attempts=[dict(attempt=1,native_rc='not_run',compiled_rc='not_run',cases=0,errors='not_measured',diagnostic='case generator misleading indentation; build rejected before execution',raw=str(failed)),dict(attempt=2,native_rc=0,compiled_rc=0,cases=1040,errors=0,diagnostic='separate native and compiled KVM runs; full memory images and effect streams compared',raw=str(raw))]
 tables=[('attempts.csv',attempts),('measurements.csv',metrics),('execution.csv',execution),('native.csv',native),('stores.csv',storeRows),('functions.csv',functions),('btf-fields.csv',fields),('frame-layout.csv',layout),('code-comparison.csv',comparison)];tables.extend((f'variant-{v}-cases.csv',rs) for v,rs in by.items())
 for name,rs in tables:
  with (HERE/name).open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=rs[0].keys(),lineterminator='\n');w.writeheader();w.writerows(rs)
  assert (HERE/name).stat().st_size<=1000000
 print('520 correct memory-image comparisons; 416 expected negative alias failures; all 1040 numeric results and read/call streams match; zero unexpected errors')
 print(json.dumps(dict(measurements=metrics,execution=execution),indent=2))
if __name__=='__main__':main()
