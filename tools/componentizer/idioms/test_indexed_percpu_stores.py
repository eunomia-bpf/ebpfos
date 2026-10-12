#!/usr/bin/env python3
"""Preserve original indexed CPU globals; binding supplies no range proof."""
import argparse, csv, json, os, subprocess
from pathlib import Path
p=argparse.ArgumentParser()
for n in ('bindings','assembly','field-tool','btf','out'):p.add_argument('--'+n,type=Path,required=True)
a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
def run(n,args,env=None):
 r=subprocess.run(list(map(str,args)),capture_output=True,env=env)
 (a.out/(n+'.log')).write_bytes(r.stdout+r.stderr);r.check_returncode()
source='''typedef unsigned long word;
struct ebpfos_percpu_store_sample { unsigned long before; unsigned char byte,neighbor; unsigned short half; unsigned int word; unsigned long full,after; };
struct ebpfos_percpu_store_sample ebpfos_percpu_store_sample __attribute__((section(".data..percpu")));
word ordinary;
word unbound __attribute__((section(".data..percpu")));
'''
positives=[]
for bits,typ,field,suffix in [(8,'unsigned char','byte','b'),(16,'unsigned short','half','w'),(32,'unsigned','word','l'),(64,'word','full','q')]:
 for immediate in [False,True]:
  name=('imm' if immediate else 'reg')+str(bits);positives.append(name)
  operand='$-1' if immediate else '%1';inputs=':' if immediate else ':"r"(value)'
  source+=f'void {name}(word index,{typ} value) {{ asm volatile("mov{suffix} {operand},%%gs:%0":"=m"(*(&ebpfos_percpu_store_sample.{field}+index)){inputs}:"memory"); }}\n'
source+='void bounded(word index,word value) { index &= 1; asm volatile("movq %1,%%gs:%0":"=m"(*(&ebpfos_percpu_store_sample.full+index)):"r"(value):"memory"); }\n'
source+='void guarded(word index,word value) { if(index) return; asm volatile("movq %1,%%gs:%0":"=m"(*(&ebpfos_percpu_store_sample.full+index)):"r"(value):"memory"); }\n'
for name,target in [('ordinary','ordinary'),('unbound','unbound')]:
 source+=f'void refuse_{name}(word index,word value) {{ asm volatile("movq %1,%%gs:%0":"=m"(*(&{target}+index)):"r"(value):"memory"); }}\n'
source+='void refuse_negative(word value) { asm volatile("movq %1,%%gs:%0":"=m"(*(word *)((char *)&ebpfos_percpu_store_sample-8)):"r"(value):"memory"); }\n'
source+='void refuse_numeric(word index,word value) { asm volatile("movq %1,%%gs:%0":"=m"(*(word *)index):"r"(value):"memory"); }\n'
(a.out/'source.c').write_text(source)
run('source',['clang-18','-O1','-g','-emit-llvm','-c',a.out/'source.c','-o',a.out/'source.bc'])
env=dict(os.environ,EBPFOS_TYPE_BTF=str(a.btf.resolve()))
passes=['opt-18','-load-pass-plugin='+str(a.bindings.resolve()),'-load-pass-plugin='+str(a.assembly.resolve()),'-passes=ebpfos-koperation-bindings,p-x86-lower,verify']
run('lower',passes+[a.out/'source.bc','-o',a.out/'lower.bc'],env)
run('disassemble',['llvm-dis-18',a.out/'lower.bc','-o',a.out/'lower.ll']);ir=(a.out/'lower.ll').read_text()
run('original',['llvm-dis-18',a.out/'source.bc','-o',a.out/'source.ll']);original=(a.out/'source.ll').read_text()
for n in positives+['bounded','guarded']:
 body=ir.split('@'+n+'(',1)[1].split('\n}',1)[0]
 assert '%gs:' not in body and '!ebpfos.koperation.percpu-' in body,(n,body)
 before=original.split('@'+n+'(',1)[1].split('\n}',1)[0]
 assert body.count('br i1')==before.count('br i1') and body.count('@llvm.assume')==before.count('@llvm.assume'),(n,body)
 if n!='guarded':assert 'getelementptr' in body and 'i64 %0' in body,(n,body)
for n in ['refuse_ordinary','refuse_unbound','refuse_negative','refuse_numeric']:
 body=ir.split('@'+n+'(',1)[1].split('\n}',1)[0]
 assert '%gs:' in body and '!ebpfos.koperation.percpu-' not in body,(n,body)
assert '@__percpu_area' in ir and '.data..percpu' not in ir.split('@ebpfos_percpu_store_sample =',1)[1].split('\n',1)[0]
run('fields',[a.field_tool,'--input',a.out/'lower.bc','--btf',a.btf,'--table',a.out/'scalar','--load-table',a.out/'fields','--report',a.out/'sites','--pointer-table',a.out/'pointers','--nullability',a.out/'facts'])
fields=list(csv.DictReader((a.out/'fields').open(),delimiter='\t'))
assert not any(r['function'] in positives for r in fields),fields
assert all(r['effective_nullable']=='1' for r in csv.DictReader((a.out/'facts').open(),delimiter='\t'))
run('repeat',passes+[a.out/'lower.bc','-o',a.out/'repeat.bc'],env)
run('compare',['llvm-diff-18',a.out/'lower.bc',a.out/'repeat.bc'])
(a.out/'summary.json').write_text(json.dumps({'cases':14,'indices_preserved':True,'no_checks_added':True,'unbounded_writers_grant_no_field_span':True,'read_promotions':0,'idempotent':True}))
print('INDEXED_CPU_STORE_HOST cases=14')
