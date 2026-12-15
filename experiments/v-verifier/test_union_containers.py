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
#endif
struct child { word value; struct opaque *other; };
struct shadow { word value; struct opaque *other; };
union child_union { struct child child; struct shadow shadow; };
struct parent_union { word prefix; union child_union u; word tail; };
struct wrapper { union child_union u; };
struct parent_nested { word prefix; struct wrapper wrap; word tail; };
struct parent_zero { union child_union u; word tail; };
struct outer { word prefix; struct parent_zero inner; };
struct sibling { union child_union u; word tail; };
word expose_outer(struct outer *p) { return p->inner.tail; }
word expose_sibling(struct sibling *p) { return p->tail; }
word shared_field(struct child *c, int select) {
 struct parent_zero *p=(void *)c;
 struct outer *o=(void *)((char *)c-__builtin_offsetof(struct outer,inner));
 return select ? p->tail : o->inner.tail;
}
word different_parents(struct child *c, int select) {
 struct parent_zero *p=(void *)c;
 struct sibling *q=(void *)c;
 return select ? p->tail : q->tail;
}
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
 p=argparse.ArgumentParser();p.add_argument('--types',type=Path,required=True);p.add_argument('--container',type=Path,required=True);a=p.parse_args()
 with tempfile.TemporaryDirectory(prefix='union-container-') as tmp:
  w=Path(tmp);(w/'fixture.c').write_text(SOURCE)
  run('clang','-O1','-g','-target','bpf','-DNATIVE_BTF','-c',w/'fixture.c','-o',w/'native.o')
  run('clang','-O1','-g','-emit-llvm','-c',w/'fixture.c','-o',w/'source.bc')
  env={**os.environ,'EBPFOS_TYPE_BTF':str(w/'native.o')};lib=ROOT/'.build/libbpf-syscall-probe/build'
  flags=run('llvm-config','--cxxflags','--ldflags','--libs','core','passes','irreader').stdout.split()
  run('clang++','-O1',ROOT/'experiments/v-verifier/test_union_containers.cpp','-I',ROOT/'kernel/tools/lib','-L',lib,'-lbpf','-Wl,-rpath,'+str(lib),'-o',w/'inspect',*flags)
  facts=run('opt','-load-pass-plugin='+str(a.types.resolve()),'-passes=ebpfos-btf-types,verify',w/'source.bc','-o',w/'facts.bc',env=env)
  print('types',json.loads(facts.stdout),flush=True)
  (w/'control.bc').write_bytes((w/'facts.bc').read_bytes())
  checked=run('opt','-load-pass-plugin='+str(a.container.resolve()),'-passes=ebpfos-btf-container-reads,verify',w/'facts.bc','-o',w/'candidate.bc',env=env)
  report=json.loads(checked.stdout)
  rows=[line.split('\t') for line in checked.stderr.splitlines() if line.startswith('btf_container_candidate\t')]
  shared=[row for row in rows if row[1]=='shared_field']
  assert len(shared)==1 and shared[0][-2:]==['0','16'],(report,rows)
  assert not any(row[1]=='different_parents' for row in rows) and report['ambiguous_reads']==1,report
  assert report['container_read_candidates']==6,report
  assert (w/'facts.bc').read_bytes()==(w/'candidate.bc').read_bytes()
  print('read-only candidates',report,flush=True)
  run(w/'inspect',w/'facts.bc',w/'candidate.bc',w/'native.o','candidate')
  second=json.loads(run('opt','-load-pass-plugin='+str(a.container.resolve()),'-passes=ebpfos-btf-container-reads,verify',w/'candidate.bc','-o',w/'twice.bc',env=env).stdout)
  assert second==report and (w/'candidate.bc').read_bytes()==(w/'twice.bc').read_bytes(),second
  libraries=[]
  names=['direct','nested','zero','volatile_read','stored','atomic_read']
  for arm in ['control','candidate']:
   run('clang','-O2','-shared','-fPIC',w/(arm+'.bc'),'-o',w/(arm+'.so'))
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
