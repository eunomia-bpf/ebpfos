from tests.compiler.ir import scalar_subspans
"""Source write destinations without a surviving native function signature."""

from pathlib import Path

import argparse,csv,hashlib,subprocess

source=r'''
struct object {unsigned long value;struct object *next;unsigned int tail;};
typedef struct object object_alias;
void absent(struct object *p,unsigned long x){p->value=x;}
void changed_return(struct object *p,unsigned long x){p->value=x;}
void changed_arity(struct object *p,unsigned long x){p->tail=x;}
void alias_writer(object_alias *p,unsigned long x){p->tail=x;}
void pointer_writer(struct object *p,struct object *q){p->next=q;}
void zero_writer(struct object *p){__builtin_memset(&p->next,0,8);}
void crossed(struct object *p,unsigned long x){*(unsigned long *)((char *)p+4)=x;}
void outside(struct object *p,unsigned long x){*(unsigned long *)((char *)p+24)=x;}
void dynamic(struct object *p,unsigned long x,unsigned long n){((unsigned long *)p)[n]=x;}
void qualified(const struct object *p,unsigned long x){((struct object *)p)->value=x;}
typedef const struct object const_alias;
void const_alias_writer(const_alias *p,unsigned long x){((struct object *)p)->value=x;}
void volatile_writer(volatile struct object *p,unsigned long x){p->value=x;}
void cv_writer(const volatile struct object *p,unsigned long x){((volatile struct object *)p)->value=x;}
void source_tag(const struct object __attribute__((btf_type_tag("percpu"))) *p,unsigned long x){((struct object *)p)->value=x;}
void source_space(struct object __attribute__((address_space(3))) *p,unsigned long x){((struct object *)p)->value=x;}
struct hidden;
void incomplete(struct hidden *p,unsigned long x){*(unsigned long *)p=x;}
void annotated(struct object *p __attribute__((btf_decl_tag("arg:untrusted"))),unsigned long x){p->value=x;}
void published_record(struct object *p __attribute__((btf_decl_tag("arg:trusted"))),unsigned long x){p->value=x;}
void published_const(const struct object *p __attribute__((btf_decl_tag("arg:trusted"))),unsigned long x){((struct object *)p)->value=x;}
void published_dynamic(struct object *p __attribute__((btf_decl_tag("arg:trusted"))),unsigned long n){((unsigned long *)p)[n]=1;}
void published_crossed(struct object *p __attribute__((btf_decl_tag("arg:trusted")))){*(unsigned long *)((char *)p+4)=1;}
void published_outside(struct object *p __attribute__((btf_decl_tag("arg:trusted")))){*(unsigned long *)((char *)p+24)=1;}
struct other {unsigned long value;struct other *next;unsigned int tail;};
void published_unmatched(struct other *p __attribute__((btf_decl_tag("arg:trusted")))){p->value=1;}
void published_pointer(struct object *p __attribute__((btf_decl_tag("arg:trusted"))),struct object *q){p->next=q;}
'''

reference=r'''
struct object {unsigned long value;struct object *next;unsigned int tail;};
unsigned long reference(struct object *p){return p->value;}
long changed_return(struct object *p,unsigned long x){return 0;}
void changed_arity(void){}
'''

def run(label,cmd):
 r=subprocess.run(list(map(str,cmd)),capture_output=True);(out/(label+'.log')).write_bytes(r.stdout+r.stderr);r.check_returncode()

expected={'absent':{(0,8)},'changed_return':{(0,8)},'changed_arity':{(16,4)},'alias_writer':{(16,4)},'pointer_writer':{(8,8)},'zero_writer':{(8,8)},'crossed':set(),'outside':set(),'dynamic':set(),'qualified':{(0,8)},'incomplete':set(),'annotated':{(0,8)},'const_alias_writer':{(0,8)},'volatile_writer':{(0,8)},'cv_writer':{(0,8)},'source_tag':set(),'source_space':set()}


def main():
    global a, actual, before, facts, line, lines, name, out, p, r, rows, spans
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--tool',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args()
    out=a.out.resolve()
    out.mkdir(exist_ok=True,parents=True)
    (out/'source.c').write_text(source)
    (out/'reference.c').write_text(reference)
    run('source',['clang-18','-O1','-g','-emit-llvm','-c',out/'source.c','-o',out/'source.bc'])
    run('source-disassemble',['llvm-dis-18',out/'source.bc','-o',out/'source.ll'])
    lines=(out/'source.ll').read_text().splitlines(keepends=True)
    lines=[line.replace('ptr ','ptr "ebpfos.typed.object" ',1)
           if line.startswith('define ') and '@published_' in line else line for line in lines]
    (out/'published.ll').write_text(''.join(lines))
    run('published-fixture',['llvm-as-18',out/'published.ll','-o',out/'source.bc'])
    run('reference',['clang-18','-target','bpf','-O1','-g','-c',out/'reference.c','-o',out/'reference.o'])
    before=hashlib.sha256((out/'source.bc').read_bytes()).hexdigest()
    run('fields',[a.tool.resolve(),'--input',out/'source.bc','--btf',out/'reference.o','--table',out/'scalar.tsv','--load-table',out/'fields.tsv','--report',out/'sites.tsv','--pointer-table',out/'pointer.tsv','--nullability',out/'nullability.tsv'])
    rows=list(csv.DictReader((out/'fields.tsv').open(),delimiter='\t'))
    expected.update(published_record={(0,8)},published_pointer={(8,8)},
                    published_const={(0,8)},published_dynamic=set(),published_crossed=set(),
                    published_outside=set(),published_unmatched=set())
    expected.update(qualified={(0,8)},const_alias_writer={(0,8)},cv_writer={(0,8)},annotated={(0,8)})
    for name,spans in expected.items():
     actual={(int(r['offset']),int(r['size']))for r in rows if r['function']==name};assert actual==(spans if name in ('pointer_writer','zero_writer','published_pointer') else scalar_subspans(spans)),(name,actual,spans)
    assert {r['function']for r in rows}<=set(expected)
    facts=list(csv.DictReader((out/'pointer.tsv').open(),delimiter='\t'))
    assert all(r['value_obligation']not in ('nonnull','non_null')for r in facts),facts
    assert hashlib.sha256((out/'source.bc').read_bytes()).hexdigest()==before
    print(f'SOURCE_ARGUMENT_STORAGE cases={len(expected)} instructions_preserved=1 pointer_lifetime_not_inferred=1')
