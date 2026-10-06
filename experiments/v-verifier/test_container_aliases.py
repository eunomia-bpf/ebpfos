#!/usr/bin/env python3
"""Replay identity-PHI enclosing views with LLVM API and native comparisons."""
import argparse,ctypes,json,os,random,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
SOURCE=r'''
typedef unsigned long word;
struct opaque;
#ifdef NATIVE_BTF
struct opaque { word state; };
word expose_opaque(struct opaque *p) { return p->state; }
void *bpf_rdonly_cast(const void *p,unsigned id) { return (void *)p; }
#endif
struct child { word value; struct opaque *other; };
struct parent { word prefix; struct child child; word tail; };
word expose_parent(struct parent *p) { return p->tail; }
#define FIXTURE(name) word name(struct child *c,struct child *other,int pick) { \
 if(!c)return 123;struct parent *q=(void *)((char *)c-__builtin_offsetof(struct parent,child));return q->tail; }
FIXTURE(one) FIXTURE(equal_offset) FIXTURE(different_roots) FIXTURE(different_offsets)
FIXTURE(nullable) FIXTURE(unknown_offset) FIXTURE(narrowed) FIXTURE(cyclic)
word nested(struct child *c,struct child *other,int pick) {
 if(!c)return 123;c->value=3;struct parent *q=(void *)((char *)c-__builtin_offsetof(struct parent,child));return q->tail;
}
word volatile_read(struct child *c,struct child *other,int pick) {
 if(!c)return 123;struct parent *q=(void *)((char *)c-__builtin_offsetof(struct parent,child));return *(volatile word *)&q->tail;
}
word atomic_read(struct child *c,struct child *other,int pick) {
 if(!c)return 123;struct parent *q=(void *)((char *)c-__builtin_offsetof(struct parent,child));
#ifdef NATIVE_BTF
 return q->tail;
#else
 return __atomic_load_n(&q->tail,__ATOMIC_ACQUIRE);
#endif
}
'''
def run(*args,**kwargs):
 r=subprocess.run(list(map(str,args)),capture_output=True,text=True,**kwargs)
 if r.returncode:raise RuntimeError(r.stdout+r.stderr)
 return r
def main():
 p=argparse.ArgumentParser();p.add_argument('--types',type=Path,required=True);p.add_argument('--container',type=Path,required=True);p.add_argument('--control',type=Path,required=True);a=p.parse_args()
 with tempfile.TemporaryDirectory(prefix='container-alias-',dir=a.types.resolve().parent) as tmp:
  w=Path(tmp);(w/'fixture.c').write_text(SOURCE)
  run('clang','-O1','-g','-target','bpf','-DNATIVE_BTF','-c',w/'fixture.c','-o',w/'native.o')
  run('clang','-O1','-g','-emit-llvm','-c',w/'fixture.c','-o',w/'source.bc')
  env={**os.environ,'EBPFOS_TYPE_BTF':str(w/'native.o')};lib=a.types.resolve().parent
  flags=run('llvm-config','--cxxflags','--ldflags','--libs','core','passes','irreader','bitwriter').stdout.split()
  run('clang++','-O1',ROOT/'experiments/v-verifier/test_container_aliases.cpp','-I',ROOT/'kernel/tools/lib','-L',lib,'-lbpf','-Wl,-rpath,'+str(lib),'-o',w/'inspect',*flags)
  run(w/'inspect','--mutate',w/'source.bc',w/'aliases.bc',w/'native.o')
  facts=run('opt','-load-pass-plugin='+str(a.types.resolve()),'-passes=ebpfos-btf-types,verify',w/'aliases.bc','-o',w/'facts.bc',env=env)
  print('types',json.loads(facts.stdout),flush=True)
  for arm,plugin in [('control',a.control),('candidate',a.container)]:
   report=json.loads(run('opt','-load-pass-plugin='+str(plugin.resolve()),'-passes=ebpfos-btf-container-reads,verify',w/'facts.bc','-o',w/(arm+'.bc'),env=env).stdout)
   print(arm,report,flush=True);run(w/'inspect',w/'facts.bc',w/(arm+'.bc'),w/'native.o',arm)
  twice=json.loads(run('opt','-load-pass-plugin='+str(a.container.resolve()),'-passes=ebpfos-btf-container-reads,verify',w/'candidate.bc','-o',w/'twice.bc',env=env).stdout)
  assert twice['container_reads']==0,twice
  (w/'cast.c').write_text('void *bpf_rdonly_cast(const void *p,unsigned id){return (void *)p;}\n');libraries=[]
  names=['one','nested','equal_offset','volatile_read','atomic_read','different_roots']
  for arm in ['control','candidate']:
   run('clang','-O2','-shared','-fPIC',w/(arm+'.bc'),w/'cast.c','-o',w/(arm+'.so'))
   lib=ctypes.CDLL(str(w/(arm+'.so')))
   for name in names:
    fn=getattr(lib,name);fn.argtypes=[ctypes.c_void_p,ctypes.c_void_p,ctypes.c_int];fn.restype=ctypes.c_ulong
   libraries.append(lib)
  class Child(ctypes.Structure):_fields_=[('value',ctypes.c_ulong),('other',ctypes.c_void_p)]
  class Parent(ctypes.Structure):_fields_=[('prefix',ctypes.c_ulong),('child',Child),('tail',ctypes.c_ulong)]
  generator=random.Random(6531)
  for _ in range(2000):
   first=Parent(7,Child(99,None),generator.getrandbits(64));second=Parent(8,Child(88,None),generator.getrandbits(64))
   c=ctypes.addressof(first)+Parent.child.offset;other=ctypes.addressof(second)+Parent.child.offset
   for lib in libraries:
    for name in names:
     for pick in [0,1]:
      first.child.value=99;want=second.tail if name=='different_roots' and not pick else first.tail
      assert getattr(lib,name)(c,other,pick)==want
      assert first.child.value==(3 if name=='nested' else 99)
     assert getattr(lib,name)(None,other,0)==123
  print('identity PHIs, nested aliases and equal-offset selects retain enclosing reads; different roots/offsets, nullable, unknown, narrowed and cyclic aliases excluded; stores, atomic/volatile attributes and raw guards preserved; idempotent; 2000 native differentials PASS; host diagnostic only')
if __name__=='__main__':main()
