#!/usr/bin/env python3
"""Compare executed sections and symbolic relocations after dead-data pruning."""
import argparse,csv,gzip,struct
from pathlib import Path
HERE=Path(__file__).resolve().parent

def elf(data):
 off=struct.unpack_from('<Q',data,40)[0];size,count,namesid=struct.unpack_from('<HHH',data,58);sections=[struct.unpack_from('<IIQQQQIIQQ',data,off+i*size) for i in range(count)];ns=sections[namesid];names=data[ns[4]:ns[4]+ns[5]]
 labels=[names[t[0]:names.index(0,t[0])].decode() for t in sections];out={}
 for label,t in zip(labels,sections):
  payload=data[t[4]:t[4]+t[5]]
  if t[1] in (4,9):
   symbols=sections[t[6]];strings=sections[symbols[6]];text=data[strings[4]:strings[4]+strings[5]];relocations=[]
   for pos in range(t[4],t[4]+t[5],t[9]):
    where,info=struct.unpack_from('<QQ',data,pos);name=struct.unpack_from('<I',data,symbols[4]+(info>>32)*symbols[9])[0];symbol=text[name:text.index(0,name)].decode();relocations.append((where,info&0xffffffff,symbol,struct.unpack_from('<q',data,pos+16)[0] if t[1]==4 else None))
   payload=relocations
  out[label]=(t[5],payload)
 return out

def main():
 p=argparse.ArgumentParser();p.add_argument('--before',type=Path,required=True);p.add_argument('--after',type=Path,required=True);p.add_argument('--out',type=Path,default=HERE / 'code-comparison.csv');a=p.parse_args();rows=[]
 for obj in ('native.o','0.o','1.o','16.o'):
  old=elf(gzip.decompress((a.before/(obj+'.gz')).read_bytes()));new=elf(gzip.decompress((a.after/(obj+'.gz')).read_bytes()))
  for label in ('.text','syscall','.rel.text','.relsyscall','.rela.text'):
   if label not in old and label not in new:continue
   x=old.get(label,(0,None));y=new.get(label,(0,None));assert x==y,(obj,label);rows.append([obj,label,x[0],y[0],1,'symbolic_targets' if '.rel' in label else 'instruction_bytes'])
 with a.out.open('w') as f:w=csv.writer(f,lineterminator='\n');w.writerow(['object','section','before_bytes','after_bytes','same','comparison']);w.writerows(rows)
 print('Unchanged instruction sections and symbolic relocations:',len(rows))
if __name__=='__main__':main()
