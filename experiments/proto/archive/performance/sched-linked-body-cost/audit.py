#!/usr/bin/env python3
"""Read existing native sections/functions in place; never copy the base image."""
from pathlib import Path
import argparse,gzip,hashlib,importlib.util,json,struct,subprocess
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file())
import csv
NAMES={r['function'] for r in csv.DictReader((HERE/'selection.csv').open()) if r['status']=='selected'}
def section_map(path):
 b=path.read_bytes();h=struct.unpack_from('<16sHHIQQQIHHHHHH',b);sh=[struct.unpack_from('<IIQQQQIIQQ',b,h[6]+i*h[11]) for i in range(h[12])];s=sh[h[13]];names=b[s[4]:s[4]+s[5]];return b,sh,{names[x[0]:names.index(0,x[0])].decode():x for x in sh}
def functions(path):
 b,sh,secs=section_map(path);s=secs['.symtab'];t=sh[s[6]];names=b[t[4]:t[4]+t[5]];result={}
 for off in range(s[4],s[4]+s[5],s[9]):
  name,info,other,index,addr,size=struct.unpack_from('<IBBHQQ',b,off)
  if info&15!=2 or index>=len(sh):continue
  name=names[name:names.index(0,name)].decode()
  if name not in NAMES:continue
  sec=sh[index];start=sec[4]+addr-sec[3];result[name]=b[start:start+size]
 return result
def relocation_bytes(path):
 b,sh,secs=section_map(path);s=secs['.symtab'];t=sh[s[6]];names=b[t[4]:t[4]+t[5]];wanted={}
 for off in range(s[4],s[4]+s[5],s[9]):
  name,info,other,index,addr,size=struct.unpack_from('<IBBHQQ',b,off);name=names[name:names.index(0,name)].decode()
  if info&15==2 and name in NAMES:wanted[name]=(index,addr,size,set())
 widths={0:0,1:8,2:4,4:4,10:4,11:4}
 for s in sh:
  if s[1]!=4:continue
  for off in range(s[4],s[4]+s[5],s[9]):
   where,info,addend=struct.unpack_from('<QQq',b,off)
   for name,(index,addr,size,mask) in wanted.items():
    if index==s[7] and addr<=where<addr+size:
     kind=info&0xffffffff;assert kind in widths,(name,kind);mask.update(range(where-addr,where-addr+widths[kind]))
 return {name:entry[3] for name,entry in wanted.items()}

def main():
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out;w=out/'work';base=ROOT/'.build/rt-scheduler-switch-20261015-05/native-build/image';image=Path(json.loads(gzip.decompress((out/'measurement-image.json.gz').read_bytes()))['image']);old,sh,oldsecs=section_map(w/'rt-machine.o');new,_,newsecs=section_map(w/'with-carrier.o');rows=[]
 for name,s in oldsecs.items():
  if not s[2]&4 or not s[5]:continue
  t=newsecs[name];b=old[s[4]:s[4]+s[5]];prefix=new[t[4]:t[4]+s[5]];assert t[5]>=s[5] and b==prefix,name;rows.append(dict(section=name,bytes=s[5],prefix_identical=1))
 (out/'native-section-prefixes.json.gz').write_bytes(gzip.compress(json.dumps(rows).encode()));before=functions(base/'vmlinux');after=functions(image/'vmlinux');masks=relocation_bytes(w/'rt-machine.o');assert set(before)==set(after);delta=[]
 for name,b in before.items():
  # Final call displacements can change at a normal link; retain the exact bytes.
  mask=masks[name];assert len(b)==len(after[name]) and all(x==after[name][i] for i,x in enumerate(b) if i not in mask),name
  delta.append(dict(function=name,old_bytes=len(b),new_bytes=len(after[name]),final_bytes_identical=int(b==after[name]),bytes_in_link_relocations=len(mask),unchanged_outside_relocations=1,old_sha256=hashlib.sha256(b).hexdigest(),new_sha256=hashlib.sha256(after[name]).hexdigest()));(out/(name+'-native-bytes.json.gz')).write_bytes(gzip.compress(json.dumps(dict(before=b.hex(),after=after[name].hex(),relocation_bytes=sorted(mask))).encode()));asm=subprocess.check_output(['objdump','-dw','--disassemble='+name,image/'vmlinux']);(out/(name+'-native.asm.gz')).write_bytes(gzip.compress(asm))
 spec=importlib.util.spec_from_file_location('report',HERE/'report.py');r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r);r.write('native-code.csv',delta);r.write('native-sections.csv',[dict(original_executable_sections=len(rows),original_executable_bytes=sum(r['bytes'] for r in rows),prefixes_identical=len(rows))]);assert len(delta)==63;before_btf=section_map(base/'vmlinux');after_btf=section_map(image/'vmlinux');old_btf=before_btf[2]['.BTF'];new_btf=after_btf[2]['.BTF'];old_bytes=before_btf[0][old_btf[4]:old_btf[4]+old_btf[5]];new_bytes=after_btf[0][new_btf[4]:new_btf[4]+new_btf[5]];assert old_bytes==new_bytes;r.write('btf.csv',[dict(existing_btf_bytes=len(old_bytes),retained_byte_for_byte=1,sha256=hashlib.sha256(old_bytes).hexdigest())]);print('Unchanged executable prefixes',len(rows),sum(r['bytes'] for r in rows),'native functions',len(delta),'identical BTF bytes',len(old_bytes),flush=True)
if __name__=='__main__':main()
