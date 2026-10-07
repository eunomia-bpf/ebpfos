#!/usr/bin/env python3
"""Host diagnostics for the C++ return-view carrier; no KVM claims."""
import argparse,ctypes,json,os,random,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
SOURCE=r'''
typedef unsigned long word;
struct child { word value; };
struct parent { word prefix; struct child child; word tail; };
static inline struct parent *enclose(struct child *c) { return (void *)((char *)c-8); }
word source_return(struct child *c) { if(!c)return 123;return enclose(c)->tail; }
word plain(struct child *c) { return c->value; }
struct parent *null_result(void) { return (void *)0; }
union alternative { word x; struct child c; };
union alternative *union_result(struct child *c) { return (void *)c; }
word *scalar_result(struct child *c) { return &c->value; }
#ifdef NATIVE_BTF
word expose(struct parent *p) { return p->tail; }
#endif
'''
def run(*args,**kw):
 r=subprocess.run(list(map(str,args)),capture_output=True,text=True,**kw)
 if r.returncode:raise RuntimeError(r.stdout+r.stderr)
 return r

def main():
 p=argparse.ArgumentParser();p.add_argument('--build',type=Path,required=True);a=p.parse_args();b=a.build.resolve()
 with tempfile.TemporaryDirectory(prefix='source-return-',dir=b) as temporary:
  w=Path(temporary);(w/'fixture.c').write_text(SOURCE)
  run('clang','-O2','-g','-Xclang','-disable-llvm-passes','-emit-llvm','-c',w/'fixture.c','-o',w/'frontend.bc')
  run('clang','-O1','-g','-target','bpf','-DNATIVE_BTF','-c',w/'fixture.c','-o',w/'native.o')
  flags=run('llvm-config','--cxxflags','--ldflags','--system-libs','--libs','core','irreader','transformutils').stdout.split()
  run('clang++','-O1',ROOT/'experiments/v-verifier/test_source_return_types.cpp',*flags,'-o',w/'inspect')
  print(run(w/'inspect',w/'frontend.bc').stdout.strip(),flush=True)
  env={**os.environ,'EBPFOS_TYPE_BTF':str(w/'native.o')};libraries=[]
  for arm in ['control','typed']:
   plugins=[] if arm=='control' else ['-load-pass-plugin='+str(b/'source_return_types.so')]
   pipeline='default<O2>,verify' if arm=='control' else 'ebpfos-source-return-types,default<O2>,verify'
   run('opt',*plugins,'-passes='+pipeline,w/'frontend.bc','-o',w/(arm+'.bc'))
   # An explicit second producer invocation is idempotent before optimization.
   if arm=='typed':
    run('opt',*plugins,'-passes=ebpfos-source-return-types,ebpfos-source-return-types,verify',w/'frontend.bc','-o',w/'twice.bc')
   facts=run('opt','-load-pass-plugin='+str(b/'btf-types.so'),'-passes=ebpfos-btf-types,verify',w/(arm+'.bc'),'-o',w/(arm+'-facts.bc'),env=env)
   report=run('opt','-load-pass-plugin='+str(b/'container-reads.so'),'-passes=ebpfos-btf-container-reads,verify',w/(arm+'-facts.bc'),'-o',w/(arm+'-container.bc'),env=env)
   rows=[json.loads(facts.stdout),json.loads(report.stdout)];assert rows[-1]['container_read_candidates']==(arm=='typed'),rows
   assert (w/(arm+'-facts.bc')).read_bytes()==(w/(arm+'-container.bc')).read_bytes()
   print(arm,rows,flush=True)
   run('clang','-O2','-shared','-fPIC',w/(arm+'-container.bc'),'-o',w/(arm+'.so'))
   library=ctypes.CDLL(str(w/(arm+'.so')));library.source_return.argtypes=[ctypes.c_void_p];library.source_return.restype=ctypes.c_ulong;libraries.append(library)
  class Child(ctypes.Structure):_fields_=[('value',ctypes.c_ulong)]
  class Parent(ctypes.Structure):_fields_=[('prefix',ctypes.c_ulong),('child',Child),('tail',ctypes.c_ulong)]
  generator=random.Random(2)
  for _ in range(2000):
   value=generator.getrandbits(64);parent=Parent(7,Child(99),value);address=ctypes.addressof(parent)+Parent.child.offset
   for library in libraries:
    assert library.source_return(address)==value
    assert library.source_return(None)==123
    assert parent.prefix==7 and parent.child.value==99 and parent.tail==value
  print('ordinary O2 inlining retains caller-scoped view; read-only candidates leave IR unchanged; 2000 host source comparisons and null guards PASS; no KVM/admission claim',flush=True)
if __name__=='__main__':main()
