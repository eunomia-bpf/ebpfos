#!/usr/bin/env python3
"""Cross-record constructors keep each source extent and close every sibling use."""
import argparse,json,os,struct,subprocess,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tests"))
from test_abi_frame_types import btf_types
SOURCE=r'''
#define OWN __attribute__((btf_decl_tag("owner")))
#define RCU __attribute__((btf_type_tag("rcu")))
struct link {struct link *next, *prev;};
struct container {unsigned flags; struct link link; unsigned count;};
struct owned {struct link *next OWN; struct link *prev;};
struct frozen {struct link *const next; struct link *prev;};
struct rcu {struct link RCU *next; struct link *prev;};
struct link *escaped;
struct link *loaded_value;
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
void unrelated_loaded(struct container *p,struct link *q) {
 p->link.next=q;q->next=&p->link;q->prev=loaded_value;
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
struct state {struct link *link;unsigned words[4];unsigned ready:1, other:31;};
struct counter {struct state *state;unsigned count;unsigned remaining;};
void scalar_effects(struct state *p,struct counter *q) {
 p->link=(struct link *)q;q->state=p;
 __builtin_memset(p->words,255,sizeof(p->words));p->ready=1;
 __atomic_fetch_add(&q->count,1,__ATOMIC_SEQ_CST);
}
void coalesced_effects(struct state *p,struct counter *q) {
 p->link=(struct link *)q;q->state=p;
 __builtin_memcpy(&q->count,p->words,8);
}
struct saved {struct link *head, *tail; unsigned long count;};
void mixed_choice(struct saved *p,struct saved *q) {
 p->head=q->head;p->tail=q->head ? q->tail : (struct link *)p;p->count=q->count;
 q->head=0;q->tail=(struct link *)q;q->count=0;
}
void mixed_optional(struct saved *p,struct saved *q,struct link *r) {
 mixed_choice(p,q);
 if(r){r->next=0;q->head=r;q->tail=r;q->count=1;}
}
void mixed_followed(struct saved *p,struct saved *q) {
 p->head=q->head;p->tail=q->head ? q->tail : (struct link *)p;
 p->tail->next=0;
}
void mixed_escape(struct saved *p,struct saved *q) {
 p->head=q->head;p->tail=q->head ? q->tail : (struct link *)p;escaped=p->tail;
}
extern struct link *get_link(void);
void mixed_unknown(struct saved *p,struct saved *q) {
 p->head=q->head;p->tail=q->head ? get_link() : (struct link *)p;
}
void mixed_atomic(struct saved *p,struct saved *q) {
 p->head=q->head;p->tail=q->head ? __atomic_load_n(&q->tail,__ATOMIC_SEQ_CST) : (struct link *)p;
}
struct owned_saved {struct link *head, *tail OWN; unsigned long count;};
void mixed_owned(struct saved *p,struct owned_saved *q) {
 p->head=q->head;p->tail=q->head ? q->tail : (struct link *)p;
}
void optional_escape(struct container *p,struct link *q) {
 p->link.next=q;if(q)q->next=&p->link;escaped=q;
}
void fill_pointer(struct state *p,struct counter *q) {
 p->link=(struct link *)q;q->state=p;__builtin_memset(p,255,8);
}
void fill_outside(struct state *p,struct counter *q) {
 p->link=(struct link *)q;q->state=p;__builtin_memset(p->words,255,sizeof(*p));
}
struct owned_counter {struct state *state;unsigned count OWN;};
void owned_effect(struct state *p,struct owned_counter *q) {
 p->link=(struct link *)q;q->state=p;__atomic_fetch_add(&q->count,1,__ATOMIC_SEQ_CST);
}
#ifdef LIFTED_TESTS
#define ADD(p,n) __asm__ volatile("lock xaddl %0,%1" : "+r"(n), "+m"(*(p)) : : "memory", "cc")
void lifted_effects(struct state *p,struct counter *q) {
 unsigned n=1;p->link=(struct link *)q;q->state=p;ADD(&q->count,n);
}
void lifted_pointer(struct state *p,struct counter *q) {
 unsigned n=1;p->link=(struct link *)q;q->state=p;ADD((unsigned *)&q->state,n);
}
void lifted_owned(struct state *p,struct owned_counter *q) {
 unsigned n=1;p->link=(struct link *)q;q->state=p;ADD(&q->count,n);
}
void lifted_outside(struct state *p,struct counter *q) {
 unsigned n=1;p->link=(struct link *)q;q->state=p;ADD((unsigned *)(q+1),n);
}
#endif
'''
def main():
 p=argparse.ArgumentParser(__doc__);p.add_argument('--out',type=Path,required=True)
 for option in ('instruction-plugin','operation-plugin','btf'):p.add_argument('--'+option,type=Path)
 p.add_argument('--type-plugin',type=Path)
 a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);commands=[]
 lifted=all((a.instruction_plugin,a.operation_plugin,a.btf))
 assert lifted or not any((a.instruction_plugin,a.operation_plugin,a.btf))
 def run(name,args,env=None):
  args=list(map(str,args));r=subprocess.run(args,capture_output=True,text=True,env=env);(a.out/(name+'.log')).write_text(r.stdout+r.stderr);commands.append(dict(argv=args,returncode=r.returncode));(a.out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n');r.check_returncode();return r.stdout
 (a.out/'source.c').write_text(SOURCE)
 run('source',['clang-18','-target','bpf','-mcpu=v3','-O1','-g',*(['-DLIFTED_TESTS'] if lifted else []),'-fno-delete-null-pointer-checks','-emit-llvm','-c',a.out/'source.c','-o',a.out/'source.bc'])
 source=a.out/'source.bc'
 if lifted:
  (a.out/'table.tsv').write_text('')
  env=dict(os.environ,EBPFOS_TYPE_BTF=str(a.btf.resolve()),P_X86_TABLE=str((a.out/'table.tsv').resolve()))
  source=a.out/'lifted.bc'
  run('lift',['opt-18','-load-pass-plugin='+str(a.operation_plugin.resolve()),'-load-pass-plugin='+str(a.instruction_plugin.resolve()),'-passes=ebpfos-koperation-bindings,p-x86-lower,verify',a.out/'source.bc','-o',source],env)
 flags=subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader','analysis','transformutils'],text=True).split()
 run('build',['clang++-18',*flags,'-std=c++17','-Ikernel/tools/lib','-Ikernel/tools/include',Path(__file__).with_suffix('.cpp'),'-l:libbpf.so.1','-lelf','-lz','-lzstd','-o',a.out/'check'])
 rows={line.split()[0]:line.split()[1:] for line in run('check',[a.out/'check',source]).splitlines()}
 positive=['pair','volatile_pair','three','scalar_effects','coalesced_effects','unrelated_loaded'];negative=['unknown','escape','followed','owned','frozen','rcu','const_source','tagged_argument','one_past','before','dynamic','partial','atomic_pointer','returned','scalar_sibling','fill_pointer','fill_outside','owned_effect','mixed_followed','mixed_escape','mixed_unknown','mixed_atomic','mixed_owned','optional_escape']
 mixed={'mixed_choice':['1:1','0:1']}
 optional={'optional':['1:1','1:0'],'mixed_optional':['1:1','1:1','1:0']}
 if lifted:positive+=['lifted_effects'];negative+=['lifted_pointer','lifted_owned','lifted_outside']
 for name in positive:assert all(x=='1:1' for x in rows[name]),(name,rows[name])
 for name in negative:assert all(x=='0:0' for x in rows[name]),(name,rows[name])
 for name,expected in optional.items():assert rows[name]==expected,(name,rows[name])
 for name,expected in mixed.items():assert rows[name]==expected,(name,rows[name])
 if a.type_plugin:
  (a.out/'image.c').write_text('unsigned unrelated(unsigned n){return n;}\n')
  run('image',['clang-18','-target','bpf','-g','-c',a.out/'image.c','-o',a.out/'image.o'])
  env=dict(os.environ,EBPFOS_TYPE_BTF=str((a.out/'image.o').resolve()))
  current=source
  for label in ('typed','twice'):
   target=a.out/(label+'.bc')
   run(label,['opt-18','-load-pass-plugin='+str(a.type_plugin.resolve()),'-passes=ebpfos-btf-types,verify',current,'-o',target],env)
   # BPF instruction selection does not implement these excluded atomic pointer
   # accesses. Keep their refusals in the IR graph test; inspect BTF for the other
   # bodies without claiming this negative control compiles or is admitted.
   object_input=a.out/(label+'-object.bc')
   run(label+'-object-input',['llvm-extract-18','--delete','--func=atomic_pointer','--func=mixed_atomic',target,'-o',object_input])
   run(label+'-object',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',object_input,'-o',a.out/(label+'.o')])
   current=target
  # The unsupported mixed_unknown control can independently outline its
  # read-only sibling load. Compare each supported writer's actual body;
  # module-wide diff would also compare that unrelated read helper.
  for name in (*positive,*mixed,*optional):
   before=a.out/(name+'-before.bc');after=a.out/(name+'-after.bc')
   run(name+'-before',['llvm-extract-18','--func='+name,source,'-o',before])
   run(name+'-after',['llvm-extract-18','--func='+name,a.out/'typed.bc','-o',after])
   run(name+'-unchanged',['llvm-diff-18',before,after])
  types=btf_types(a.out/'typed.o');functions={t['name']:i for i,t in types.items() if t['kind']==12}
  tags={(t['target'],t['name'],struct.unpack('<i',t['payload'])[0]) for t in types.values() if t['kind']==17}
  for name in positive:
   for index in range(len(rows[name])):assert (functions[name],'arg:nonnull',index) in tags,(name,index)
  for name,expected in optional.items():
   for index,value in enumerate(expected):
    assert ((functions[name],'arg:nonnull',index) in tags)==(value=='1:1'),(name,index)
  for name,expected in mixed.items():
   for index,value in enumerate(expected):assert (functions[name],'arg:nonnull',index) in tags,(name,index)
  for name in negative:
   if name in ('atomic_pointer','mixed_atomic'):continue
   for index in range(len(rows[name])):assert (functions[name],'arg:nonnull',index) not in tags,(name,index)
  assert btf_types(a.out/'twice.o')==types
 summary=dict(contracts=len(positive)+len(mixed),optional_graphs=len(optional),excluded=len(negative),stock_admission_claim=False,kvm_execution_claim=False);(a.out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n');print(summary)
if __name__=='__main__':main()
