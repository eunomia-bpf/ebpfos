"""Whole-source address-use and image/source type controls; host diagnostics."""

import argparse,gzip,json,subprocess

from pathlib import Path

source=r'''
#define USER __attribute__((btf_type_tag("user")))
#define N __attribute__((noinline,used))
N long leaf(void USER *p __attribute__((btf_decl_tag("arg:address")))) { return (long)p; }
N long direct(void USER *p) { return leaf(p); }
N long transitive(void USER *p) { return direct(p); }
N long checked(void USER *p) { if ((unsigned long)p < 4096) return -1; return leaf(p); }
N long null_checked(void USER *p) { return p ? leaf(p) : -1; }
N long unused(void USER *p) { return 7; }
N long read(void USER *p) { return *(volatile char *)p; }
N long write(void USER *p) { *(volatile char *)p=1; return leaf(p); }
void *escaped;
N long escape(void USER *p) { escaped=p; return leaf(p); }
N long integer_escape(void USER *p) { return (long)p; }
N void *pointer_escape(void USER *p) { return p; }
N long missing_user(void *p) { return leaf(p); }
N long wrong_tag(void __attribute__((btf_type_tag("rcu"))) *p) { return leaf(p); }
N long nonnull(void USER *p) __attribute__((nonnull(1)));
N long nonnull(void USER *p) { return leaf(p); }
N long unknown(void USER *p) { return (long)__builtin_strlen(p); }
N __attribute__((weak)) long weak_body(void USER *p) { return leaf(p); }
N long mixed(void USER *p) { return leaf(p)+*(volatile char *)p; }
N long merge(void USER *p,int n) { return leaf(n ? p : escaped); }
'''

commands=[]

def run(name,args):
 args=list(map(str,args));q=subprocess.run(args,capture_output=True,text=True);commands.append(dict(name=name,argv=args,rc=q.returncode,stdout=q.stdout,stderr=q.stderr));(a.out/'commands.json.gz').write_bytes(gzip.compress(json.dumps(commands).encode()));assert q.returncode==0,(name,q.stderr)

names=['leaf','direct','transitive','checked','null_checked','unused','read','write','escape','integer_escape','pointer_escape','missing_user','wrong_tag','nonnull','unknown','weak_body','mixed','merge']


def main():
    global a, actual, d, n, p, src, x
    p=argparse.ArgumentParser()
    p.add_argument('--tool',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args()
    a.out.mkdir(exist_ok=False,parents=True)
    src=a.out/'source.c'
    src.write_text(source)
    run('native',['clang-18','-target','x86_64-linux-gnu','-g','-O1','-fno-inline','-emit-llvm','-c',src,'-o',a.out/'source.bc'])
    run('image',['clang-18','-target','bpf','-g','-O1','-fno-inline','-c',src,'-o',a.out/'image.o'])
    (a.out/'set.def').write_text(''.join('NATIVE_FUNCTION('+n+', '+n+', 0)\n'for n in names))
    run('infer',[a.tool,a.out/'source.bc',a.out/'image.o',a.out/'set.def',a.out/'inferred',a.out/'report.json'])
    d=json.loads((a.out/'report.json').read_text())
    actual={x['function']for x in d['parameters']if x['inferred']}
    assert actual=={'direct','transitive','checked','null_checked'},actual
    run('repeat',[a.tool,a.out/'source.bc',a.out/'inferred.btf',a.out/'set.def',a.out/'again',a.out/'again.json'])
    assert json.loads((a.out/'again.json').read_text())['inferred']==0
    assert (a.out/'again.btf').read_bytes()==(a.out/'inferred.btf').read_bytes()
    print(json.dumps(dict(controls=len(names),accepted=sorted(actual),repeat_inferred=0,native_execution=False)))
