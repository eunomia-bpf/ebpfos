#!/usr/bin/env python3
"""Cross-record constructors keep each source extent and close every sibling use."""
import argparse,json,subprocess
from pathlib import Path
SOURCE=r'''
#define OWN __attribute__((btf_decl_tag("owner")))
#define RCU __attribute__((btf_type_tag("rcu")))
struct link {struct link *next, *prev;};
struct container {unsigned flags; struct link link; unsigned count;};
struct owned {struct link *next OWN; struct link *prev;};
struct frozen {struct link *const next; struct link *prev;};
struct rcu {struct link RCU *next; struct link *prev;};
struct link *escaped;
extern void consume(struct link *);
void pair(struct container *p,struct link *q) {
 p->count=1;p->link.next=q;p->link.prev=&p->link;q->next=&p->link;q->prev=q;
}
void volatile_pair(struct container *p,struct link *q) {
 p->count=1;*(struct link *volatile *)&p->link.next=q;
 *(struct link *volatile *)&q->next=&p->link;
}
void three(struct container *p,struct link *q,struct link *r) {
 p->count=1;p->link.next=q;q->next=r;r->next=&p->link;
}
void unknown(struct container *p,struct link *q) {pair(p,q);consume(q);}
void escape(struct container *p,struct link *q) {p->link.next=q;q->next=&p->link;escaped=q;}
void followed(struct container *p,struct link *q) {p->link.next=q;q->next=&p->link;q->prev->next=q;}
void owned(struct container *p,struct owned *q) {p->link.next=(struct link *)q;q->next=&p->link;}
void frozen(struct container *p,struct frozen *q) {p->link.next=(struct link *)q;*(struct link **)&q->next=&p->link;}
void rcu(struct container *p,struct rcu *q) {p->link.next=(struct link *)q;q->next=&p->link;}
void const_source(const struct container *p,struct link *q) {q->next=(struct link *)&p->link;((struct container *)p)->link.next=q;}
void tagged_argument(struct container *p,struct link *q OWN) {p->link.next=q;q->next=&p->link;}
void one_past(struct container *p,struct link *q) {p->link.next=q;q->next=(struct link *)(p+1);}
void before(struct container *p,struct link *q) {p->link.next=q;q->next=(struct link *)((char *)p-1);}
void dynamic(struct container *p,struct link *q,unsigned n) {p->link.next=q;q->next=(struct link *)((char *)p+n);}
void partial(struct container *p,struct link *q) {p->link.next=q;*(struct link **)((char *)q+4)=&p->link;}
void atomic_pointer(struct container *p,struct link *q) {p->link.next=q;__atomic_store_n(&q->next,&p->link,__ATOMIC_SEQ_CST);}
void optional(struct container *p,struct link *q) {p->link.next=q;if(q)q->next=&p->link;}
struct link *returned(struct container *p,struct link *q) {p->link.next=q;q->next=&p->link;return q;}
void scalar_sibling(struct container *p,struct link *q) {p->link.next=q;q->next=&p->link;*(struct link **)&p->count=q;}
'''
def main():
 p=argparse.ArgumentParser(__doc__);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);commands=[]
 def run(name,args):
  args=list(map(str,args));r=subprocess.run(args,capture_output=True,text=True);(a.out/(name+'.log')).write_text(r.stdout+r.stderr);commands.append(dict(argv=args,returncode=r.returncode));(a.out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n');r.check_returncode();return r.stdout
 (a.out/'source.c').write_text(SOURCE)
 run('source',['clang-18','-target','bpf','-mcpu=v3','-O1','-g','-fno-delete-null-pointer-checks','-emit-llvm','-c',a.out/'source.c','-o',a.out/'source.bc'])
 flags=subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader','analysis','transformutils'],text=True).split()
 run('build',['clang++-18',*flags,'-std=c++17','-Ikernel/tools/lib','-Ikernel/tools/include',Path(__file__).with_suffix('.cpp'),'-l:libbpf.so.1','-lelf','-lz','-lzstd','-o',a.out/'check'])
 rows={line.split()[0]:line.split()[1:] for line in run('check',[a.out/'check',a.out/'source.bc']).splitlines()}
 positive=['pair','volatile_pair','three'];negative=['unknown','escape','followed','owned','frozen','rcu','const_source','tagged_argument','one_past','before','dynamic','partial','atomic_pointer','optional','returned','scalar_sibling']
 for name in positive:assert all(x=='1:1' for x in rows[name]),(name,rows[name])
 for name in negative:assert all(x=='0:0' for x in rows[name]),(name,rows[name])
 summary=dict(contracts=len(positive),excluded=len(negative),stock_admission_claim=False,kvm_execution_claim=False);(a.out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n');print(summary)
if __name__=='__main__':main()
