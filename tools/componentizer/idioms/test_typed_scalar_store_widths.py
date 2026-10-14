"""Retain source field widths without changing any other IR operation."""
from pathlib import Path
import argparse,subprocess
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--tool',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve();out.mkdir(exist_ok=True,parents=True)
types='''struct halves {unsigned short a,b;};
struct words {unsigned int a,b;};
struct word {unsigned int a;};
struct gap {unsigned short a;unsigned int b;};
struct pointers {void *a,*b;};
'''
source=types+r'''
void siblings(struct halves*p,unsigned short a,unsigned short b){p->a=a;p->b=b;}
void wide_siblings(struct words*p,unsigned int a,unsigned int b){p->a=a;p->b=b;}
void same_field(struct word*p,unsigned short a,unsigned short b){((unsigned short*)p)[0]=a;((unsigned short*)p)[1]=b;}
void gap(struct gap*p,unsigned short a,unsigned short b){p->a=a;*(unsigned short*)&p->b=b;}
void atomic_pair(struct halves*p,unsigned short a,unsigned short b){__atomic_store_n(&p->a,a,__ATOMIC_RELAXED);__atomic_store_n(&p->b,b,__ATOMIC_RELAXED);}
void volatile_pair(struct halves*p,unsigned short a,unsigned short b){*(volatile unsigned short*)&p->a=a;*(volatile unsigned short*)&p->b=b;}
void pointer_pair(struct pointers*p,void*a,void*b){p->a=a;p->b=b;}
void unknown(void*p,unsigned short a,unsigned short b){((struct halves*)p)->a=a;((struct halves*)p)->b=b;}
void address_space(struct halves __attribute__((address_space(1)))*p,unsigned short a,unsigned short b){p->a=a;p->b=b;}
'''
reference=types+'''unsigned short h(struct halves*p){return p->a;}
unsigned int w(struct words*p){return p->a;}
unsigned int v(struct word*p){return p->a;}
unsigned int g(struct gap*p){return p->b;}
void *q(struct pointers*p){return p->a;}
'''
def run(label,cmd):
 r=subprocess.run(list(map(str,cmd)),capture_output=True);(out/(label+'.log')).write_bytes(r.stdout+r.stderr);r.check_returncode();return r.stdout.decode()
(out/'source.c').write_text(source);(out/'reference.c').write_text(reference)
run('source',['clang-18','-O0','-Xclang','-disable-O0-optnone','-g','-emit-llvm','-c',out/'source.c','-o',out/'raw.bc'])
run('promote',['opt-18','-passes=mem2reg',out/'raw.bc','-o',out/'source.bc'])
run('reference',['clang-18','-target','bpf','-O1','-g','-c',out/'reference.c','-o',out/'reference.o'])
assert run('widths',[a.tool.resolve(),out/'source.bc',out/'reference.o',out/'after.bc']).strip()=='WIDTHS 4'
old=run('before-ir',['llvm-dis-18',out/'source.bc','-o','-']);new=run('after-ir',['llvm-dis-18',out/'after.bc','-o','-'])
def normalize(text):return '\n'.join(l for l in text.splitlines()if not l.startswith('; ModuleID')).replace('store volatile ','store ')
assert normalize(old)==normalize(new),'an operation other than source width retention changed'
assert new.count('store volatile ')-old.count('store volatile ')==4
assert run('repeat',[a.tool.resolve(),out/'after.bc',out/'reference.o',out/'repeat.bc']).strip()=='WIDTHS 0'
print('TYPED_SCALAR_STORE_WIDTHS cases=9 retained=4 other_operations_identical=1 repeat=0')
