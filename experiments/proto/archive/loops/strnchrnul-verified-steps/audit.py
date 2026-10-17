#!/usr/bin/env python3
"""Recheck retained KVM output without recompilation or repeated guest execution."""
import argparse,csv,gzip,io,json,re,subprocess,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent

def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);p.add_argument('--preflight',type=Path,required=True);a=p.parse_args();raw=a.raw
 def read(name):return gzip.decompress((raw/(name+'.gz')).read_bytes()).decode()
 for n in ('run.py','shape.cpp','control.cpp','reader.bpf.c','fixture.h'):
  assert (HERE/n).read_bytes()==gzip.decompress((raw/(n+'.gz')).read_bytes()),n
 assert (HERE / '../integer-parser-verified-steps/shape.cpp').read_bytes()==gzip.decompress((raw/'generic-cut.cpp.gz').read_bytes())
 with tempfile.TemporaryDirectory(prefix='strnchrnul-report-') as tmp:
  subprocess.run(['python3',str(HERE / 'extract.py'),'--raw',str(raw),'--preflight',str(a.preflight),'--out',tmp],check=True)
  for f in Path(tmp).glob('*.csv'):assert f.read_bytes()==(HERE/f.name).read_bytes(),f.name
 native=list(csv.DictReader(io.StringIO(read('native/cases.csv'))));total=0
 for line,row in zip(read('native/oracle.txt').splitlines(),native,strict=True):
  words=list(map(int,line.split()));ident,result,events=words[:3]
  count,start,pattern,target,early=(int(row[k]) for k in ('count','start','pattern','target','early'));target&=255
  memory=bytearray([1 if target==255 else 255])*16384
  if pattern in (8,9):memory[start+early]=0 if pattern==8 else target
  else:
   assert start+count<16384
   if count:
    if pattern==1:memory[start]=0
    if pattern==2:memory[start+count-1]=0
    if pattern==3:memory[start]=target
    if pattern==4:memory[start+count-1]=target
    if pattern==5:memory[start+count//2]=target;memory[start+count//4]=0
    if pattern==6:
     for i in range(count):memory[start+i]=1+i%255
   if pattern==7:memory[start+count]=target
  expected=[];position=0
  while position<count:
   off=start+position;assert off<16384;value=memory[off];expected.extend([off,value])
   if value in (0,target):break
   position+=1
  assert ident==int(row['id']) and result==0x100000000+start+position and words[3:]==expected and events==len(expected)//2
  total+=events
 assert total==324524
 body=re.search(r'define [^\n]*@search_step\([^\n]*\).*?\n}',read('1.ll'),re.S)[0]
 slots={name:int(index) for name,index in re.findall(r'(%state\.slot\w*) = getelementptr i64, ptr %state, i64 (\d+)',body)}
 block=body.split('strnchrnul.bb.3:',1)[1].split('\n\n',1)[0]
 stores=[slots[x] for x in re.findall(r'store i64 [^,]+, ptr (%state\.slot\w*)',block)]
 assert stores==[11,12,13,14,15] and 'label %pending' in block
 assert 'store i64 1' in body.split('pending:',1)[1] and 'ret i64 0' in body.split('pending:',1)[1]
 source=read('source.ll');assert re.search(r'load i8,',source) and not re.search(r'^\s*store ',source,re.M)
 summary=dict(original_calls=len(native),compiled_comparisons=2*len(native),original_ordered_reads=total,compiled_ordered_reads=2*total,exact_fixture_value_reconstruction=1,original_input_writes=0,cut_edge_stores='11;12;13;14;15',prior_csvs_match_regeneration=1,errors=0,raw=str(raw))
 with (HERE / 'audit.csv').open('w') as f:
  w=csv.DictWriter(f,fieldnames=summary.keys(),lineterminator='\n');w.writeheader();w.writerow(summary)
 print(json.dumps(summary,indent=2))
if __name__=='__main__':main()
