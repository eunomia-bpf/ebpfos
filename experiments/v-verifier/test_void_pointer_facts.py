#!/usr/bin/env python3
"""Compare LLVM facts for native pointer origins also described as void*."""
import argparse,ctypes,json,os,random,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
SOURCE=r'''
typedef unsigned long word;
struct child { word value; };
struct parent { word prefix; struct child child; word tail; };
struct holder { struct child *node; };
#ifdef NATIVE_BTF
struct child *native_child(void) { return (void *)0; }
void *native_void(void) { return (void *)0; }
#else
extern struct child *native_child(void);
extern void *native_void(void);
#endif
word expose_parent(struct parent *p) { return p->tail; }
word field_alias(struct holder *h) {
 void *raw=h->node;
 struct parent *p=(void *)((char *)raw-__builtin_offsetof(struct parent,child));
 return p->tail;
}
word return_alias(void) {
 void *raw=native_child();
 struct parent *p=(void *)((char *)raw-__builtin_offsetof(struct parent,child));
 return p->tail;
}
void *opaque_return(void) { void *raw=native_void();return raw; }
'''
def run(*args,**kwargs):
 r=subprocess.run(list(map(str,args)),capture_output=True,text=True,**kwargs)
 if r.returncode:raise RuntimeError(r.stdout+r.stderr)
 return r

def main():
 p=argparse.ArgumentParser();p.add_argument('--types',type=Path,required=True);p.add_argument('--container',type=Path,required=True);a=p.parse_args()
 with tempfile.TemporaryDirectory(prefix='void-origins-',dir=a.types.resolve().parent) as tmp:
  w=Path(tmp);(w/'fixture.c').write_text(SOURCE)
  run('clang','-O1','-g','-target','bpf','-DNATIVE_BTF','-c',w/'fixture.c','-o',w/'native.o')
  run('clang','-O1','-g','-emit-llvm','-c',w/'fixture.c','-o',w/'source.bc')
  env={**os.environ,'EBPFOS_TYPE_BTF':str(w/'native.o')}
  flags=run('llvm-config','--cxxflags','--ldflags','--libs','core','passes','irreader').stdout.split()
  lib=ROOT/'.build/libbpf-syscall-probe/build'
  run('clang++','-O1',ROOT/'experiments/v-verifier/test_void_pointer_facts.cpp','-I',ROOT/'kernel/tools/lib','-L',lib,'-lbpf','-Wl,-rpath,'+str(lib),'-o',w/'inspect',*flags)
  (w/'control.bc').write_bytes((w/'source.bc').read_bytes())
  facts=run('opt','-load-pass-plugin='+str(a.types.resolve()),'-passes=ebpfos-btf-types,verify',w/'source.bc','-o',w/'candidate-facts.bc',env=env)
  report=json.loads(run('opt','-load-pass-plugin='+str(a.container.resolve()),'-passes=ebpfos-btf-container-reads,verify',w/'candidate-facts.bc','-o',w/'candidate.bc',env=env).stdout)
  assert report['container_read_candidates']==2,report
  assert (w/'candidate-facts.bc').read_bytes()==(w/'candidate.bc').read_bytes()
  print('source facts',json.loads(facts.stdout),'read-only candidates',report,flush=True)
  run(w/'inspect',w/'candidate.bc',w/'native.o','candidate')
  second=json.loads(run('opt','-load-pass-plugin='+str(a.container.resolve()),'-passes=ebpfos-btf-container-reads,verify',w/'candidate.bc','-o',w/'twice.bc',env=env).stdout)
  assert second==report and (w/'candidate.bc').read_bytes()==(w/'twice.bc').read_bytes(),second
  # Source facts leave the actual addresses and values unchanged.
  (w/'helpers.c').write_text('void *child;void set_child(void *p){child=p;}void *native_child(void){return child;}void *native_void(void){return child;}\n')
  libs=[]
  for arm in ['control','candidate']:
   run('clang','-O2','-shared','-fPIC',w/(arm+'.bc'),w/'helpers.c','-o',w/(arm+'.so'))
   lib=ctypes.CDLL(str(w/(arm+'.so')))
   lib.set_child.argtypes=[ctypes.c_void_p]
   lib.field_alias.argtypes=[ctypes.c_void_p];lib.field_alias.restype=ctypes.c_ulong
   lib.return_alias.restype=ctypes.c_ulong
   libs.append(lib)
  class Parent(ctypes.Structure):_fields_=[('prefix',ctypes.c_ulong),('child',ctypes.c_ulong),('tail',ctypes.c_ulong)]
  generator=random.Random(6531)
  for _ in range(2000):
   value=generator.getrandbits(64);parent=Parent(1,2,value);child=ctypes.addressof(parent)+Parent.child.offset;holder=ctypes.c_void_p(child)
   for lib in libs:
    lib.set_child(child)
    assert lib.field_alias(ctypes.byref(holder))==lib.return_alias()==value
  print('load and call native facts survive void aliases; genuine void return excluded; 2000 native differential inputs PASS; host diagnostic only')
if __name__=='__main__':main()
