#!/usr/bin/env python3
"""Prove native loop-carried types and retain guards and exact addresses."""
import argparse,ctypes,json,os,random,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
SOURCE=r'''
typedef unsigned long word;
struct opaque;
#ifdef NATIVE_BTF
struct opaque { word state; };
word expose_opaque(struct opaque *p) { return p->state; }
void *bpf_rdonly_cast(const void *obj__ign,unsigned int btf_id__k) { return (void *)obj__ign; }
#endif
struct node { struct node *next, *right; struct opaque *other; };
struct parent { word prefix; struct node node; word tail; };
struct holder { struct node *first; };
word expose_parent(struct parent *p) { return p->tail; }
word loop_read(struct holder *h,unsigned n) {
 word sum=0;struct node *p=h->first;
 while(n-- && p) {
  struct parent *q=(void *)((char *)p-__builtin_offsetof(struct parent,node));
  sum+=q->tail;p=p->next;
 }
 return sum;
}
word nullable_read(struct holder *h,unsigned n,int stop) {
 word sum=0;struct node *p=h->first;
 while(n-- && p) {
  struct parent *q=(void *)((char *)p-__builtin_offsetof(struct parent,node));
  sum+=q->tail;p=stop?(void *)0:p->next;
 }
 return sum;
}
word branch_read(struct holder *h,unsigned n,int pick) {
 word sum=0;struct node *p=h->first;
 while(n-- && p) {
  struct parent *q=(void *)((char *)p-__builtin_offsetof(struct parent,node));
  sum+=q->tail;p=*(pick?&p->next:&p->right);
 }
 return sum;
}
word unknown_read(struct holder *h,unsigned n,word raw) {
 word sum=0;struct node *p=h->first;
 while(n-- && p) {
  struct parent *q=(void *)((char *)p-__builtin_offsetof(struct parent,node));
  sum+=q->tail;p=(void *)raw;
 }
 return sum;
}
word different_read(struct holder *h,unsigned n) {
 word sum=0;struct node *p=h->first;
 while(n-- && p) {
  struct parent *q=(void *)((char *)p-__builtin_offsetof(struct parent,node));
  sum+=q->tail;p=(void *)p->other;
 }
 return sum;
}
word variable_read(struct holder *h,unsigned n,word step) {
 word sum=0;struct node *p=h->first;
 while(n-- && p) {
  struct parent *q=(void *)((char *)p-__builtin_offsetof(struct parent,node));
  sum+=q->tail;p=(void *)((char *)p+step);
 }
 return sum;
}
word shifted_read(struct holder *h,unsigned n) {
 word sum=0;struct node *p=h->first;
 while(n-- && p) {
  struct parent *q=(void *)((char *)p-__builtin_offsetof(struct parent,node));
  sum+=q->tail;p=(void *)((char *)p+8);
 }
 return sum;
}
word narrow_read(struct holder *h,unsigned n) {
 word sum=0;struct node *p=h->first;
 while(n-- && p) {
  struct parent *q=(void *)((char *)p-__builtin_offsetof(struct parent,node));
  sum+=q->tail;p=(void *)(word)(unsigned)(word)p;
 }
 return sum;
}
'''
def run(*args,**kwargs):
 r=subprocess.run(list(map(str,args)),capture_output=True,text=True,**kwargs)
 if r.returncode:raise RuntimeError(r.stdout+r.stderr)
 return r

def main():
 p=argparse.ArgumentParser();p.add_argument('--types',type=Path,required=True);p.add_argument('--control-types',type=Path,required=True);p.add_argument('--container',type=Path,required=True);a=p.parse_args()
 with tempfile.TemporaryDirectory(prefix='loop-facts-',dir=a.types.resolve().parent) as tmp:
  w=Path(tmp);(w/'fixture.c').write_text(SOURCE)
  run('clang','-O1','-g','-target','bpf','-DNATIVE_BTF','-c',w/'fixture.c','-o',w/'native.o')
  run('clang','-O1','-g','-emit-llvm','-c',w/'fixture.c','-o',w/'source.bc')
  env={**os.environ,'EBPFOS_TYPE_BTF':str(w/'native.o')}
  flags=run('llvm-config','--cxxflags','--ldflags','--libs','core','passes','irreader','bitwriter').stdout.split()
  lib=ROOT/'.build/libbpf-syscall-probe/build'
  run('clang++','-O1',ROOT/'experiments/v-verifier/test_loop_pointer_facts.cpp','-I',ROOT/'kernel/tools/lib','-L',lib,'-lbpf','-Wl,-rpath,'+str(lib),'-o',w/'inspect',*flags)
  for arm,plugin in [('control',a.control_types),('candidate',a.types)]:
   facts=run('opt','-load-pass-plugin='+str(plugin.resolve()),'-passes=ebpfos-btf-types,verify',w/'source.bc','-o',w/(arm+'-facts.bc'),env=env)
   report=json.loads(run('opt','-load-pass-plugin='+str(a.container.resolve()),'-passes=ebpfos-btf-container-reads,verify',w/(arm+'-facts.bc'),'-o',w/(arm+'.bc'),env=env).stdout)
   print(arm,json.loads(facts.stdout),report,flush=True)
   run(w/'inspect',w/(arm+'.bc'),w/'native.o',arm)
  twice=json.loads(run('opt','-load-pass-plugin='+str(a.container.resolve()),'-passes=ebpfos-btf-container-reads,verify',w/'candidate.bc','-o',w/'twice.bc',env=env).stdout)
  assert twice['container_reads']==0,twice
  run(w/'inspect',w/'source.bc','atomic',w/'atomic.bc',w/'native.o')
  atomic=json.loads(run('opt','-load-pass-plugin='+str(a.types.resolve()),'-passes=ebpfos-btf-types,verify',w/'atomic.bc','-o',w/'atomic-facts.bc',env=env).stdout)
  assert atomic['loop_pointer_values']==2,atomic
  run(w/'inspect',w/'native.o','tag-next',w/'tagged.btf')
  tagged_env={**env,'EBPFOS_TYPE_BTF':str(w/'tagged.btf')}
  tagged=json.loads(run('opt','-load-pass-plugin='+str(a.types.resolve()),'-passes=ebpfos-btf-types,verify',w/'source.bc','-o',w/'tagged.bc',env=tagged_env).stdout)
  assert tagged['loop_pointer_values']==0,tagged
  # Readonly casts retain raw null guards. The chain is real allocated storage.
  (w/'cast.c').write_text('void *bpf_rdonly_cast(const void *p,unsigned id){return (void *)p;}\n')
  libs=[]
  for arm in ['control','candidate']:
   run('clang','-O2','-shared','-fPIC',w/(arm+'.bc'),w/'cast.c','-o',w/(arm+'.so'))
   lib=ctypes.CDLL(str(w/(arm+'.so')))
   lib.branch_read.argtypes=[ctypes.c_void_p,ctypes.c_uint,ctypes.c_int];lib.branch_read.restype=ctypes.c_ulong
   lib.loop_read.argtypes=[ctypes.c_void_p,ctypes.c_uint];lib.loop_read.restype=ctypes.c_ulong
   lib.nullable_read.argtypes=[ctypes.c_void_p,ctypes.c_uint,ctypes.c_int];lib.nullable_read.restype=ctypes.c_ulong
   libs.append(lib)
  class Node(ctypes.Structure):_fields_=[('next',ctypes.c_void_p),('right',ctypes.c_void_p),('other',ctypes.c_void_p)]
  class Parent(ctypes.Structure):_fields_=[('prefix',ctypes.c_ulong),('node',Node),('tail',ctypes.c_ulong)]
  generator=random.Random(6531)
  for _ in range(2000):
   parents=[Parent(123,Node(None,None,None),generator.getrandbits(64)) for i in range(generator.randrange(1,8))]
   for i in range(len(parents)-1):parents[i].node.next=parents[i].node.right=ctypes.addressof(parents[i+1])+Parent.node.offset
   holder=ctypes.c_void_p(ctypes.addressof(parents[0])+Parent.node.offset)
   n=generator.randrange(0,10);want=sum(p.tail for p in parents[:n])&((1<<64)-1)
   for lib in libs:
    assert lib.loop_read(ctypes.byref(holder),n)==want
    assert lib.branch_read(ctypes.byref(holder),n,0)==lib.branch_read(ctypes.byref(holder),n,1)==want
    assert lib.nullable_read(ctypes.byref(holder),n,1)==(parents[0].tail if n else 0)
    empty=ctypes.c_void_p(None);assert lib.loop_read(ctypes.byref(empty),n)==0
  print('anchored native field cycles, selected field addresses and nullable edges proved; unknown, different, variable, shifted, narrow, atomic and differing-tag edges excluded; idempotent; 2000 native differential chains PASS; host diagnostic only')
if __name__=='__main__':main()
