"""Source write destinations without a surviving native function signature."""
from pathlib import Path
import argparse,csv,hashlib,subprocess
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--tool',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve();out.mkdir(exist_ok=True,parents=True)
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
struct hidden;
void incomplete(struct hidden *p,unsigned long x){*(unsigned long *)p=x;}
void annotated(struct object *p __attribute__((btf_decl_tag("arg:untrusted"))),unsigned long x){p->value=x;}
'''
reference=r'''
struct object {unsigned long value;struct object *next;unsigned int tail;};
unsigned long reference(struct object *p){return p->value;}
long changed_return(struct object *p,unsigned long x){return 0;}
void changed_arity(void){}
'''
def run(label,cmd):
 r=subprocess.run(list(map(str,cmd)),capture_output=True);(out/(label+'.log')).write_bytes(r.stdout+r.stderr);r.check_returncode()
(out/'source.c').write_text(source);(out/'reference.c').write_text(reference)
run('source',['clang-18','-O1','-g','-emit-llvm','-c',out/'source.c','-o',out/'source.bc'])
run('reference',['clang-18','-target','bpf','-O1','-g','-c',out/'reference.c','-o',out/'reference.o'])
before=hashlib.sha256((out/'source.bc').read_bytes()).hexdigest()
run('fields',[a.tool.resolve(),'--input',out/'source.bc','--btf',out/'reference.o','--table',out/'scalar.tsv','--load-table',out/'fields.tsv','--report',out/'sites.tsv','--pointer-table',out/'pointer.tsv','--nullability',out/'nullability.tsv'])
rows=list(csv.DictReader((out/'fields.tsv').open(),delimiter='\t'))
expected={'absent':{(0,8)},'changed_return':{(0,8)},'changed_arity':{(16,4)},'alias_writer':{(16,4)},'pointer_writer':{(8,8)},'zero_writer':{(8,8)},'crossed':set(),'outside':set(),'dynamic':set(),'qualified':set(),'incomplete':set(),'annotated':set()}
for name,spans in expected.items():
 actual={(int(r['offset']),int(r['size']))for r in rows if r['function']==name};assert actual==spans,(name,actual,spans)
assert {r['function']for r in rows}<=set(expected)
facts=list(csv.DictReader((out/'pointer.tsv').open(),delimiter='\t'))
assert all(r['value_obligation']not in ('nonnull','non_null')for r in facts),facts
assert hashlib.sha256((out/'source.bc').read_bytes()).hexdigest()==before
print('SOURCE_ARGUMENT_STORAGE cases=12 instructions_preserved=1 pointer_lifetime_not_inferred=1')
