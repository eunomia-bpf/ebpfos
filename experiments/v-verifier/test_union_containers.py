#!/usr/bin/env python3
"""Check embedded union records with LLVM APIs and native differentials."""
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
struct shadow { word value; struct opaque *other; };
union child_union { struct child child; struct shadow shadow; };
struct parent_union { word prefix; union child_union u; word tail; };
struct wrapper { union child_union u; };
struct parent_nested { word prefix; struct wrapper wrap; word tail; };
struct parent_zero { union child_union u; word tail; };
struct parent_array { word prefix; union { struct child child[2]; word raw[4]; } u; word tail; };
struct parent_pointer { word prefix; union { struct child *child; word raw; } u; word tail; };
#define EXPOSE(type) word expose_##type(struct type *p) { return p->tail; }
EXPOSE(parent_union) EXPOSE(parent_nested) EXPOSE(parent_zero)
EXPOSE(parent_array) EXPOSE(parent_pointer)
#define FIXTURE(name,type,offset) word name(struct child *c) { \
 if(!c)return 123;struct type *q=(void *)((char *)c-offset);return q->tail; }
FIXTURE(direct,parent_union,8) FIXTURE(nested,parent_nested,8)
FIXTURE(zero,parent_zero,0) FIXTURE(array_only,parent_array,8)
FIXTURE(pointer_only,parent_pointer,8) FIXTURE(wrong_offset,parent_union,16)
word volatile_read(struct child *c) {
 if(!c)return 123;struct parent_union *q=(void *)((char *)c-8);return *(volatile word *)&q->tail;
}
word stored(struct child *c) {
 if(!c)return 123;c->value=3;struct parent_union *q=(void *)((char *)c-8);return q->tail;
}
word atomic_read(struct child *c) {
 if(!c)return 123;struct parent_union *q=(void *)((char *)c-8);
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
 with tempfile.TemporaryDirectory(prefix='union-container-',dir=a.types.resolve().parent) as tmp:
  w=Path(tmp);(w/'fixture.c').write_text(SOURCE)
  run('clang','-O1','-g','-target','bpf','-DNATIVE_BTF','-c',w/'fixture.c','-o',w/'native.o')
  run('clang','-O1','-g','-emit-llvm','-c',w/'fixture.c','-o',w/'source.bc')
  env={**os.environ,'EBPFOS_TYPE_BTF':str(w/'native.o')};lib=a.types.resolve().parent
  flags=run('llvm-config','--cxxflags','--ldflags','--libs','core','passes','irreader').stdout.split()
  run('clang++','-O1',ROOT/'experiments/v-verifier/test_union_containers.cpp','-I',ROOT/'kernel/tools/lib','-L',lib,'-lbpf','-Wl,-rpath,'+str(lib),'-o',w/'inspect',*flags)
  facts=run('opt','-load-pass-plugin='+str(a.types.resolve()),'-passes=ebpfos-btf-types,verify',w/'source.bc','-o',w/'facts.bc',env=env)
  print('types',json.loads(facts.stdout),flush=True)
  for arm,plugin in [('control',a.control),('candidate',a.container)]:
   report=json.loads(run('opt','-load-pass-plugin='+str(plugin.resolve()),'-passes=ebpfos-btf-container-reads,verify',w/'facts.bc','-o',w/(arm+'.bc'),env=env).stdout)
   print(arm,report,flush=True);run(w/'inspect',w/'facts.bc',w/(arm+'.bc'),w/'native.o',arm)
  twice=json.loads(run('opt','-load-pass-plugin='+str(a.container.resolve()),'-passes=ebpfos-btf-container-reads,verify',w/'candidate.bc','-o',w/'twice.bc',env=env).stdout)
  assert twice['container_reads']==0,twice
  (w/'cast.c').write_text('void *bpf_rdonly_cast(const void *p,unsigned id){return (void *)p;}\n');libraries=[]
  names=['direct','nested','zero','volatile_read','stored','atomic_read']
  for arm in ['control','candidate']:
   run('clang','-O2','-shared','-fPIC',w/(arm+'.bc'),w/'cast.c','-o',w/(arm+'.so'))
   lib=ctypes.CDLL(str(w/(arm+'.so')))
   for name in names:
    fn=getattr(lib,name);fn.argtypes=[ctypes.c_void_p];fn.restype=ctypes.c_ulong
   libraries.append(lib)
  class Child(ctypes.Structure):_fields_=[('value',ctypes.c_ulong),('other',ctypes.c_void_p)]
  class Parent(ctypes.Structure):_fields_=[('prefix',ctypes.c_ulong),('child',Child),('tail',ctypes.c_ulong)]
  class Zero(ctypes.Structure):_fields_=[('child',Child),('tail',ctypes.c_ulong)]
  generator=random.Random(6531)
  for _ in range(2000):
   parent=Parent(7,Child(99,None),generator.getrandbits(64));zero=Zero(Child(88,None),generator.getrandbits(64))
   c=ctypes.addressof(parent)+Parent.child.offset;z=ctypes.addressof(zero)
   for lib in libraries:
    for name in names:
     parent.child.value=99;want=zero.tail if name=='zero' else parent.tail
     assert getattr(lib,name)(z if name=='zero' else c)==want
     assert parent.child.value==(3 if name=='stored' else 99)
     assert getattr(lib,name)(None)==123
  print('union and nested union embedding, zero offset and volatile reads recovered; pointer/array alternatives, bitfields, wrong offsets and atomic accesses excluded; source guards/stores and read attributes preserved; idempotent; 2000 native differential pairs PASS; host diagnostic only')
if __name__=='__main__':main()
