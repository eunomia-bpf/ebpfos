#!/usr/bin/env python3
"""MC decoding, source operands and exact CPU writer footprints; host only."""
import argparse, csv, json, os, subprocess
from pathlib import Path
p=argparse.ArgumentParser()
for n in ('bindings','assembly','field-tool','out'):p.add_argument('--'+n,type=Path,required=True)
a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
def run(n,args,env=None):
 r=subprocess.run(list(map(str,args)),capture_output=True,env=env)
 (a.out/(n+'.log')).write_bytes(r.stdout+r.stderr);r.check_returncode()
record='struct sample { unsigned long before; unsigned char byte,neighbor; unsigned short half; unsigned word; unsigned long full,after; };\n'
source=reference=record;cases=[];expected=[]
for bits,typ,field,suffix,constraint,offset in [(8,'unsigned char','byte','b','q',8),(16,'unsigned short','half','w','r',10),(32,'unsigned','word','l','r',12),(64,'unsigned long','full','q','r',16)]:
 reference+=f'unsigned long bpf_ebpfos_kop_percpu_area_cmpxchg{bits}(void *p,unsigned long d,unsigned long e) {{ return 0; }}\n'
 for flag in [False,True]:
  name='gs'+str(bits)+('_flag' if flag else '_old')
  if flag:
   body=f'unsigned char ok; asm volatile("cmpxchg{suffix} %3,%%gs:%2":"=@ccz"(ok),"+a"(e),"+m"(p->{field}):"{constraint}"(d):"memory","cc"); *answer=ok;'
  else:body=f'asm volatile("cmpxchg{suffix} %2,%%gs:%1":"+a"(e),"+m"(p->{field}):"{constraint}"(d):"memory","cc");'
  source+=f'{typ} {name}(struct sample *p,{typ} d,{typ} e,unsigned char *answer) {{ {body} return e; }}\n'
  reference+=f'{typ} {name}(struct sample *p,{typ} d,{typ} e,unsigned char *answer) {{ return e; }}\n'
  cases.append((name,True));expected.append((name,str(offset),str(bits//8)))
 for prefix,segment in [('locked','gs'),('fs','fs')]:
  name=prefix+str(bits);lock='lock ' if prefix=='locked' else ''
  source+=f'{typ} {name}(struct sample *p,{typ} d,{typ} e) {{ asm volatile("{lock}cmpxchg{suffix} %2,%%{segment}:%1":"+a"(e),"+m"(p->{field}):"{constraint}"(d):"memory","cc"); return e; }}\n'
  cases.append((name,False))
source+='unsigned char numeric(unsigned long p,unsigned char d,unsigned char e) { asm volatile("cmpxchgb %2,%%gs:%1":"+a"(e),"+m"(*(unsigned char *)p):"q"(d):"memory"); return e; }\n'
source+='unsigned char negative(struct sample *p,unsigned char d,unsigned char e) { asm volatile("cmpxchgb %2,%%gs:%1":"+a"(e),"+m"(*((unsigned char *)p-1)):"q"(d):"memory"); return e; }\n'
source+='unsigned char space(unsigned char __attribute__((address_space(1))) *p,unsigned char d,unsigned char e) { asm volatile("cmpxchgb %2,%%gs:%1":"+a"(e),"+m"(*p):"q"(d):"memory"); return e; }\n'
source+='void *pointer(struct sample *p,void *d,void *e) { asm volatile("cmpxchgq %2,%%gs:%1":"+a"(e),"+m"(*(void **)&p->full):"r"(d):"memory"); return e; }\n'
cases += [(n,False) for n in ['numeric','negative','space','pointer']]
for n,text in [('source',source),('reference',reference)]:
 (a.out/(n+'.c')).write_text(text)
 args=['clang-18','-O1','-g','-c',a.out/(n+'.c'),'-o',a.out/(n+('.bc' if n=='source' else '.o'))]
 if n=='source':args.insert(1,'-emit-llvm')
 else:args[1:1]=['-target','bpf']
 run(n,args)
env=dict(os.environ,EBPFOS_TYPE_BTF=str((a.out/'reference.o').resolve()))
passes=['opt-18','-load-pass-plugin='+str(a.bindings.resolve()),'-load-pass-plugin='+str(a.assembly.resolve()),'-passes=ebpfos-koperation-bindings,p-x86-lower,verify']
run('lower',passes+[a.out/'source.bc','-o',a.out/'lower.bc'],env)
run('disassemble',['llvm-dis-18',a.out/'lower.bc','-o',a.out/'lower.ll']);ir=(a.out/'lower.ll').read_text()
run('source-disassemble',['llvm-dis-18',a.out/'source.bc','-o',a.out/'source.ll'])
original=(a.out/'source.ll').read_text()
for n,yes in cases:
 body=ir.split('@'+n+'(',1)[1].split('\n}',1)[0]
 assert ('!ebpfos.koperation.percpu-cmpxchg' in body)==yes,(n,body)
 if yes:
  assert '~{r6},~{r7}' in body and 'atomiccmpxchg' not in body and 'cmpxchg' not in body.split('asm sideeffect')[0],(n,body)
  before=original.split('@'+n+'(',1)[1].split('\n}',1)[0]
  # Clang already states that a flag output is boolean. Retain that source
  # fact; the lowering adds no assumption or runtime condition.
  assert body.count('@llvm.assume')==before.count('@llvm.assume') and 'br i1' not in body,(n,body)
  if n.endswith('_flag'):assert 'icmp eq' in body,(n,body)
run('fields',[a.field_tool,'--input',a.out/'lower.bc','--btf',a.out/'reference.o','--table',a.out/'scalar.tsv','--load-table',a.out/'fields.tsv','--report',a.out/'sites.tsv'])
fields=list(csv.DictReader((a.out/'fields.tsv').open(),delimiter='\t'))
assert sorted((r['function'],r['offset'],r['size']) for r in fields if r['function'].startswith('gs'))==sorted(expected),fields
run('repeat',passes+[a.out/'lower.bc','-o',a.out/'repeat.bc'],env)
run('compare',['llvm-diff-18',a.out/'lower.bc',a.out/'repeat.bc'])
(a.out/'summary.json').write_text(json.dumps(dict(cases=cases,exact_fields=True,clobbers_r6_r7=True,idempotent=True)))
print('GS_COMPARE_HOST cases='+str(len(cases)))
