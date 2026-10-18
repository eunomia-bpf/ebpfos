#!/usr/bin/env python3
"""Compare emitted global BTF graphs/tags, independent of object type IDs."""
from pathlib import Path
import csv,ctypes as C,gzip,json,tempfile
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
lib=C.CDLL('libbpf.so.1')
for name,result,args in [('btf__parse',C.c_void_p,[C.c_char_p,C.c_void_p]),('btf__type_cnt',C.c_uint,[C.c_void_p]),('btf__type_by_id',C.c_void_p,[C.c_void_p,C.c_uint]),('btf__name_by_offset',C.c_char_p,[C.c_void_p,C.c_uint]),('btf__free',None,[C.c_void_p])]:
 f=getattr(lib,name);f.restype=result;f.argtypes=args

class BTF:
 def __init__(self,path):
  self.p=lib.btf__parse(str(path).encode(),None);assert self.p and self.p<(1<<63)
  self.types={};self.tags={}
  for i in range(1,lib.btf__type_cnt(self.p)):
   p=lib.btf__type_by_id(self.p,i);n,info,t=(C.c_uint*3).from_address(p);kind=(info>>24)&31
   self.types[i]=(self.name(n),info,t,p+12)
   if kind==17:
    self.tags.setdefault(t,[]).append((self.name(n),C.c_int.from_address(p+12).value))
 def name(self,n):return lib.btf__name_by_offset(self.p,n).decode()
 def shape(self,root):
  visited={};nodes=[]
  def visit(i):
   if not i:return None
   if i in visited:return visited[i]
   ordinal=len(nodes);visited[i]=ordinal;nodes.append(None)
   name,info,t,p=self.types[i];kind=(info>>24)&31;vlen=info&65535
   extra=[];base=t
   if kind in (2,8,9,10,11,12,13,14,17,18):base=visit(t)
   if kind==1:extra=[C.c_uint.from_address(p).value]
   elif kind==3:
    element,index,count=(C.c_uint*3).from_address(p);extra=[visit(element),visit(index),count];base=0
   elif kind in (4,5):
    for j in range(vlen):
     n,typ,offset=(C.c_uint*3).from_address(p+j*12);extra.append((self.name(n),visit(typ),offset))
   elif kind==6:
    for j in range(vlen):
     n,value=(C.c_uint*2).from_address(p+j*8);extra.append((self.name(n),value))
   elif kind==13:
    for j in range(vlen):
     n,typ=(C.c_uint*2).from_address(p+j*8);extra.append((self.name(n),visit(typ)))
   elif kind==19:
    for j in range(vlen):
     n,lo,hi=(C.c_uint*3).from_address(p+j*12);extra.append((self.name(n),lo,hi))
   elif kind not in (2,7,8,9,10,11,12,16,18):raise ValueError(('unexpected prototype kind',kind,name))
   nodes[ordinal]=(kind,name,info,base,extra,sorted(self.tags.get(i,[])))
   return ordinal
  visit(root);return nodes
 def functions(self):
  return {name:self.shape(i)for i,(name,info,_,_)in self.types.items()if(info>>24)&31==12 and name!='__wk_btf_5f5f776b5f6c6f61645f74657374'}
 def close(self):lib.btf__free(self.p)

def main():
 s=json.loads((ROOT/'.build/wk-whole-kernel/caller-input-current.json').read_text());raw=Path(s['raw']);rows=[]
 with tempfile.TemporaryDirectory(prefix='wk-contracts-')as folder:
  folder=Path(folder)
  for r in csv.DictReader((HERE/'host-controls.csv').open()):
   index=int(r['id']);objects=[]
   paths=[ROOT/'results/wk-open-image-20261017T055349Z/objects'/f'{index}.o.gz',
          raw/'load-objects'/f'{index*2}.o.gz',raw/'load-objects'/f'{index*2+1}.o.gz']
   for arm,source in enumerate(paths):
    p=folder/(str(arm)+'.o');p.write_bytes(gzip.decompress(source.read_bytes()));b=BTF(p)
    objects.append(b.functions());b.close()
   assert all(objects[2].get(name)==shape for name,shape in objects[0].items()),r['function']
   rows.append(dict(function=r['function'],emitted_function_prototype_graphs=len(objects[0]),after_parameter_and_type_tags_match_source=True,frozen_before_tags_match_source=all(objects[1].get(name)==shape for name,shape in objects[0].items())))
 with(HERE/'contract-readback.csv').open('w')as f:w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
 print(json.dumps(dict(objects=3*len(rows),all_after_function_graphs_and_tags_match_source=True,graphs=sum(r['emitted_function_prototype_graphs']for r in rows),frozen_before_contract_differences=sum(not r['frozen_before_tags_match_source']for r in rows))))

if __name__=='__main__':main()
