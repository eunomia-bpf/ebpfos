from tests.compiler.ir import scalar_subspans
"""Original return layouts name writes without a surviving native prototype."""

from pathlib import Path

import argparse,csv,hashlib,subprocess

source=r'''
struct object {unsigned long value;struct object *next;unsigned int tail;};
typedef struct object object_alias;
struct skew {unsigned long value;struct skew *next;unsigned int tail;};
struct pointee {unsigned int count;};
struct nested {struct pointee *target;unsigned long value;};
extern void *allocate(void);
struct object *absent(unsigned long x){struct object *p=allocate();if(p)p->value=x;return p;}
struct object *changed_return(unsigned long x){struct object *p=allocate();if(p)p->tail=x;return p;}
struct object *changed_arity(unsigned long x){struct object *p=allocate();if(p)p->value=x;return p;}
object_alias *alias_return(unsigned long x){object_alias *p=allocate();if(p)p->tail=x;return p;}
struct object *pointer_writer(struct object *q){struct object *p=allocate();if(p)p->next=q;return p;}
struct object *zero_writer(unsigned long x){struct object *p=allocate();if(p)p->next=0;return p;}
struct object *two_roots(unsigned long x){struct object *p=allocate(),*q=allocate();if(p)p->value=x;return x?p:q;}
struct object *different_root(unsigned long x){struct object *p=allocate(),*q=allocate();if(p)p->value=x;return q;}
struct object *offset_return(unsigned long x){struct object *p=allocate();if(p)p->value=x;return p+1;}
const struct object *qualified(unsigned long x){struct object *p=allocate();if(p)p->value=x;return p;}
struct hidden;
struct hidden *incomplete(unsigned long x){void *p=allocate();if(p)*(unsigned long *)p=x;return p;}
struct object *integer_root(unsigned long x){struct object *p=(void *)x;p->value=x;return p;}
void *erased_return(unsigned long x){struct object *p=allocate();if(p)p->value=x;return p;}
struct skew *changed_layout(unsigned long x){struct skew *p=allocate();if(p)p->value=x;return p;}
struct object *padding(unsigned long x){struct object *p=allocate();if(p)*((char *)p+20)=x;return p;}
struct object *outside(unsigned long x){struct object *p=allocate();if(p)*(unsigned long *)((char *)p+24)=x;return p;}
struct nested *nominal_target(unsigned long x){struct nested *p=allocate();if(p)p->value=x;return p;}
'''

reference=r'''
struct object {unsigned long value;struct object *next;unsigned int tail;};
struct skew {void *value;unsigned long next;unsigned int tail;};
struct pointee {unsigned long count;};
struct nested {struct pointee *target;unsigned long value;};
unsigned long reference(struct object *p,struct skew *q){return p->value+q->next;}
long changed_return(unsigned long x){return 0;}
void changed_arity(void){}
struct nested *nominal_target(unsigned long x){return 0;}
'''

def run(label,cmd):
 r=subprocess.run(list(map(str,cmd)),capture_output=True);(out/(label+'.log')).write_bytes(r.stdout+r.stderr);r.check_returncode()

expected={'absent':{(0,8)},'changed_return':{(16,4)},'changed_arity':{(0,8)},'alias_return':{(16,4)},'pointer_writer':{(8,8)},'zero_writer':{(8,8)},'two_roots':set(),'different_root':set(),'offset_return':set(),'qualified':set(),'incomplete':set(),'integer_root':set(),'erased_return':set(),'changed_layout':set(),'padding':set(),'outside':set(),'nominal_target':{(8,8)}}


def main():
    global a, actual, before, facts, name, out, p, r, rows, spans
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--tool',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args()
    out=a.out.resolve()
    out.mkdir(exist_ok=True,parents=True)
    (out/'source.c').write_text(source)
    (out/'reference.c').write_text(reference)
    run('source',['clang-18','-O1','-g','-emit-llvm','-c',out/'source.c','-o',out/'source.bc'])
    run('reference',['clang-18','-target','bpf','-O1','-g','-c',out/'reference.c','-o',out/'reference.o'])
    before=hashlib.sha256((out/'source.bc').read_bytes()).hexdigest()
    run('fields',[a.tool.resolve(),'--input',out/'source.bc','--btf',out/'reference.o','--table',out/'scalar.tsv','--load-table',out/'fields.tsv','--report',out/'sites.tsv','--pointer-table',out/'pointer.tsv','--nullability',out/'nullability.tsv'])
    rows=list(csv.DictReader((out/'fields.tsv').open(),delimiter='\t'))
    for name,spans in expected.items():
     actual={(int(r['offset']),int(r['size']))for r in rows if r['function']==name};assert actual==(spans if name in ('pointer_writer','zero_writer','published_pointer') else scalar_subspans(spans)),(name,actual,spans)
    assert {r['function']for r in rows}<=set(expected)
    facts=list(csv.DictReader((out/'pointer.tsv').open(),delimiter='\t'))
    assert all(r['value_obligation']not in ('nonnull','non_null')for r in facts),facts
    assert hashlib.sha256((out/'source.bc').read_bytes()).hexdigest()==before
    print('SOURCE_RETURN_STORAGE cases=17 instructions_preserved=1 pointer_lifetime_not_inferred=1')
