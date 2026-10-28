"""Owning-unit refresh preserves callers, shared storage and assembly glue."""

from pathlib import Path

import json

import resource

import subprocess

import sys

commands=[]

def run(argv,ok=True):
 p=subprocess.run(list(map(str,argv)),capture_output=True)
 commands.append(dict(argv=list(map(str,argv)),rc=p.returncode,stdout=p.stdout.decode(errors='replace'),stderr=p.stderr.decode(errors='replace')))
 (out/'commands.json').write_text(json.dumps(commands,indent=2))
 if ok:p.check_returncode()
 return p

def unit(version,**changes):
 fields='long a,b;' if version=='old' else 'long a,padding,b;'
 text='''struct interface {INTERFACE};
long read_interface(struct interface *p){return p->value;}
struct state {FIELDS};
static unsigned char space[SIZE] __attribute__((aligned(8)))=INITIAL;
static struct state *state;
extern const unsigned long *const catalog __attribute__((weak));
const unsigned long *const catalog __attribute__((weak))=0;
__attribute__((noinline)) static long helper(long n){return n*MULT+state->b;}
void initialize(long n){state=(void*)space;state->a=n;state->b=n+3;}
RESULT compute(long n){return helper(n)+(catalog?catalog[0]:0);}
long keep(long n){return compute(n)+7;}
void read_state(unsigned char *out){for(int i=0;i<64;i++)out[i]=space[i];}
asm(".globl MARKER\\nMARKER:");
'''
 repl=dict(INTERFACE='long value;',FIELDS=fields,SIZE='64',INITIAL='{0}',MULT='3' if version=='old' else '5',RESULT='long',MARKER=version+'_marker');repl.update(changes)
 for k,v in repl.items():text=text.replace(k,v)
 src=out/'unit.c';src.write_text(text);bc=out/(version+('-'+next(iter(changes)) if changes else '')+'.bc')
 run(['clang-18','-O1','-g','-fno-pie','-fno-stack-protector','-emit-llvm','-c',src,'-o',bc]);return bc

roots=['initialize','compute','read_state']


def main():
    global arg, bc, controls, dest, n, name, new, old, out, owner, p, positive, selected, text, tool
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    tool,out=map(Path,sys.argv[1:])
    out.mkdir(parents=True,exist_ok=True)
    old=unit('old')
    new=unit('new')
    (out/'catalog.c').write_text('const unsigned long values[]={11}; const unsigned long *const catalog=values;\n')
    run(['clang-18','-O1','-g','-fno-pie','-emit-llvm','-c',out/'catalog.c','-o',out/'catalog.bc'])
    run(['llvm-link-18',old,out/'catalog.bc','-o',out/'baseline.bc'])
    run(['llvm-link-18',new,out/'catalog.bc','-o',out/'oracle.bc'])
    positive=run([tool,out/'baseline.bc',new,'unit.c',out/'refreshed.bc',*roots])
    text=run(['llvm-dis-18',out/'refreshed.bc','-o','-']).stdout.decode()
    assert 'old_marker' in text and 'new_marker' not in text
    assert 'define dso_local i64 @keep' in text or 'define dso_local noundef i64 @keep' in text
    controls=[dict(control='refresh-caller-storage-and-assembly',passed=True,rc=positive.returncode)]
    for name,bc,owner,selected in [
     ('wrong-owner',new,'other.c',roots),
     ('unrefreshed-state-reader',new,'unit.c',roots[:-1]),
     ('return-abi',unit('new',RESULT='int'),'unit.c',roots),
     ('source-pointer-layout',unit('new',INTERFACE='long padding,value;'),'unit.c',['read_interface']),
     ('storage-abi',unit('new',SIZE='128'),'unit.c',roots),
     ('initializer',unit('new',INITIAL='{1}'),'unit.c',roots)]:
     dest=out/(name+'.bc');p=run([tool,out/'baseline.bc',bc,owner,dest,*selected],False);assert p.returncode!=0 and not dest.exists(),(name,p.stdout,p.stderr);controls.append(dict(control=name,passed=True,rc=p.returncode))
    run(['llc-18','-filetype=obj',out/'refreshed.bc','-o',out/'refreshed.o'])
    run(['llc-18','-filetype=obj',out/'oracle.bc','-o',out/'oracle.o'])
    run(['llvm-objcopy-18',*[arg for n in ['initialize','compute','keep','read_state','catalog','values','read_interface'] for arg in ['--redefine-sym',n+'=oracle_'+n]],out/'oracle.o',out/'oracle-renamed.o'])
    (out/'driver.c').write_text('''#include <stdio.h>
#include <string.h>
void initialize(long),oracle_initialize(long),read_state(unsigned char*),oracle_read_state(unsigned char*);
long keep(long),oracle_keep(long);
int main(void){unsigned char a[64],b[64];for(long n=0;n<16384;n++){initialize(n);oracle_initialize(n);long x=keep(n),y=oracle_keep(n);read_state(a);oracle_read_state(b);if(x!=y||memcmp(a,b,64))return 1;}puts("native refresh: 16384 complete return/state pairs, 0 differences");}
''')
    run(['cc','-static','-no-pie',out/'driver.c',out/'refreshed.o',out/'oracle-renamed.o','-o',out/'family'])
    run([out/'family'])
    (out/'controls.json').write_text(json.dumps(controls,indent=2))
    print(json.dumps(dict(controls=len(controls),pairs=16384,differences=0)))
