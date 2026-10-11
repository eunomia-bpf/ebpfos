#!/usr/bin/env python3
"""Immediate GS store widths, source field authority and refusal controls."""
import argparse,csv,json,os,subprocess
from pathlib import Path

def main():
 p=argparse.ArgumentParser();p.add_argument('--bindings',type=Path,required=True);p.add_argument('--assembly',type=Path,required=True);p.add_argument('--field-tool',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 checks=[];commands=[]
 def run(name,argv,env=None):
  argv=list(map(str,argv));r=subprocess.run(argv,capture_output=True,env=env);(a.out/(name+'.log')).write_bytes(r.stdout+r.stderr);commands.append(dict(name=name,argv=argv,rc=r.returncode));(a.out/'commands.json').write_text(json.dumps(commands,indent=2));r.check_returncode()
 prefix='typedef unsigned long word; struct sample { word before; unsigned char byte,neighbor; unsigned short half; unsigned int word; word full,after; }; struct sample sample __attribute__((section(".data..percpu")));\n'
 prefix+='struct pointer_container { struct sample *pointer; }; struct pointer_container pointer_container __attribute__((section(".data..percpu")));\n'
 reference=prefix
 for bits in (8,16,32,64):reference+=f'word bpf_ebpfos_kop_percpu_store{bits}(void *p) {{ return 0; }}\nword bpf_ebpfos_kop_percpu_regstore{bits}(void *p,word v) {{ return 0; }}\n'
 source=prefix
 for bits,field,value,suffix in [(8,'byte',255,'b'),(16,'half',65535,'w'),(32,'word',-1,'l'),(64,'full',-2147483648,'q')]:source+=f'void write{bits}(void) {{ asm volatile("mov{suffix} ${value},%%gs:%0":"=m"(sample.{field})); }}\n'
 source+='void outside(void) { asm volatile("movq $0,%%gs:%0":"=m"(*(word *)((char *)&sample+32))); }\n'
 source+='void negative(void) { asm volatile("movq $0,%%gs:%0":"=m"(*(word *)((char *)&sample-8))); }\n'
 source+='void dynamic(word index) { asm volatile("movb $7,%%gs:%0":"=m"(((unsigned char *)&sample)[index])); }\n'
 for bits,ctype,field,suffix in [(8,'unsigned char','byte','b'),(16,'unsigned short','half','w'),(32,'unsigned int','word','l'),(64,'word','full','q')]:
  source+=f'void register_store{bits}({ctype} value) {{ asm volatile("mov{suffix} %1,%%gs:%0":"=m"(sample.{field}):"r"(value)); }}\n'
 source+='void pointer_store(struct sample *value) { asm volatile("movq %1,%%gs:%0":"=m"(pointer_container.pointer):"r"(value)); }\n'
 for name,text,target in [('reference',reference,'bpf'),('source',source,'x86_64-linux-gnu')]:
  (a.out/(name+'.c')).write_text(text)
  argv=['clang-18','-target',target,'-O1','-g','-c',a.out/(name+'.c'),'-o',a.out/(name+('.o' if name=='reference' else '.bc'))]
  if name=='source':argv.insert(1,'-emit-llvm')
  run(name,argv)
 args=['opt-18','-load-pass-plugin='+str(a.bindings.resolve()),'-load-pass-plugin='+str(a.assembly.resolve()),'-passes=ebpfos-koperation-bindings,p-x86-lower,verify']
 env={**os.environ,'EBPFOS_TYPE_BTF':str((a.out/'reference.o').resolve())}
 run('lower',args+[a.out/'source.bc','-o',a.out/'lower.bc'],env)
 run('disassemble',['llvm-dis-18',a.out/'lower.bc','-o',a.out/'lower.ll']);text=(a.out/'lower.ll').read_text()
 for bits in (8,16,32,64):
  body=text.split('@write'+str(bits)+'(',1)[1].split('\n}',1)[0]
  assert '%gs:' not in body and '!ebpfos.koperation.percpu-store' in body,body
  checks.append(dict(case='store'+str(bits),passed=True))
 for name in ('outside','negative','dynamic'):
  assert '%gs:' in text.split('@'+name+'(',1)[1].split('\n}',1)[0],name
  checks.append(dict(case='refuse-'+name,passed=True))
 for bits in (8,16,32,64):
  body=text.split('@register_store'+str(bits)+'(',1)[1].split('\n}',1)[0]
  assert '%gs:' not in body and '!ebpfos.koperation.percpu-regstore' in body and '~{r6}' in body,body
  checks.append(dict(case='register-store'+str(bits),passed=True))
 body=text.split('@pointer_store(',1)[1].split('\n}',1)[0]
 assert '!ebpfos.koperation.percpu-regstore' in body and '(ptr @pointer_container, ptr %' in body,body
 checks.append(dict(case='typed-pointer-register-store',passed=True))
 run('authority',[a.field_tool.resolve(),'--input',a.out/'lower.bc','--btf',a.out/'reference.o','--table',a.out/'fields.tsv','--load-table',a.out/'load.tsv','--report',a.out/'sites.tsv'])
 rows=list(csv.DictReader((a.out/'load.tsv').open(),delimiter='\t'))
 assert sorted((r['function'],r['offset'],r['size']) for r in rows)==sorted([('write16','10','2'),('write32','12','4'),('write64','16','8'),('write8','8','1'),('register_store16','10','2'),('register_store32','12','4'),('register_store64','16','8'),('register_store8','8','1'),('pointer_store','0','8')]),rows
 checks.append(dict(case='exact-source-fields',passed=True))
 run('repeat',args+[a.out/'lower.bc','-o',a.out/'repeat.bc'],env)
 run('repeat-compare',['llvm-diff-18',a.out/'lower.bc',a.out/'repeat.bc'])
 checks.append(dict(case='idempotent',passed=True))
 (a.out/'mismatch.c').write_text(reference.replace('unsigned char byte,neighbor; unsigned short half; unsigned int word;','unsigned int byte; unsigned short half; unsigned char word,neighbor;'))
 run('mismatch-btf',['clang-18','-target','bpf','-O1','-g','-c',a.out/'mismatch.c','-o',a.out/'mismatch.o'])
 run('mismatch-lower',args+[a.out/'source.bc','-o',a.out/'mismatch.bc'],{**env,'EBPFOS_TYPE_BTF':str((a.out/'mismatch.o').resolve())})
 run('mismatch-disassemble',['llvm-dis-18',a.out/'mismatch.bc','-o',a.out/'mismatch.ll']);text=(a.out/'mismatch.ll').read_text()
 for bits in (8,16,32,64):
  for name in ('write'+str(bits),'register_store'+str(bits)):
   body=text.split('@'+name+'(',1)[1].split('\n}',1)[0]
   assert '!ebpfos.koperation.percpu-store' not in body and '!ebpfos.koperation.percpu-regstore' not in body
 checks.append(dict(case='refuse-layout-mismatch',passed=True))
 (a.out/'missing.c').write_text(prefix)
 run('missing-btf',['clang-18','-target','bpf','-O1','-g','-c',a.out/'missing.c','-o',a.out/'missing.o'])
 run('missing-descriptor',args+[a.out/'source.bc','-o',a.out/'missing.bc'],{**env,'EBPFOS_TYPE_BTF':str((a.out/'missing.o').resolve())})
 run('missing-disassemble',['llvm-dis-18',a.out/'missing.bc','-o',a.out/'missing.ll'])
 assert '!ebpfos.koperation.percpu-store' not in (a.out/'missing.ll').read_text() and '!ebpfos.koperation.percpu-regstore' not in (a.out/'missing.ll').read_text()
 checks.append(dict(case='refuse-missing-descriptor',passed=True))
 (a.out/'checks.json').write_text(json.dumps(checks,indent=2));print(json.dumps(dict(checks=len(checks),passed=len(checks))))

if __name__=='__main__':main()
