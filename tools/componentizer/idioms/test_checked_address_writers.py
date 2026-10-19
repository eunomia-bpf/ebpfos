"""A checked address dependency preserves only its original source write spans."""
import argparse
import csv
import subprocess
from pathlib import Path

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--tool',type=Path,required=True)
p.add_argument('--out',type=Path,required=True)
a=p.parse_args();out=a.out.resolve();out.mkdir(parents=True,exist_ok=True)
record='struct object {unsigned long value;struct object *next;unsigned long tail;};\n'
source=record+r'''
static inline struct object *pin(struct object *p) {
  struct object *q;asm volatile("" : "=r"(q) : "0"(p));return q;
}
void scalar(struct object *p,unsigned long x){pin(p)->value=x;}
void chained(struct object *p,unsigned long x){pin(pin(p))->tail=x;}
void pointer(struct object *p,struct object *q){pin(p)->next=q;}
void unrelated(void *p,unsigned long x){pin(p)->value=x;}
void outside(struct object *p,unsigned long x){pin(p)[1].value=x;}
void negative(struct object *p,unsigned long x){pin(p)[-1].value=x;}
void independent(struct object *p,unsigned long x){
  struct object *q;asm volatile("" : "=r"(q) : "r"(p));q->value=x;
}
void other_asm(struct object *p,unsigned long x){
  struct object *q;asm volatile("# unknown operation" : "=r"(q) : "0"(p));q->value=x;
}
void unbound(struct object *p,void *q,unsigned long x,int choose){
  pin(choose?p:q)->value=x;
}
void integer_address(unsigned long p,unsigned long x){
  unsigned long q;asm volatile("" : "=r"(q) : "0"(p));((struct object *)q)->value=x;
}
'''
reference=record+r'''
void scalar(struct object *p,unsigned long x){p->value=x;}
void chained(struct object *p,unsigned long x){p->tail=x;}
void pointer(struct object *p,struct object *q){p->next=q;}
void unrelated(void *p,unsigned long x){}
void outside(struct object *p,unsigned long x){}
void negative(struct object *p,unsigned long x){}
void independent(struct object *p,unsigned long x){}
void other_asm(struct object *p,unsigned long x){}
void unbound(struct object *p,void *q,unsigned long x,int choose){}
void integer_address(unsigned long p,unsigned long x){}
'''
def run(label,argv):
    r=subprocess.run(list(map(str,argv)),capture_output=True)
    (out/(label+'.log')).write_bytes(r.stdout+r.stderr);r.check_returncode()
(out/'source.c').write_text(source);(out/'reference.c').write_text(reference)
run('source',['clang-18','-O1','-g','-emit-llvm','-c',out/'source.c','-o',out/'source.bc'])
run('disassemble',['llvm-dis-18',out/'source.bc','-o',out/'source.ll'])
# Clang C asm adds target flag clobbers. Exercise the exact dependency emitted
# by the LLVM pass, rather than claiming those other asm shapes are equivalent.
ir=(out/'source.ll').read_text().replace('=r,0,~{dirflag},~{fpsr},~{flags}','=r,0')
(out/'checked.ll').write_text(ir)
run('assemble',['llvm-as-18',out/'checked.ll','-o',out/'checked.bc'])
run('reference',['clang-18','-target','bpf','-O1','-g','-c',out/'reference.c','-o',out/'reference.o'])
run('fields',[a.tool.resolve(),'--input',out/'checked.bc','--btf',out/'reference.o',
              '--table',out/'writers.tsv','--report',out/'sites.tsv','--load-table',out/'load.tsv'])
with(out/'load.tsv').open()as f:rows=list(csv.DictReader(f,delimiter='\t'))
actual={(r['function'],int(r['offset']),int(r['size']))for r in rows}
expected={('scalar',0,8),('chained',16,8),('pointer',8,8)}
assert expected<=actual,(actual,expected)
for name,offset,width in actual:
    assert name in {'scalar','chained','pointer'},(name,offset,width)
    begin=16 if name=='chained'else 8 if name=='pointer'else 0
    assert begin<=offset and offset+width<=begin+8,(name,offset,width)
    if name=='pointer':assert(offset,width)==(8,8)
print('10 checked-address writer controls pass; 3 exact spans, 7 refusals')
