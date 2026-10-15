#!/usr/bin/env python3
"""Source CPU/global coordinates describe writes, never pointer or index facts."""
import argparse,csv,hashlib,json,subprocess
from pathlib import Path
SCHEMA='typedef unsigned long word; struct child {word n;}; struct sample {word n;struct child *p;};\n'
GLOBALS='''struct sample cpu_sample __attribute__((section(".data..percpu")));
word __per_cpu_offset[4] __attribute__((section(".data..ro_after_init")));
word global_word; struct child *global_pointer;
'''
BODIES='''
void remote(unsigned cpu){((struct sample *)((word)&cpu_sample+__per_cpu_offset[cpu]))->n=7;}
void pointer(unsigned cpu){((struct sample *)((word)&cpu_sample+__per_cpu_offset[cpu]))->p=0;}
void indirect(unsigned cpu){((struct sample *)((word)&cpu_sample+__per_cpu_offset[cpu]))->p->n=7;}
void bounded(word cpu){((struct sample *)((word)&cpu_sample+__per_cpu_offset[cpu&3]))->n=7;}
void scalar_global(void){global_word=7;}
void pointer_global(struct child *p){global_pointer=p;}
void wide(word cpu){((struct sample *)((word)&cpu_sample+__per_cpu_offset[cpu]))->n=7;}
void volatile_offset(unsigned cpu){((struct sample *)((word)&cpu_sample+((volatile word *)__per_cpu_offset)[cpu]))->n=7;}
void ordinary(unsigned cpu){*(word *)((word)&global_word+__per_cpu_offset[cpu])=7;}
void partial(unsigned cpu){*(unsigned *)&((struct sample *)((word)&cpu_sample+__per_cpu_offset[cpu]))->p=0;}
'''
def main():
 p=argparse.ArgumentParser(__doc__)
 for n in ['before','after','binder','encoder','pahole','out']:p.add_argument('--'+n,type=Path,required=True)
 a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);commands=[]
 def run(label,args):
  args=list(map(str,args));q=subprocess.run(args,capture_output=True);commands.append(dict(argv=args,rc=q.returncode));(a.out/'commands.json').write_text(json.dumps(commands));(a.out/(label+'.log')).write_bytes(q.stdout+q.stderr);q.check_returncode()
 native=SCHEMA+GLOBALS.replace(' __attribute__((section(".data..percpu")))','')+'''struct __percpu_layout {struct sample cpu_sample;};
struct __percpu_layout __percpu_area __attribute__((section(".data..percpu")));
int main(void){return 0;}
'''
 def image(label,text):
  (a.out/(label+'.c')).write_text(text)
  run(label+'-cc',['clang-18','-g','-O0','-fno-pie','-no-pie','-Wl,--unique=.data..percpu','-Wl,--unique=.data..ro_after_init',a.out/(label+'.c'),'-o',a.out/(label+'.o')])
  run(label+'-btf',[a.pahole.resolve(),'-J','--btf_features=var,global_var,type_tag',a.out/(label+'.o')])
  run(label+'-raw',['llvm-objcopy-18','--dump-section=.BTF='+str(a.out/(label+'.btf')),a.out/(label+'.o'),a.out/(label+'-copy.o')])
  run(label+'-views',[a.encoder.resolve(),a.out/(label+'.o'),a.out/(label+'.btf'),'--typed-storage'])
 image('native',native)
 (a.out/'source.c').write_text(SCHEMA+GLOBALS+BODIES)
 run('source',['clang-18','-target','bpf','-O1','-g','-emit-llvm','-c',a.out/'source.c','-o',a.out/'source.bc'])
 digest=hashlib.sha256((a.out/'source.bc').read_bytes()).hexdigest()
 def fields(label,tool,source,image):
  args=[tool.resolve(),'--input',source,'--btf',image]
  for flag,suffix in [('table','scalar'),('load-table','fields'),('report','sites'),('pointer-table','pointers'),('nullability','nulls')]:args+=['--'+flag,a.out/(label+'.'+suffix)]
  run(label,args);return {tuple(r[k]for k in ['function','btf_id','offset','size'])for r in csv.DictReader((a.out/(label+'.fields')).open(),delimiter='\t')}
 before=fields('before',a.before,a.out/'source.bc',a.out/'native.btf');after=fields('after',a.after,a.out/'source.bc',a.out/'native.btf');repeat=fields('repeat',a.after,a.out/'source.bc',a.out/'native.btf')
 assert before<=after and after==repeat
 for n in ['remote','pointer','indirect','bounded','scalar_global','pointer_global']:
  assert not any(x[0]==n for x in before)and sum(x[0]==n for x in after)==1,(n,before,after)
 for n in ['wide','volatile_offset','ordinary','partial']:assert not any(x[0]==n for x in after),(n,after)
 for suffix in ['scalar','pointers','nulls']:assert (a.out/('before.'+suffix)).read_bytes()==(a.out/('after.'+suffix)).read_bytes(),suffix
 image('mutable',native.replace('.data..ro_after_init','.data'))
 mutable=fields('mutable',a.after,a.out/'source.bc',a.out/'mutable.btf')
 assert not any(x[0]in ['remote','pointer','indirect','bounded']for x in mutable),mutable
 # An equal-size but reordered source record cannot name the native fields.
 (a.out/'changed.c').write_text((SCHEMA+GLOBALS+BODIES).replace('word n;struct child *p;','struct child *p;word n;'))
 run('changed-source',['clang-18','-target','bpf','-O1','-g','-emit-llvm','-c',a.out/'changed.c','-o',a.out/'changed.bc'])
 changed=fields('changed',a.after,a.out/'changed.bc',a.out/'native.btf');assert not any(x[0]in ['remote','pointer','indirect','bounded']for x in changed),changed
 # The common binder removes private initializers and exposes the actual
 # field-at-zero representation. Those declarations retain their writes.
 run('bind',[a.binder.resolve(),a.out/'source.bc',a.out/'native.btf',a.out/'bound.bc','--require-bound'])
 bound_before=fields('bound-before',a.before,a.out/'bound.bc',a.out/'native.btf')
 bound_after=fields('bound-after',a.after,a.out/'bound.bc',a.out/'native.btf')
 assert bound_before<=bound_after
 for n in ['scalar_global','pointer_global']:
  assert not any(x[0]==n for x in bound_before)and sum(x[0]==n for x in bound_after)==1,(n,bound_before,bound_after)
 for suffix in ['scalar','pointers','nulls']:assert (a.out/('bound-before.'+suffix)).read_bytes()==(a.out/('bound-after.'+suffix)).read_bytes(),suffix
 assert digest==hashlib.sha256((a.out/'source.bc').read_bytes()).hexdigest()
 result=dict(source_functions=10,new_writers=6,negative_writers=4,bound_declaration_writers=2,mutable_offsets_refused=True,reordered_layout_refused=True,source_unchanged=True,scalar_pointer_nullability_unchanged=True,idempotent=True)
 (a.out/'checks.json').write_text(json.dumps(result));print(json.dumps(result))
if __name__=='__main__':main()
