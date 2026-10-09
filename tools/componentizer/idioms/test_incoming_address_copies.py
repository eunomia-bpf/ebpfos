#!/usr/bin/env python3
"""Saving an incoming read address cannot create writable pointee authority."""
import argparse,json,subprocess
from pathlib import Path
SOURCE=r'''
#define OWN __attribute__((btf_decl_tag("owner")))
#define RCU __attribute__((btf_type_tag("rcu")))
struct input { unsigned n; };
struct out { const struct input *saved; unsigned n; };
struct frozen { const struct input *const saved; unsigned n; };
struct owned { const struct input *saved OWN; unsigned n; };
struct rcu { const struct input RCU *saved; unsigned n; };
const struct input *escaped;
extern void unknown(const struct input *);
void copy(struct out *o,const struct input *p) {o->saved=p;o->n=p->n;}
__attribute__((noinline)) unsigned read_flags(unsigned seed,const struct input *p) {return p?p->n+seed:seed;}
void copy_call(struct out *o,const struct input *p) {o->saved=p;o->n=read_flags(7,p);}
__attribute__((noinline)) unsigned write_flags(unsigned seed,struct input *p) {p->n+=seed;return p->n;}
void write_call(struct out *o,struct input *p) {o->saved=p;o->n=write_flags(7,p);}
void volatile_read(struct out *o,const volatile struct input *p) {o->saved=(const struct input *)p;o->n=p->n;}
void nullable(struct out *o,const struct input *p) {o->saved=p;o->n=p?p->n:0;}
void write_input(struct out *o,struct input *p) {o->saved=p;p->n=1;}
void atomic_read(struct out *o,const struct input *p) {o->saved=p;o->n=__atomic_load_n(&p->n,__ATOMIC_SEQ_CST);}
void atomic_store(struct out *o,const struct input *p) {__atomic_store_n(&o->saved,p,__ATOMIC_SEQ_CST);o->n=p->n;}
void unknown_call(struct out *o,const struct input *p) {o->saved=p;unknown(p);}
void escape(struct out *o,const struct input *p) {o->saved=p;escaped=p;}
void owned_slot(struct owned *o,const struct input *p) {o->saved=p;o->n=p->n;}
void const_slot(struct frozen *o,const struct input *p) {*(const struct input **)&o->saved=p;o->n=p->n;}
void rcu_slot(struct rcu *o,const struct input *p) {o->saved=p;o->n=p->n;}
void rcu_input(struct out *o,const struct input RCU *p) {o->saved=p;o->n=p->n;}
void owned_input(struct out *o,const struct input *p OWN) {o->saved=p;o->n=p->n;}
void partial(struct out *o,const struct input *p) {*(const struct input **)((char *)o+4)=p;o->n=p->n;}
void unbounded(struct out *o,const struct input *p,unsigned long n) {o[n].saved=p;o[n].n=p->n;}
struct bundle {unsigned pad; struct input nested; struct input *opaque;};
struct view_out {const struct input *saved; unsigned n; const struct input *opaque;};
struct owned_bundle {unsigned pad; struct input nested; struct input *opaque OWN;};
void bounded_view(struct view_out *o,struct bundle *p) {o->saved=&p->nested;o->n=p->nested.n;o->opaque=p->opaque;}
void const_view(struct view_out *o,const struct bundle *p) {o->saved=&p->nested;o->n=p->nested.n;o->opaque=p->opaque;}
void nullable_view(struct view_out *o,struct bundle *p) {o->n=0;if(p){o->saved=&p->nested;o->n=p->nested.n;}}
void one_past(struct view_out *o,struct bundle *p) {o->saved=(struct input *)(p+1);o->n=p->nested.n;}
void before_object(struct view_out *o,struct bundle *p) {o->saved=(struct input *)((char *)p-4);o->n=p->nested.n;}
void variable_view(struct view_out *o,struct bundle *p,unsigned n) {o->saved=(struct input *)((char *)p+n);o->n=p->nested.n;}
void opaque_dereference(struct view_out *o,struct bundle *p) {o->saved=&p->nested;o->n=p->opaque->n;}
void owned_pointer_read(struct view_out *o,struct owned_bundle *p) {o->saved=&p->nested;o->n=p->nested.n;o->opaque=p->opaque;}
void const_source_write(struct view_out *o,const struct bundle *p) {o->saved=&p->nested;o->n=p->nested.n;((struct bundle *)p)->nested.n=2;}
void const_owned_pointer_read(struct view_out *o,const struct owned_bundle *p) {o->saved=&p->nested;o->n=p->nested.n;o->opaque=p->opaque;}
void atomic_pointer_read(struct view_out *o,struct bundle *p) {o->saved=&p->nested;o->n=p->nested.n;o->opaque=__atomic_load_n(&p->opaque,__ATOMIC_SEQ_CST);}
void derived_escape(struct view_out *o,struct bundle *p) {o->saved=&p->nested;o->n=p->nested.n;escaped=&p->nested;}
'''
def main():
 p=argparse.ArgumentParser(__doc__);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 commands=[]
 def run(name,args):
  args=list(map(str,args));r=subprocess.run(args,capture_output=True,text=True);(a.out/(name+'.log')).write_text(r.stdout+r.stderr);commands.append(dict(argv=args,returncode=r.returncode));(a.out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n');r.check_returncode();return r.stdout
 (a.out/'source.c').write_text(SOURCE)
 run('source',['clang-18','-target','bpf','-mcpu=v3','-O1','-g','-fno-delete-null-pointer-checks','-emit-llvm','-c',a.out/'source.c','-o',a.out/'source.bc'])
 flags=subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader','analysis','transformutils'],text=True).split()
 run('build',['clang++-18',*flags,'-std=c++17','-Ikernel/tools/lib','-Ikernel/tools/include',Path(__file__).with_suffix('.cpp'),'-l:libbpf.so.1','-lelf','-lz','-lzstd','-o',a.out/'check'])
 result=run('check',[a.out/'check',a.out/'source.bc']);rows={n:(int(i),int(w)) for n,i,w in (s.split() for s in result.splitlines())}
 positive=['copy','copy_call','extracted_copy','volatile_read','nullable','bounded_view','const_view','nullable_view'];negative=['write_input','write_call','changed_call','atomic_read','atomic_store','unknown_call','escape','owned_slot','const_slot','rcu_slot','rcu_input','owned_input','partial','unbounded','one_past','before_object','variable_view','opaque_dereference','owned_pointer_read','atomic_pointer_read','derived_escape','const_source_write','const_owned_pointer_read']
 for n in positive:assert rows[n]==(1,1),(n,rows[n])
 for n in negative:
  # A mutable input may now participate in the separately closed multi-record
  # writer proof. It remains excluded from the read-only address-copy proof.
  expected=(0,1) if n=='write_input' else (0,0)
  assert rows[n]==expected,(n,rows[n])
 summary=dict(closed_copies=len(positive),excluded=len(negative),extracted_read_contract_checked=True,changed_definition_rechecked=True,stock_admission_claim=False,kvm_execution_claim=False);(a.out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n');print(summary)
if __name__=='__main__':main()
