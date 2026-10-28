"""One generic scalar-load projection family: graph refusals and executable pairs."""

import json

from pathlib import Path

import subprocess

import sys

native = r'''
typedef unsigned long u64;
struct record { u64 tag; unsigned flags; unsigned other; void *pointer; };
__attribute__((noinline)) unsigned single(const struct record *r, unsigned x) { return (r->flags & 512) ? x+1 : x-1; }
__attribute__((noinline)) unsigned effect(const struct record *r, unsigned *x) { unsigned a=r->flags; *x+=a; return a ^ *x; }
__attribute__((noinline)) unsigned late(const struct record *r, unsigned *x) { *x=10; return r->flags; }
__attribute__((noinline)) unsigned escape(struct record *r, unsigned x) { extern unsigned observer(void *,unsigned); return observer(r,x); }
__attribute__((noinline)) unsigned store(struct record *r, unsigned x) { r->flags=x; return x; }
__attribute__((noinline)) unsigned vol(const volatile struct record *r, unsigned x) { return r->flags+x; }
__attribute__((noinline)) unsigned atomic(const struct record *r, unsigned x) { return __atomic_load_n(&r->flags, __ATOMIC_RELAXED)+x; }
__attribute__((noinline)) unsigned multiple(const struct record *r, unsigned x) { return r->flags+r->other+x; }
__attribute__((noinline)) unsigned dynamic(const unsigned *r, unsigned x) { return r[x]; }
__attribute__((noinline)) unsigned pointer(const struct record *r, unsigned x) { return r->pointer != (void *)(unsigned long)x; }
__attribute__((noinline)) unsigned contracted(const struct record *r, unsigned x) { return r->flags+x; }
'''

names = ['single','effect','late','escape','store','vol','atomic','multiple','dynamic','pointer','contracted']

DRIVER=r'''
#include <stdio.h>
#include <stdint.h>
#include <string.h>
struct record { unsigned long tag; unsigned flags; unsigned other; void *pointer; };
extern unsigned single(const struct record *,unsigned),effect(const struct record *,unsigned *);
extern unsigned __ebpfos_native_loads_single(unsigned,unsigned),__ebpfos_native_loads_effect(unsigned,unsigned *);
int main(void) {
 uint64_t state=0x9376a4555;
 for(unsigned i=0;i<8192;i++) {
  state^=state<<13;state^=state>>7;state^=state<<17;
  struct record r={~state,(unsigned)state,(unsigned)(state>>32),(void *)(uintptr_t)(state|1)};
  unsigned x=(unsigned)(state>>19);
  if(single(&r,x)!=__ebpfos_native_loads_single(r.flags,x))return 1;
  struct record a=r,b=r; unsigned ax=x,bx=x;
  unsigned *ap=i&1?&a.flags:&ax,*bp=i&1?&b.flags:&bx;
  if(effect(&a,ap)!=__ebpfos_native_loads_effect(b.flags,bp) || ax!=bx || memcmp(&a,&b,sizeof(a)))return 2;
 }
 puts("scalar-load family: 16384 pairs, 0 differences");return 0;
}
'''


def main():
    global all_rows, bulk, exporter, n, name, out, p, r, rows, source, stem
    exporter = Path(sys.argv[1]).resolve()
    out = Path(sys.argv[2]).resolve()
    out.mkdir(parents=True, exist_ok=True)
    source = '\n'.join('extern unsigned '+n+'(unsigned r, unsigned x); __attribute__((used)) void *keep_'+n+'=(void *)&'+n+';' for n in ['single','escape','store','vol','atomic','multiple','dynamic','pointer','contracted'])
    source += '\n'+'\n'.join('extern unsigned '+n+'(unsigned r, unsigned *x); __attribute__((used)) void *keep_'+n+'=(void *)&'+n+';' for n in ['effect','late'])
    (out/'native.c').write_text(native)
    (out/'source.c').write_text(source)
    (out/'native.def').write_text(''.join('NATIVE_FUNCTION('+n+', '+n+', KF_DESTRUCTIVE)\n' for n in names)+'NATIVE_ARG(contracted, 0, "nonnull")\n')
    (out/'names').write_text('\n'.join(names)+'\n')
    for stem in ['native','source']:
     subprocess.run(['clang-18','-O1','-g','-fno-discard-value-names','-emit-llvm','-c',out/(stem+'.c'),'-o',out/(stem+'.bc')],check=True)
    p=subprocess.run([exporter,out/'native.bc',out/'source.bc',out/'native.def',out/'names',out/'exported.bc',out/'fragment.def'],capture_output=True,text=True)
    (out/'export.log').write_text(p.stdout+p.stderr)
    p.check_returncode()
    rows=json.loads(p.stdout)['entries']
    assert {r['function'] for r in rows if r['status']=='exported'}=={'single','effect'},rows
    bulk=subprocess.run([exporter,out/'native.bc',out/'source.bc',out/'native.def','--all',
                         out/'bulk.bc',out/'bulk.def'],capture_output=True,text=True)
    (out/'bulk.log').write_text(bulk.stdout+bulk.stderr)
    bulk.check_returncode()
    all_rows=json.loads(bulk.stdout)
    assert all_rows['exported']==json.loads(p.stdout)['exported']
    assert sorted(all_rows['entries'],key=lambda r:r['function'])==sorted(rows,key=lambda r:r['function'])
    assert sorted((out/'bulk.def').read_text().splitlines())==sorted((out/'fragment.def').read_text().splitlines())
    for name in ['single','effect']:
     subprocess.run(['llvm-extract-18','--func='+name,'--func=__ebpfos_native_loads_'+name,out/'exported.bc','-o',out/(name+'.bc')],check=True)
     subprocess.run(['llc-18','-filetype=obj',out/(name+'.bc'),'-o',out/(name+'.o')],check=True)
    (out/'family.c').write_text(DRIVER)
    subprocess.run(['clang-18','-O2','-static',out/'family.c',out/'single.o',out/'effect.o','-o',out/'family'],check=True)
    (out/'controls.json').write_text(json.dumps(rows,indent=2))
    print(json.dumps({'controls':len(rows),'exports':2,'refusals':9,'pairs_per_execution':16384}))
