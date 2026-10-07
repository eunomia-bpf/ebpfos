#!/usr/bin/env python3
"""Check source loop-carried layout facts without granting pointer authority."""
import argparse,ctypes,json,os,random,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
SOURCE=r'''
typedef unsigned long word;
struct opaque;
#ifdef NATIVE_BTF
struct opaque { word state; };
word expose_opaque(struct opaque *p) { return p->state; }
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
 p=argparse.ArgumentParser();p.add_argument('--types',type=Path,required=True);p.add_argument('--container',type=Path,required=True);a=p.parse_args()
 with tempfile.TemporaryDirectory(prefix='loop-facts-',dir=a.types.resolve().parent) as tmp:
  w=Path(tmp);(w/'fixture.c').write_text(SOURCE)
  run('clang','-O1','-g','-target','bpf','-DNATIVE_BTF','-c',w/'fixture.c','-o',w/'native.o')
  run('clang','-O1','-g','-emit-llvm','-c',w/'fixture.c','-o',w/'source.bc')
  env={**os.environ,'EBPFOS_TYPE_BTF':str(w/'native.o')}
  flags=run('llvm-config','--cxxflags','--ldflags','--libs','core','passes','irreader','bitwriter').stdout.split()
  lib=ROOT/'.build/libbpf-syscall-probe/build'
  run('clang++','-O1',ROOT/'experiments/v-verifier/test_loop_pointer_facts.cpp','-I',ROOT/'kernel/tools/lib','-L',lib,'-lbpf','-Wl,-rpath,'+str(lib),'-o',w/'inspect',*flags)
  (w/'control.bc').write_bytes((w/'source.bc').read_bytes())
  facts=run('opt','-load-pass-plugin='+str(a.types.resolve()),'-passes=ebpfos-btf-types,verify',w/'source.bc','-o',w/'candidate-facts.bc',env=env)
  report=json.loads(run('opt','-load-pass-plugin='+str(a.container.resolve()),'-passes=ebpfos-btf-container-reads,verify',w/'candidate-facts.bc','-o',w/'candidate.bc',env=env).stdout)
  assert report['container_read_candidates']==3,report
  assert (w/'candidate-facts.bc').read_bytes()==(w/'candidate.bc').read_bytes()
  print('source facts',json.loads(facts.stdout),'read-only candidates',report,flush=True)
  run(w/'inspect',w/'candidate.bc',w/'native.o','candidate')
  second=json.loads(run('opt','-load-pass-plugin='+str(a.container.resolve()),'-passes=ebpfos-btf-container-reads,verify',w/'candidate.bc','-o',w/'twice.bc',env=env).stdout)
  assert second==report and (w/'candidate.bc').read_bytes()==(w/'twice.bc').read_bytes(),second
  run(w/'inspect',w/'source.bc','atomic',w/'atomic.bc',w/'native.o')
  atomic=json.loads(run('opt','-load-pass-plugin='+str(a.types.resolve()),'-passes=ebpfos-btf-types,verify',w/'atomic.bc','-o',w/'atomic-facts.bc',env=env).stdout)
  assert atomic['loop_pointer_values']==2,atomic
  run(w/'inspect',w/'native.o','tag-next',w/'tagged.btf')
  tagged_env={**env,'EBPFOS_TYPE_BTF':str(w/'tagged.btf')}
  tagged=json.loads(run('opt','-load-pass-plugin='+str(a.types.resolve()),'-passes=ebpfos-btf-types,verify',w/'source.bc','-o',w/'tagged.bc',env=tagged_env).stdout)
  assert tagged['loop_pointer_values']==0,tagged
  # Source facts retain raw null guards. The host owns the complete chain.
  libs=[]
  for arm in ['control','candidate']:
   run('clang','-O2','-shared','-fPIC',w/(arm+'.bc'),'-o',w/(arm+'.so'))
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
  print('anchored source field cycles, selected addresses and nullable edges described; unknown, different, variable, shifted, narrow, atomic and differing-tag edges excluded; IR unchanged; 2000 host source comparisons PASS; no KVM/admission claim')
if __name__=='__main__':main()
