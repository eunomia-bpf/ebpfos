"""Retain source field widths without changing any other IR operation."""

from pathlib import Path

import argparse,subprocess,re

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
struct halves native_halves;
struct words native_words;
extern struct halves declared_halves;
struct word native_word;
extern struct halves unknown_symbol;
struct halves changed_symbol;
const struct halves constant_symbol={0};
struct halves __attribute__((address_space(1))) foreign_symbol;
void symbol_halves(unsigned short a,unsigned short b){native_halves.a=a;native_halves.b=b;}
void symbol_words(unsigned a,unsigned b){native_words.a=a;native_words.b=b;}
void declared_symbol(unsigned short a,unsigned short b){declared_halves.a=a;declared_halves.b=b;}
void symbol_same_field(unsigned short a,unsigned short b){((unsigned short*)&native_word)[0]=a;((unsigned short*)&native_word)[1]=b;}
void unknown_global(unsigned short a,unsigned short b){unknown_symbol.a=a;unknown_symbol.b=b;}
void changed_global(unsigned short a,unsigned short b){changed_symbol.a=a;changed_symbol.b=b;}
void constant_global(unsigned short a,unsigned short b){((struct halves*)&constant_symbol)->a=a;((struct halves*)&constant_symbol)->b=b;}
void foreign_global(unsigned short a,unsigned short b){foreign_symbol.a=a;foreign_symbol.b=b;}
void symbol_atomic(unsigned short a,unsigned short b){__atomic_store_n(&native_halves.a,a,__ATOMIC_RELAXED);__atomic_store_n(&native_halves.b,b,__ATOMIC_RELAXED);}
void symbol_volatile(unsigned short a,unsigned short b){*(volatile unsigned short*)&native_halves.a=a;*(volatile unsigned short*)&native_halves.b=b;}
void different_symbols(unsigned short a,unsigned short b){native_halves.a=a;declared_halves.b=b;}
'''

reference=types+'''unsigned short h(struct halves*p){return p->a;}
unsigned int w(struct words*p){return p->a;}
unsigned int v(struct word*p){return p->a;}
unsigned int g(struct gap*p){return p->b;}
void *q(struct pointers*p){return p->a;}
struct halves native_halves,declared_halves;
struct words native_words,changed_symbol;
struct word native_word;
const struct halves constant_symbol={0};
struct halves foreign_symbol;
'''

def run(label,cmd):
 r=subprocess.run(list(map(str,cmd)),capture_output=True);(out/(label+'.log')).write_bytes(r.stdout+r.stderr);r.check_returncode();return r.stdout.decode()

def normalize(text):return '\n'.join(l for l in text.splitlines()if not l.startswith('; ModuleID')).replace('store volatile ','store ')

def bodies(text):return dict(re.findall(r'^define [^@]*@([^ (]+)[^\n]*\n(.*?)^}',text,re.M|re.S))

expected={'siblings':2,'wide_siblings':2}


def main():
    global a, after, before, body, name, new, old, out, p, retained
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--tool',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--before-symbols',action='store_true')
    a=p.parse_args()
    out=a.out.resolve()
    out.mkdir(exist_ok=True,parents=True)
    (out/'source.c').write_text(source)
    (out/'reference.c').write_text(reference)
    run('source',['clang-18','-O0','-Xclang','-disable-O0-optnone','-g','-emit-llvm','-c',out/'source.c','-o',out/'raw.bc'])
    run('promote',['opt-18','-passes=mem2reg',out/'raw.bc','-o',out/'source.bc'])
    run('reference',['clang-18','-target','bpf','-O1','-g','-c',out/'reference.c','-o',out/'reference.o'])
    retained=4 if a.before_symbols else 10
    assert run('widths',[a.tool.resolve(),out/'source.bc',out/'reference.o',out/'after.bc']).strip()==f'WIDTHS {retained}'
    old=run('before-ir',['llvm-dis-18',out/'source.bc','-o','-'])
    new=run('after-ir',['llvm-dis-18',out/'after.bc','-o','-'])
    assert normalize(old)==normalize(new),'an operation other than source width retention changed'
    assert new.count('store volatile ')-old.count('store volatile ')==retained
    before,after=bodies(old),bodies(new)
    assert before.keys()==after.keys()
    if not a.before_symbols:expected.update(symbol_halves=2,symbol_words=2,declared_symbol=2)
    for name,body in after.items():
        assert body.count('store volatile ')-before[name].count('store volatile ')==expected.get(name,0),name
    assert run('repeat',[a.tool.resolve(),out/'after.bc',out/'reference.o',out/'repeat.bc']).strip()=='WIDTHS 0'
    print(f'TYPED_SCALAR_STORE_WIDTHS cases=20 retained={retained} other_operations_identical=1 repeat=0')
