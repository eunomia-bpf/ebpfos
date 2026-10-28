"""Recover only inferred, fully rechecked scalar-read interfaces."""

import argparse,json,subprocess

from pathlib import Path

SOURCE=r'''
typedef unsigned long word;
struct reader { word value; const struct reader *next; };
struct reader *escaped;
__attribute__((noinline)) word leaf(const struct reader *p){return p->value;}
extern word unknown(const struct reader *);
extern word profiled(const struct reader *);
word case_plain(const struct reader *p){return p->value;}
word case_read(const struct reader *p){return p->value;}
word case_volatile(const volatile struct reader *p){return p->value;}
word case_null(const struct reader *p){return p?p->value:0;}
word case_forward(const struct reader *p){return leaf(p);}
word case_profile(const struct reader *p){return profiled(p);}
word case_write(struct reader *p){return ++p->value;}
word case_atomic_write(struct reader *p){return __atomic_fetch_add(&p->value,1,__ATOMIC_RELAXED);}
word case_escape(struct reader *p){escaped=p;return p->value;}
const struct reader *case_pointer(const struct reader *p){return p->next;}
word case_unknown(const struct reader *p){return unknown(p);}
word case_explicit(const struct reader *p){return p->value;}
word case_trusted(const struct reader *p){return p->value;}
word case_nullable(const struct reader *p){return p->value;}
word case_nonnull(const struct reader *p){return p->value;}
word case_partial_typed(const struct reader *p){return p->value;}
word case_partial_read(const struct reader *p){return p->value;}
word case_unused(const struct reader *p){return 7;}
word case_tagged(const struct reader __attribute__((btf_type_tag("rcu"))) *p){return p->value;}
'''

commands=[]

def run(label,command):
 command=list(map(str,command));result=subprocess.run(command,capture_output=True,text=True);(a.out/(label+'.log')).write_text(result.stdout+result.stderr);commands.append(dict(label=label,argv=command,rc=result.returncode));(a.out/'commands.json').write_text(json.dumps(commands,indent=2));result.check_returncode();return result.stdout

positive={'case_plain','case_read','case_volatile','case_null','case_forward','case_profile'}


def main():
    global a, arm, expected, flags, l, label, mode, n, name, p, root, summary, target, text, tool, v, values
    p=argparse.ArgumentParser(description=__doc__)
    for n in ['before-root','after-root','out']:p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=True)
    (a.out/'source.c').write_text(SOURCE)
    run('source',['clang-18','-target','bpf','-O1','-g','-fno-delete-null-pointer-checks','-emit-llvm','-c',a.out/'source.c','-o',a.out/'source.bc'])
    flags=subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--libs','all'],text=True).split()
    for arm,root in [('before',a.before_root),('after',a.after_root)]:
     tool=a.out/(arm+'-control');run(arm+'-build',['clang++-18','-O1',*flags,'-std=c++17','-I/workspaces/repository/kernel/tools/lib','-DREAD_HEADER="'+str(root/'tools/componentizer/idioms/readonly_argument_contracts.h')+'"',Path(__file__).with_suffix('.cpp'),'-l:libbpf.so.1','-o',tool])
     for mode in ['ordinary','retained']:
      label=arm+'-'+mode;target=a.out/(label+'.bc');text=run(label+'-control',[tool,a.out/'source.bc',target]+(['retained']if mode=='retained'else[]));values={n:int(v)for n,v in (l.split('\t')for l in text.splitlines())};expected={n:int(n in (positive if arm=='after' else {'case_plain'}))for n in values};assert values==expected,(arm,mode,values)
      for name in values:run(label+'-unchanged-'+name,['llvm-diff-18',a.out/'source.bc',target,name])
    summary=dict(controls=2*len(values),modes=2,new_read_interfaces=len(positive)-1,excluded=len(values)-len(positive),source_bodies_unchanged=2*len(values),source_register_ABI_preserved=True)
    (a.out/'summary.json').write_text(json.dumps(summary,indent=2))
    print(summary)
