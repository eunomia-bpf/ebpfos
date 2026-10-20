#!/usr/bin/env python3
"""A pre-internalized helper must survive ordinary libbpf linking with typed BTF."""
import argparse,json,re,struct,subprocess,tempfile
from pathlib import Path
def sections(path):
 data=json.loads(subprocess.check_output(['llvm-readobj-18','--elf-output-style=JSON','--sections','--section-data',str(path)]))[0]
 return {r['Section']['Name']['Name']:bytes(r['Section'].get('SectionData',{}).get('Bytes',[]))for r in data['Sections']}
def function_ids(path):
 e=sections(path)['.BTF.ext'];_,_,_,header,offset,length,*_=struct.unpack_from('<HBBI6I',e);start=header+offset;size=struct.unpack_from('<I',e,start)[0];pos=start+4;ids=[]
 while pos<start+length:
  _,count=struct.unpack_from('<II',e,pos);pos+=8
  ids.extend(struct.unpack_from('<II',e,pos+i*size)[1]for i in range(count));pos+=count*size
 return ids
def main():
 p=argparse.ArgumentParser();p.add_argument('--context',type=Path,required=True);p.add_argument('--linker',type=Path,required=True);a=p.parse_args()
 with tempfile.TemporaryDirectory()as directory:
  w=Path(directory);(w/'body.c').write_text('__attribute__((noinline)) static unsigned local_step(unsigned x){return x*7+3;}\n__attribute__((noinline)) unsigned apply(unsigned x){return local_step(x);}\nchar fixture_license[] __attribute__((section("license"),used))="GPL";\n')
  (w/'caller.c').write_text('extern unsigned apply(unsigned);struct request{unsigned input,output;};\n__attribute__((section("syscall"),used)) int entry(struct request *p){p->output=apply(p->input);return 0;}\n')
  for name in ['body','caller']:subprocess.run(['clang-18','-target','bpf','-O2','-g','-fno-vectorize','-S','-emit-llvm',str(w/(name+'.c')),'-o',str(w/(name+'.ll'))],check=True)
  text=(w/'body.ll').read_text();text,n=re.subn(r'(!DISubprogram\(name: "local_step"[^\n]*)DISPFlagLocalToUnit \| ',r'\1',text);assert n==1;(w/'bad.ll').write_text(text)
  subprocess.run([str(a.context.resolve()),str(w/'bad.ll'),str(w/'good.bc'),'apply','fixture_license'],check=True)
  subprocess.run(['opt-18','-passes=verify',str(w/'good.bc'),'-disable-output'],check=True)
  for name,source in [('bad','bad.ll'),('good','good.bc'),('caller','caller.ll')]:subprocess.run(['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',str(w/source),'-o',str(w/(name+'.o'))],check=True)
  assert sections(w/'bad.o')['.text']==sections(w/'good.o')['.text']
  for name in ['bad','good']:subprocess.run([str(a.linker.resolve()),str(w/(name+'-linked.o')),str(w/(name+'.o')),str(w/'caller.o')],check=True)
  assert 0 in function_ids(w/'bad-linked.o')
  assert 0 not in function_ids(w/'good-linked.o')
  for section in ['.text','syscall']:assert sections(w/'bad-linked.o')[section]==sections(w/'good-linked.o')[section]
 print('PASS: reproduce FUNC ID 0 from stale public debug scope on an internal helper; normalize scopes, preserve all code bytes, link every typed function record')
if __name__=='__main__':main()
