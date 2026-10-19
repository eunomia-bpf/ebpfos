#!/usr/bin/env python3
"""Check bulk byte effects, field store widths and unchanged unsupported inputs."""
import argparse
import csv
import gzip
import json
from pathlib import Path
import re
import subprocess

TYPES = '''
struct record {unsigned kind; int delta; union {void *pointer; unsigned long raw;} payload;};
struct scalar {unsigned long value;};
struct array {unsigned words[2]; unsigned long tail;};
struct overlays {unsigned a,b; union {struct __attribute__((packed)) {unsigned pad;void *p;} shifted;unsigned long raw[2];} u;};
'''
SOURCE = TYPES + '''
struct record native_record;
void prefix(struct record *p,unsigned char c){__builtin_memset(p,c,8);}
void whole(struct record *p,unsigned char c){__builtin_memset(p,c,sizeof(*p));}
void partial(struct record *p,unsigned char c){__builtin_memset(&p->delta,c,4);}
void same(struct scalar *p,unsigned char c){__builtin_memset(p,c,8);}
void array(struct array *p,unsigned char c){__builtin_memset(p,c,8);}
void unknown(void *p,unsigned char c){__builtin_memset(p,c,16);}
void dynamic(struct record *p,unsigned char c,unsigned long n){__builtin_memset(p,c,n);}
void zero(struct record *p,unsigned char c){__builtin_memset(p,c,0);}
void volatile_set(struct record *p,unsigned char c){__builtin_memset(p,c,16);}
void atomic_pair(struct record *p,unsigned char c){
 unsigned v=c*0x01010101u;
 __atomic_store_n(&p->kind,v,__ATOMIC_RELAXED);
 __atomic_store_n(&p->delta,v,__ATOMIC_RELAXED);
}
void symbol(unsigned char c){__builtin_memset(&native_record,c,8);}
void zero_value(struct record *p,unsigned char c){__builtin_memset(p,0,16);}
void nonzero_value(struct record *p,unsigned char c){__builtin_memset(p,37,16);}
void overlaid(struct overlays *p,unsigned char c){__builtin_memset(p,0,sizeof(*p));}
'''
DRIVER = TYPES + '''
#include <stdio.h>
#include <string.h>
extern struct record native_record;
extern void prefix(struct record*,unsigned char),whole(struct record*,unsigned char);
extern void partial(struct record*,unsigned char),unknown(void*,unsigned char);
extern void same(struct scalar*,unsigned char),array(struct array*,unsigned char);
extern void dynamic(struct record*,unsigned char,unsigned long),zero(struct record*,unsigned char);
extern void volatile_set(struct record*,unsigned char),atomic_pair(struct record*,unsigned char);
extern void symbol(unsigned char);
extern void zero_value(struct record*,unsigned char),nonzero_value(struct record*,unsigned char);
extern void overlaid(struct overlays*,unsigned char);
static unsigned checks;
static void check(void *p,unsigned c,unsigned start,unsigned n){
 unsigned char *v=p;
 for(unsigned i=0;i<16;++i)if(v[i]!=(i>=start && i<start+n?c:165))__builtin_trap();
 ++checks;
}
int main(void){
 for(unsigned c=0;c<256;++c){
  struct record p;struct array a;
  #define CASE(fn,start,n) memset(&p,165,sizeof(p));fn(&p,c);check(&p,c,start,n);
  CASE(prefix,0,8) CASE(whole,0,16) CASE(partial,4,4)
  CASE(unknown,0,16) CASE(zero,0,0) CASE(volatile_set,0,16) CASE(atomic_pair,0,8)
  memset(&a,165,sizeof(a));array(&a,c);check(&a,c,0,8);
  memset(&p,165,sizeof(p));same((struct scalar*)&p,c);check(&p,c,0,8);
  for(unsigned n=0;n<=16;++n){memset(&p,165,sizeof(p));dynamic(&p,c,n);check(&p,c,0,n);}
  memset(&native_record,165,sizeof(native_record));symbol(c);check(&native_record,c,0,8);
  memset(&p,165,sizeof(p));zero_value(&p,c);check(&p,0,0,16);
  memset(&p,165,sizeof(p));nonzero_value(&p,c);check(&p,37,0,16);
  struct overlays o;memset(&o,165,sizeof(o));overlaid(&o,c);
  for(unsigned i=0;i<sizeof(o);++i)if(((unsigned char*)&o)[i])__builtin_trap();
  ++checks;
 }
 printf("%u byte-state comparisons passed\\n",checks);
}
'''


def main():
    p = argparse.ArgumentParser(__doc__)
    p.add_argument('--tool', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args(); a.out.mkdir(parents=True, exist_ok=True)
    commands = []

    def run(label, args):
        cmd = list(map(str, args)); r = subprocess.run(cmd, capture_output=True, text=True)
        commands.append(dict(argv=cmd, rc=r.returncode))
        with gzip.open(a.out/(label+'.log.gz'), 'wt') as f:
            f.write(json.dumps(commands[-1])+'\n'+r.stdout+r.stderr)
        (a.out/'commands.json').write_text(json.dumps(commands))
        r.check_returncode(); return r.stdout

    (a.out/'source.c').write_text(SOURCE)
    (a.out/'reference.c').write_text(TYPES+'''
struct record native_record;
unsigned r(struct record *p){return p->kind;}
unsigned long s(struct scalar *p){return p->value;}
unsigned q(struct array *p){return p->words[0];}
unsigned o(struct overlays *p){return p->a;}
''')
    run('source', ['clang-18', '-O0', '-Xclang', '-disable-O0-optnone', '-g',
                   '-emit-llvm', '-c', a.out/'source.c', '-o', a.out/'raw.bc'])
    run('promote', ['opt-18', '-passes=function(mem2reg),verify', a.out/'raw.bc', '-o', a.out/'promoted.bc'])
    ir = run('input-ir', ['llvm-dis-18', a.out/'promoted.bc', '-o', '-'])
    body = re.search(r'^define [^\n]*@volatile_set\([^\n]*\{\n.*?^}', ir, re.M | re.S).group()
    ir = ir.replace(body, body.replace('i1 false', 'i1 true'))
    (a.out/'input.ll').write_text(ir)
    run('assemble', ['llvm-as-18', a.out/'input.ll', '-o', a.out/'input.bc'])
    run('reference', ['clang-18', '-target', 'bpf', '-O1', '-g', '-c',
                      a.out/'reference.c', '-o', a.out/'reference.o'])
    assert run('lower', [a.tool.resolve(), a.out/'input.bc', a.out/'reference.o', a.out/'after.bc']).strip() == 'WIDTHS 7'
    after = run('output-ir', ['llvm-dis-18', a.out/'after.bc', '-o', '-'])
    rows = []
    for name in ['prefix','whole','partial','same','array','unknown','dynamic','zero','volatile_set','atomic_pair','symbol','zero_value','nonzero_value','overlaid']:
        pattern = r'^define [^\n]*@'+name+r'\([^\n]*\{\n.*?^}'
        before_body = re.search(pattern, ir, re.M | re.S).group()
        body = re.search(pattern, after, re.M | re.S).group()
        changed = name in ['prefix','whole','array','symbol','zero_value','nonzero_value','overlaid']
        assert (body != before_body) == changed, (name, body)
        if changed:
            assert len(re.findall(r'store volatile i32', body)) == 2, (name, body)
        if name == 'whole':
            assert re.search(r'@llvm.memset[^\n]*i64 8, i1 false', body), body
        if name == 'zero_value':
            assert 'store volatile i64 0' in body and '@llvm.memset' not in body, body
        if name in ['nonzero_value','overlaid']:
            assert 'store volatile i64' not in body and '@llvm.memset' in body, body
        rows.append(dict(function=name,changed=int(changed),passed=1))
    assert run('repeat', [a.tool.resolve(), a.out/'after.bc', a.out/'reference.o', a.out/'repeat.bc']).strip() == 'WIDTHS 0'
    run('idempotence', ['llvm-diff-18', a.out/'after.bc', a.out/'repeat.bc'])
    (a.out/'driver.c').write_text(DRIVER)
    outputs = []
    for variant in ['input','after']:
        run(variant+'-host', ['clang-18', '-O2', a.out/(variant+'.bc'), a.out/'driver.c', '-o', a.out/(variant+'-host')])
        outputs.append(run(variant+'-state', [(a.out/(variant+'-host')).resolve()]))
    assert outputs[0] == outputs[1], outputs
    with (a.out/'checks.csv').open('w') as f:
        w = csv.DictWriter(f, rows[0], lineterminator='\n'); w.writeheader(); w.writerows(rows)
    print(json.dumps(dict(cases=len(rows),state_comparisons=outputs[0].strip(),kvm=False)))


if __name__ == '__main__':
    main()
