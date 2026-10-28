"""One scalar-store family; host checks are diagnostics, not admission."""

import argparse

import json

from pathlib import Path

import re

import subprocess

def run(label, args):
    q = subprocess.run(list(map(str, args)), capture_output=True)
    (w/(label+'.log')).write_bytes(q.stdout+q.stderr)
    q.check_returncode()
    return q.stdout.decode()

types = '''typedef unsigned long word;
struct words { unsigned a,b; };
struct halves { unsigned short a,b; };
struct single { word a; };
struct gap { unsigned char a; unsigned b; };
struct pointer { void *a; };
struct bits { unsigned a:16,b:16; unsigned c; };
union overlay { word a; void *b; };
'''

source = types+'''
void root(struct words *p,word v) { *(word *)p=v; }
void half(struct halves *p,unsigned v) { *(unsigned *)p=v; }
void single(struct single *p,word v) { p->a=v; }
void gap(struct gap *p,word v) { *(word *)p=v; }
void pointer(struct pointer *p,word v) { *(word *)p=v; }
void bits(struct bits *p,word v) { *(word *)p=v; }
void overlay(union overlay *p,word v) { *(word *)p=v; }
void atomic(struct words *p,word v) { __atomic_store_n((word *)p,v,__ATOMIC_RELAXED); }
void vol(struct words *p,word v) { *(volatile word *)p=v; }
void opaque(void *p,word v) { *(word *)p=v; }
void overrun(struct words *p,word v) { *(word *)(p+1)=v; }
void dynamic(struct words *p,word v,word i) { *(word *)(p+i)=v; }
void foreign(struct words __attribute__((address_space(1))) *p,word v) {
 *(word __attribute__((address_space(1))) *)p=v;
}
'''

checks=[]


def main():
    global a, after, arm, before, big, big_after, bodies, changed, name, new, normalize, old, owner, p, tagged, w
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--tool', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    w = a.out.resolve()
    w.mkdir(parents=True, exist_ok=True)
    (w/'source.c').write_text(source)
    (w/'native.c').write_text(types+'''
unsigned words(struct words *p) {return p->a;}
unsigned halves(struct halves *p) {return p->a;}
word single(struct single *p) {return p->a;}
unsigned gap(struct gap *p) {return p->b;}
void *pointer(struct pointer *p) {return p->a;}
unsigned bits(struct bits *p) {return p->c;}
word overlay(union overlay *p) {return p->a;}
''')
    run('source', ['clang-18','-O1','-g','-emit-llvm','-c',w/'source.c','-o',w/'source.bc'])
    run('native', ['clang-18','-target','bpf','-O1','-g','-c',w/'native.c','-o',w/'native.o'])
    assert run('split',[a.tool.resolve(),w/'source.bc',w/'native.o',w/'after.bc']).strip()=='WIDTHS 2'
    old=run('before-ir',['llvm-dis-18',w/'source.bc','-o','-'])
    new=run('after-ir',['llvm-dis-18',w/'after.bc','-o','-'])
    bodies=lambda text:dict(re.findall(r'^define [^@]*@([^ (]+)[^\n]*\n(.*?)^}',text,re.M|re.S))
    before,after=bodies(old),bodies(new)
    for name in before:
        changed=name in {'root','half'}
        # New instructions renumber module metadata. Compare instructions and
        # independently ask LLVM to compare each untouched function.
        normalize=lambda text:re.sub(r'!\d+','!node',text)
        assert (normalize(before[name])!=normalize(after[name]))==changed,name
        if not changed:
            run('unchanged-'+name,['llvm-diff-18',w/'source.bc',w/'after.bc',name])
        if changed:
            assert after[name].count('store volatile ')==2,name
        checks.append(dict(control=name,changed=changed))
    assert run('repeat',[a.tool.resolve(),w/'after.bc',w/'native.o',w/'repeat.bc']).strip()=='WIDTHS 0'
    checks.append(dict(control='idempotence',changed=False))
    tagged=re.sub(r'^(  store i64 %1, ptr %0[^\n]*)$',
                  r'\1, !ebpfos.source.write.function !99999',old,count=1,flags=re.M)
    tagged+='\n!99999 = !{!"root", !99998}\n!99998 = !{}\n'
    (w/'tagged.ll').write_text(tagged)
    assert run('owner',[a.tool.resolve(),w/'tagged.ll',w/'native.o',w/'tagged-after.bc']).strip()=='WIDTHS 2'
    owner=run('owner-ir',['llvm-dis-18',w/'tagged-after.bc','-o','-'])
    assert bodies(owner)['root'].count('!ebpfos.source.write.function')==2
    checks.append(dict(control='source writer retained on both stores',changed=True))
    big=old.replace('target datalayout = "e-','target datalayout = "E-',1)
    assert big!=old
    (w/'big.ll').write_text(big)
    assert run('big',[a.tool.resolve(),w/'big.ll',w/'native.o',w/'big-after.bc']).strip()=='WIDTHS 2'
    big_after=run('big-ir',['llvm-dis-18',w/'big-after.bc','-o','-'])
    assert bodies(big_after)['root'].index('lshr i64')<bodies(big_after)['root'].index('store volatile')
    assert after['root'].index('lshr i64')>after['root'].index('store volatile')
    checks.append(dict(control='big-endian high word first',changed=True))
    run('extract-before',['llvm-extract-18','--func=root','--func=half',w/'source.bc','-o',w/'family-before.bc'])
    run('extract-after',['llvm-extract-18','--func=root','--func=half',w/'after.bc','-o',w/'family-after.bc'])
    for arm in ['before','after']:
        run('family-'+arm,['clang-18','-O2','-c',w/('family-'+arm+'.bc'),'-o',w/(arm+'.o')])
        run('rename-'+arm,['objcopy','--redefine-sym','root='+arm+'_root',
                          '--redefine-sym','half='+arm+'_half',w/(arm+'.o')])
    (w/'family.c').write_text('''#include <stdint.h>
#include <stdio.h>
#include <string.h>
struct state {uint64_t left; struct {unsigned a,b;} words; uint64_t right;};
extern void before_root(void *,uint64_t),after_root(void *,uint64_t);
extern void before_half(void *,unsigned),after_half(void *,unsigned);
int main(void) {
 for(uint64_t i=0;i<8192;i++) {
  struct state a={i^0xdeadbeefUL,{~(unsigned)i,(unsigned)(i*7)},i+0x12345678};
  struct state b=a; uint64_t value=i*0x9e3779b97f4a7c15UL;
  before_root(&a.words,value);after_root(&b.words,value);
  if(memcmp(&a,&b,sizeof(a)) || a.left!=(i^0xdeadbeefUL) ||
     a.right!=i+0x12345678 || memcmp(&a.words,&value,sizeof(value)))return 1;
  unsigned small=(unsigned)(value>>7);
  before_half(&a.words,small);after_half(&b.words,small);
  if(memcmp(&a,&b,sizeof(a)) || a.left!=(i^0xdeadbeefUL) ||
     a.right!=i+0x12345678 || memcmp(&a.words,&small,sizeof(small)))return 2;
 }
 puts("coalesced-store-family,16384,0-different");return 0;
}
''')
    run('family-link',['clang-18','-O2','-static',w/'family.c',w/'before.o',w/'after.o','-o',w/'family'])
    run('family-host',[w/'family'])
    (w/'summary.json').write_text(json.dumps(dict(controls=checks,host_pairs=16384)))
    print('COALESCED_SCALAR_STORES controls=16 host_pairs=16384')
