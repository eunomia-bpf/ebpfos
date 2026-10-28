"""Same-size private layouts must still match every actual source field."""

from pathlib import Path

import json

import subprocess

import sys

commands=[]

def run(args):
 p=subprocess.run(list(map(str,args)),capture_output=True);commands.append(dict(argv=list(map(str,args)),rc=p.returncode,stdout=p.stdout.decode(),stderr=p.stderr.decode()));(out/'commands.json').write_text(json.dumps(commands,indent=2));return p

root=Path(__file__).resolve().parents[3]

rows=[]


def main():
    global kind, name, okay, out, output, p, tool, variables
    tool,out=map(Path,sys.argv[1:])
    out.mkdir(parents=True,exist_ok=True)
    (out/'source.c').write_text('struct state{long a;unsigned state:31;unsigned destructive:1;}; static struct state *ptr; void assign(struct state *p){ptr=p;}\n')
    run(['clang-18','-O0','-g','-emit-llvm','-c',out/'source.c','-o',out/'source.bc']).check_returncode()
    (out/'generator.cpp').write_text('''#include <bpf/btf.h>
#include <cassert>
#include <cstdio>
#include <cstring>
int main(int argc,char **argv){assert(argc==3);auto *b=btf__new_empty();assert(btf__add_int(b,"long",8,BTF_INT_SIGNED)==1);assert(btf__add_int(b,"unsigned int",4,0)==2);assert(btf__add_struct(b,"state",16)==3);assert(!btf__add_field(b,"a",1,0,0));if(!strcmp(argv[1],"wrong")){assert(!btf__add_field(b,"state",2,64,32));}else{assert(!btf__add_field(b,"state",2,64,31));assert(!btf__add_field(b,"destructive",2,95,1));}assert(btf__add_ptr(b,3)==4);if(!strcmp(argv[1],"existing"))assert(btf__add_var(b,"ptr",BTF_VAR_STATIC,4)==5);unsigned n;auto *raw=btf__raw_data(b,&n);auto *f=fopen(argv[2],"wb");assert(f&&fwrite(raw,1,n,f)==n&&!fclose(f));}
''')
    run(['clang++-18','-O2','-std=c++17','-I'+str(root/'kernel/tools/lib'),out/'generator.cpp','-l:libbpf.so.1','-lelf','-lz','-o',out/'generator']).check_returncode()
    for kind in ['actual','wrong','existing']:run([out/'generator',kind,out/(kind+'.btf')]).check_returncode()
    for name,kind,variables,okay in [('actual','actual',['ptr'],True),('same-size-wrong-fields','wrong',['ptr'],False),('existing','existing',['ptr'],False),('absent','actual',['absent'],False),('duplicate','actual',['ptr','ptr'],False)]:
     output=out/(name+'.output.btf');p=run([tool,out/'source.bc',out/(kind+'.btf'),output,*variables]);assert (p.returncode==0)==okay,(name,p.stdout,p.stderr)
     if not okay:assert not output.exists()
     rows.append(dict(control=name,rc=p.returncode,passed=True))
    (out/'controls.json').write_text(json.dumps(rows,indent=2))
    print(json.dumps(dict(controls=len(rows),passed=True)))
