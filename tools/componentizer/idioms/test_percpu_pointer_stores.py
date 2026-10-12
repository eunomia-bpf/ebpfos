#!/usr/bin/env python3
"""Typed operand stores: exact writer fields and preserved pointer values."""
import argparse,csv,json,os,subprocess
from pathlib import Path

def main():
 p=argparse.ArgumentParser()
 for n in ('bindings','assembly','field-tool','out'):p.add_argument('--'+n,type=Path,required=True)
 a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);rows=[]
 def run(name,args,env=None):
  r=subprocess.run(list(map(str,args)),capture_output=True,env=env)
  (a.out/(name+'.log')).write_bytes(r.stdout+r.stderr);r.check_returncode();return r.stdout
 common='typedef unsigned long word; struct sample { word before; unsigned char byte,neighbor; unsigned short half; unsigned word; word full,after; }; struct holder { struct sample *pointer; };\n'
 source=common;reference=common
 for bits,ctype,field,suffix in ((8,'unsigned char','byte','b'),(16,'unsigned short','half','w'),(32,'unsigned','word','l'),(64,'word','full','q')):
  for immediate in (False,True):
   name=('immediate' if immediate else 'register')+str(bits)
   value='$-1' if immediate else '%1';inputs=':' if immediate else ':"r"(v)'
   source+=f'void {name}(struct sample *p,{ctype} v) {{ asm volatile("mov{suffix} {value},%%gs:%0":"=m"(p->{field}){inputs}:"memory"); }}\n'
   reference+=f'void {name}(struct sample *p,{ctype} v) {{ }}\n'
  reference+=f'word bpf_ebpfos_kop_percpu_area_store{bits}(void *p) {{ return 0; }}\nword bpf_ebpfos_kop_percpu_area_regstore{bits}(void *p,word v) {{ return 0; }}\n'
 source+='void loaded(struct holder *p,word v) { asm volatile("movq %1,%%gs:%0":"=m"(p->pointer->full):"r"(v)); }\n'
 source+='void pointer(struct holder *p,struct sample *v) { asm volatile("movq %1,%%gs:%0":"=m"(p->pointer):"r"(v)); }\n'
 source+='void null_pointer(struct holder *p) { asm volatile("movq $0,%%gs:%0":"=m"(p->pointer)); }\n'
 reference+='void loaded(struct holder *p,word v) {}\nvoid pointer(struct holder *p,struct sample *v) {}\nvoid null_pointer(struct holder *p) {}\n'
 source+='void numeric(word address,word v) { asm volatile("movq %1,%%gs:%0":"=m"(*(word *)address):"r"(v)); }\n'
 source+='void dynamic(struct sample *p,word index,word v) { asm volatile("movq %1,%%gs:%0":"=m"(((word *)p)[index]):"r"(v)); }\n'
 source+='void negative(struct sample *p,word v) { asm volatile("movq %1,%%gs:%0":"=m"(*(word *)((char *)p-8)):"r"(v)); }\n'
 source+='void address_space(word __attribute__((address_space(1))) *p,word v) { asm volatile("movq %1,%%gs:%0":"=m"(*p):"r"(v)); }\n'
 for name,text in (('source',source),('reference',reference)):
  (a.out/(name+'.c')).write_text(text)
  args=['clang-18','-O1','-g','-c',a.out/(name+'.c'),'-o',a.out/(name+('.bc' if name=='source' else '.o'))]
  if name=='source':args.insert(1,'-emit-llvm')
  else:args[1:1]=['-target','bpf']
  run(name,args)
 env=dict(os.environ,EBPFOS_TYPE_BTF=str((a.out/'reference.o').resolve()))
 passes=['opt-18','-load-pass-plugin='+str(a.bindings.resolve()),'-load-pass-plugin='+str(a.assembly.resolve()),'-passes=ebpfos-koperation-bindings,p-x86-lower,verify']
 run('lower',passes+[a.out/'source.bc','-o',a.out/'lower.bc'],env)
 run('disassemble',['llvm-dis-18',a.out/'lower.bc','-o',a.out/'lower.ll'])
 ir=(a.out/'lower.ll').read_text()
 for name in [kind+str(bits) for kind in ('immediate','register') for bits in (8,16,32,64)]+['loaded','pointer','null_pointer','dynamic']:
  body=ir.split('@'+name+'(',1)[1].split('\n}',1)[0]
  assert '%gs:' not in body and '!ebpfos.koperation.percpu-' in body,(name,body)
  if name=='pointer':assert '(ptr %0, ptr %1)' in body,body
  rows.append(dict(case=name,passed=True))
 for name in ('numeric','negative','address_space'):
  body=ir.split('@'+name+'(',1)[1].split('\n}',1)[0]
  assert '%gs:' in body and '!ebpfos.koperation.percpu-' not in body,(name,body)
  rows.append(dict(case='refuse-'+name,passed=True))
 # Binding a variable source address grants no field span or pointer fact.
 # The original index remains in the operand, with no inserted guard/mask.
 dynamic=ir.split('@dynamic(',1)[1].split('\n}',1)[0]
 assert 'getelementptr' in dynamic and 'i64 %1' in dynamic, dynamic
 assert 'br i1' not in dynamic and '@llvm.assume' not in dynamic, dynamic
 rows.append(dict(case='variable-address-preserved-without-proof',passed=True))
 run('fields',[a.field_tool,'--input',a.out/'lower.bc','--btf',a.out/'reference.o','--table',a.out/'scalar.tsv','--load-table',a.out/'load.tsv','--report',a.out/'sites.tsv','--pointer-table',a.out/'pointers.tsv','--nullability',a.out/'nullability.tsv'])
 fields=list(csv.DictReader((a.out/'load.tsv').open(),delimiter='\t'))
 expected=[(kind+str(bits),str(off),str(bits//8)) for kind in ('immediate','register') for bits,off in ((8,8),(16,10),(32,12),(64,16))]+[('loaded','16','8'),('pointer','0','8'),('null_pointer','0','8')]
 assert sorted((r['function'],r['offset'],r['size']) for r in fields)==sorted(expected),fields
 rows.append(dict(case='exact-formal-and-loaded-fields',passed=True))
 pointers=list(csv.DictReader((a.out/'pointers.tsv').open(),delimiter='\t'))
 assert sorted((r['function'],r['value_obligation']) for r in pointers)==[('null_pointer','null'),('pointer','maybe_null')],pointers
 facts=list(csv.DictReader((a.out/'nullability.tsv').open(),delimiter='\t'))
 assert len(facts)==1 and facts[0]['effective_nullable']=='1',facts
 rows.append(dict(case='lowered-pointer-and-NULL-writers-stay-nullable',passed=True))
 run('repeat',passes+[a.out/'lower.bc','-o',a.out/'repeat.bc'],env)
 run('compare',['llvm-diff-18',a.out/'lower.bc',a.out/'repeat.bc']);rows.append(dict(case='idempotent',passed=True))
 (a.out/'summary.json').write_text(json.dumps(rows,indent=2));print('POINTER_STORE_HOST',len(rows))
if __name__=='__main__':main()
