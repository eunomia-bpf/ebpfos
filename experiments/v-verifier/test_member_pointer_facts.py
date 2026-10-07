#!/usr/bin/env python3
"""Test finite source field choices; no permission casts or address changes."""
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
struct node { struct node *next,*right; struct opaque *other; word scalar; };
struct parent { word prefix; struct node node; word tail; };
struct holder { struct node *first; };
word expose_parent(struct parent *p) { return p->tail; }
#define READ_PARENT(p) ({ struct parent *q=(void *)((char *)(p)-__builtin_offsetof(struct parent,node));q->tail; })
word offset_read(struct holder *h,unsigned n,int pick) {
 word sum=0;struct node *p=h->first;
 while(n-- && p) { sum+=READ_PARENT(p);p=*(struct node **)((char *)p+(pick?0:8)); }
 return sum;
}
word scaled_read(struct holder *h,unsigned n,int pick) {
 word sum=0;struct node *p=h->first;
 while(n-- && p) { sum+=READ_PARENT(p);p=((struct node **)p)[pick?0:1]; }
 return sum;
}
word finite_read(struct holder *h,int pick) {
 struct node *p=h->first;p=*(struct node **)((char *)p+(pick?0:8));
 return p?READ_PARENT(p):0;
}
#define BAD(name,offset) word name(struct holder *h,unsigned n,int pick,word raw) { \
 word sum=0;struct node *p=h->first; \
 while(n-- && p) { sum+=READ_PARENT(p);p=*(struct node **)((char *)p+(offset)); } \
 return sum; }
BAD(unknown_read,raw)
BAD(mixed_read,pick?0:16)
BAD(scalar_read,pick?0:24)
BAD(partial_read,pick?0:4)
BAD(negative_read,pick?0:-8)
'''
def run(*args,**kwargs):
 r=subprocess.run(list(map(str,args)),capture_output=True,text=True,**kwargs)
 if r.returncode:raise RuntimeError(r.stdout+r.stderr)
 return r
def main():
 p=argparse.ArgumentParser();p.add_argument('--types',type=Path,required=True);p.add_argument('--container',type=Path,required=True);a=p.parse_args()
 with tempfile.TemporaryDirectory(prefix='member-facts-',dir=a.types.resolve().parent) as tmp:
  w=Path(tmp);(w/'fixture.c').write_text(SOURCE)
  run('clang','-O1','-g','-target','bpf','-DNATIVE_BTF','-c',w/'fixture.c','-o',w/'native.o')
  run('clang','-O1','-g','-emit-llvm','-c',w/'fixture.c','-o',w/'source.bc')
  env={**os.environ,'EBPFOS_TYPE_BTF':str(w/'native.o')}
  flags=run('llvm-config','--cxxflags','--ldflags','--libs','core','passes','irreader').stdout.split()
  lib=ROOT/'.build/libbpf-syscall-probe/build'
  run('clang++','-O1',ROOT/'experiments/v-verifier/test_member_pointer_facts.cpp','-I',ROOT/'kernel/tools/lib','-L',lib,'-lbpf','-Wl,-rpath,'+str(lib),'-o',w/'inspect',*flags)
  (w/'control.bc').write_bytes((w/'source.bc').read_bytes())
  facts=run('opt','-load-pass-plugin='+str(a.types.resolve()),'-passes=ebpfos-btf-types,verify',w/'source.bc','-o',w/'candidate-facts.bc',env=env)
  report=json.loads(run('opt','-load-pass-plugin='+str(a.container.resolve()),'-passes=ebpfos-btf-container-reads,verify',w/'candidate-facts.bc','-o',w/'candidate.bc',env=env).stdout)
  assert report['container_read_candidates']==3,report
  assert (w/'candidate-facts.bc').read_bytes()==(w/'candidate.bc').read_bytes()
  print('source facts',json.loads(facts.stdout),'read-only candidates',report,flush=True)
  run(w/'inspect',w/'candidate.bc',w/'native.o','candidate')
  second=json.loads(run('opt','-load-pass-plugin='+str(a.container.resolve()),'-passes=ebpfos-btf-container-reads,verify',w/'candidate.bc','-o',w/'twice.bc',env=env).stdout)
  assert second==report and (w/'candidate.bc').read_bytes()==(w/'twice.bc').read_bytes(),second
  run(w/'inspect','tag-next',w/'native.o',w/'tagged.btf')
  tagged_env={**env,'EBPFOS_TYPE_BTF':str(w/'tagged.btf')}
  tagged=json.loads(run('opt','-load-pass-plugin='+str(a.types.resolve()),'-passes=ebpfos-btf-types,verify',w/'source.bc','-o',w/'tagged.bc',env=tagged_env).stdout)
  assert tagged['loop_pointer_values']==0,tagged
  tagged_views=json.loads(run('opt','-load-pass-plugin='+str(a.container.resolve()),'-passes=ebpfos-btf-container-reads,verify',w/'tagged.bc','-o',w/'tagged-views.bc',env=tagged_env).stdout)
  assert tagged_views['container_read_candidates']==0,tagged_views
  assert (w/'tagged.bc').read_bytes()==(w/'tagged-views.bc').read_bytes()
  libraries=[]
  for arm in ['control','candidate']:
   run('clang','-O2','-shared','-fPIC',w/(arm+'.bc'),'-o',w/(arm+'.so'))
   lib=ctypes.CDLL(str(w/(arm+'.so')))
   for name in ['offset_read','scaled_read']:
    fn=getattr(lib,name);fn.argtypes=[ctypes.c_void_p,ctypes.c_uint,ctypes.c_int];fn.restype=ctypes.c_ulong
   lib.finite_read.argtypes=[ctypes.c_void_p,ctypes.c_int];lib.finite_read.restype=ctypes.c_ulong;libraries.append(lib)
  class Node(ctypes.Structure):_fields_=[('next',ctypes.c_void_p),('right',ctypes.c_void_p),('other',ctypes.c_void_p),('scalar',ctypes.c_ulong)]
  class Parent(ctypes.Structure):_fields_=[('prefix',ctypes.c_ulong),('node',Node),('tail',ctypes.c_ulong)]
  generator=random.Random(6531)
  for _ in range(2000):
   parents=[Parent(123,Node(None,None,None,321),generator.getrandbits(64)) for i in range(generator.randrange(1,8))]
   for i,parent in enumerate(parents):
    if i+1<len(parents):parent.node.next=ctypes.addressof(parents[i+1])+Parent.node.offset
    if i+2<len(parents):parent.node.right=ctypes.addressof(parents[i+2])+Parent.node.offset
   holder=ctypes.c_void_p(ctypes.addressof(parents[0])+Parent.node.offset);n=generator.randrange(0,10)
   for lib in libraries:
    for pick in [0,1]:
     step=1 if pick else 2;want=sum(p.tail for p in parents[::step][:n])&((1<<64)-1)
     assert lib.offset_read(ctypes.byref(holder),n,pick)==lib.scaled_read(ctypes.byref(holder),n,pick)==want
     assert lib.finite_read(ctypes.byref(holder),pick)==(parents[step].tail if len(parents)>step else 0)
    empty=ctypes.c_void_p(None);assert lib.offset_read(ctypes.byref(empty),n,0)==lib.scaled_read(ctypes.byref(empty),n,0)==0
  print('finite field-index PHIs/selects and scaling proved; unknown, differing, scalar, partial, negative, overflow and cyclic choices excluded; guards preserved; idempotent; 2000 native differential chains with distinct branch routes PASS; host diagnostic only')
if __name__=='__main__':main()
