#!/usr/bin/env python3
"""Audit the retained graph, ordered source accesses and four resumption edges."""
import argparse,csv,gzip,io,json,re,subprocess,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
BASE=0x100000000

def initial(row):
 h,mode,start,pattern=(int(row[k]) for k in ('height','mode','start','pattern'));memory=bytearray(65536)
 def put(off,value,width=8):memory[off:off+width]=(value&((1<<(width*8))-1)).to_bytes(width,'little')
 def node(n):return 1024+n*576
 leaf=1026 if pattern==6 else 247 if pattern==7 else BASE+60000
 put(64,BASE+16);put(72,start);put(80,0,1);put(81,0,1);put(82,start%64,1);put(83,0xa5,1)
 value=3 if mode==0 else 1 if mode==2 else 0 if mode==3 else ((-12<<2)|2)&((1<<64)-1) if mode==4 else 0 if not h else BASE+node(2 if h==3 else 1 if h==2 else 0)
 put(88,value);put(96,BASE+60008);put(60000,0x1122334455667788);put(60008,0x8877665544332211)
 if not h:put(24,leaf if pattern else 0);return memory
 put(24,BASE+node(0)+2)
 for level in range(5 if h>=2 else h):
  shift=(12 if level==0 else 6 if level in (1,3) else 0) if h==3 else 6 if h==2 and level==0 else 0
  offset=(1 if level==3 else 0) if h==3 else level-1 if level else 0
  parent=(-1 if level==0 else 1 if level==2 else 3 if level==4 else 0) if h==3 else 0 if level else -1
  put(node(level),shift,1);put(node(level)+1,offset,1);put(node(level)+8,0 if parent<0 else BASE+node(parent));put(node(level)+16,BASE+16)
 if h==2:
  for group in range(4):put(node(0)+40+group*8,BASE+node(group+1)+2)
 if h==3:
  for parent,slot,child in ((0,0,1),(1,0,2),(0,1,3),(3,0,4)):put(node(parent)+40+slot*8,BASE+node(child)+2)
 position=-1 if pattern==0 else start+1 if pattern in (1,6,7) else 63 if pattern==2 else 64 if pattern==3 else 4096 if pattern==4 else 4113
 capacity=4160 if h==3 else 256 if h==2 else 64
 if 0<=position<capacity and not (h==3 and 64<=position<4096):
  level=(4 if position>=4096 else 2) if h==3 else position//64+1 if h==2 else 0;put(node(level)+40+position%64*8,leaf)
 return memory

def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);raw=p.parse_args().raw
 def read(n):return gzip.decompress((raw/(n+'.gz')).read_bytes()).decode()
 def write(name,rows):
  with (HERE/name).open('w') as f:
   w=csv.DictWriter(f,fieldnames=rows[0].keys(),lineterminator='\n');w.writeheader();w.writerows(rows)
 for n in ('run.py','shape.cpp','control.cpp','reader.bpf.c','fixture.h'):assert (HERE/n).read_bytes()==gzip.decompress((raw/(n+'.gz')).read_bytes()),n
 assert (HERE / '../integer-parser-verified-steps/shape.cpp').read_bytes()==gzip.decompress((raw/'generic-cut.cpp.gz').read_bytes())
 with tempfile.TemporaryDirectory(prefix='xas-next-report-') as tmp:
  subprocess.run(['python3',str(HERE / 'extract.py'),'--raw',str(raw),'--out',tmp],check=True,stdout=subprocess.DEVNULL)
  outputs=list(Path(tmp).glob('*.csv'))
  for f in outputs:assert f.read_bytes()==(HERE/f.name).read_bytes(),f.name
 native=list(csv.DictReader(io.StringIO(read('native/cases.csv'))));reads=stores=0
 for line,row in zip(read('native/oracle.txt').splitlines(),native,strict=True):
  values=list(map(int,line.split()));ident,result,count=values[:3];assert ident==int(row['id']) and result==int(row['result']);memory=initial(row)
  for off,flags,value in zip(values[3:3+3*count:3],values[4:3+3*count:3],values[5:3+3*count:3]):
   width=(flags&254)>>1;assert width in (1,8) and 0<=off<=65536-width
   if flags&256:
    assert (off,flags) in ((72,272),(82,258),(88,784));memory[off:off+width]=value.to_bytes(width,'little');stores+=1
   else:
    assert flags in (2,16,528) and int.from_bytes(memory[off:off+width],'little')==value,(ident,off,flags,value);reads+=1
  assert len(values)==3+3*count+65536 and memory==bytes(values[3+3*count:])
 ir=read('1.ll');begin=re.search(r'define[^\n]*@next_entry_step\(',ir).start();body=ir[begin:ir.index('\n}',begin)+2];fields={n:int(i) for n,i in re.findall(r'(%state\.slot\w*) = getelementptr i64, ptr %state, i64 (\d+)',body)}
 expected=[(1,'xas_next_entry.bb.5','xas_next_entry.bb.3',[13,14,51,52,67],'13->51;14->52','pending'),(2,'xas_load.bb.3.i','xas_load.bb.1.i',[37,55,56],'37->55','pending173'),(3,'xas_find.bb.19.i','xas_find.bb.12.i',[49,50,59,60,61],'74->59;50->60;49->61','pending174'),(4,'xas_find.bb.15.i','xas_find.bb.13.i',[62,63],'65->62;64->63','pending175')]
 cuts=[]
 for phase,latch,header,wanted,copies,pending in expected:
  block=body.split(latch+':',1)[1].split('\n\n',1)[0];stored=[fields[n] for n in re.findall(r'store i64 [^,]+, ptr (%state\.slot\w*)',block)];assert stored==wanted and 'label %'+pending in block
  block=body.split(pending+':',1)[1].split('\n\n',1)[0];assert f'store i64 {phase},' in block and 'ret i64 0' in block
  cuts.append(dict(phase=phase,latch=latch,header=header,stores_before_pending=';'.join(map(str,stored)),edge_phi_copies=copies,raw=str(raw)))
 assert reads==36042 and stores==35953
 write('cut-state.csv',cuts)
 fast=list(csv.DictReader((HERE / 'fast-path.csv').open()));categories={k:sum(r['fallback']==k for r in fast) for k in sorted({r['fallback'] for r in fast})}
 summary=dict(original_calls=len(native),compiled_comparisons=2*len(native),original_ordered_reads=reads,original_ordered_writes=stores,compiled_ordered_accesses=2*(reads+stores),initial_graph_and_all_reads_reconstructed=1,full_final_images_replayed=1,cut_edges_checked=4,previous_csvs_regenerated=len(outputs),errors=0,raw=str(raw));write('audit.csv',[summary]);print(json.dumps(dict(summary=summary,fast_categories=categories),indent=2))
if __name__=='__main__':main()
