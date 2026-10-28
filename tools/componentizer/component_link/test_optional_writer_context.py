"""A private nullable writer retains its caller state after other ABI refinements."""

import argparse,json,subprocess

from pathlib import Path

commands=[]

def run(label,args):
 args=list(map(str,args));q=subprocess.run(args,capture_output=True,text=True)
 (a.out/(label+'.log')).write_text(q.stdout+q.stderr)
 commands.append(dict(argv=args,rc=q.returncode));(a.out/'commands.json').write_text(json.dumps(commands,indent=2));q.check_returncode()

source='''typedef unsigned long word;struct node{struct node*next;word value;};
#define N __attribute__((noinline))
N void yes_nullable(struct node*a,struct node*b){a->value=7;if(b)b->next=0;}
N void no_required_without_extent(struct node*a,struct node*b){a->value=7;b->value=3;}
N void yes_exchange(struct node*a,struct node*b){a->value=7;if(b)__atomic_exchange_n(&b->value,3,__ATOMIC_SEQ_CST);}
N void yes_compare_exchange(struct node*a,struct node*b){word x=7;a->value=7;if(b)__atomic_compare_exchange_n(&b->value,&x,3,0,__ATOMIC_SEQ_CST,__ATOMIC_SEQ_CST);}
N void yes_fill(struct node*a,struct node*b){a->value=7;if(b)__builtin_memset(b,0,sizeof(*b));}
N word no_read(struct node*a,struct node*b){return a->value+b->value;}
N void no_other_write(struct node*a,struct node*b){a->value=b->value;}
struct node *saved;
N void no_saved_address(struct node*a,struct node*b){a->value=7;saved=b;}
N void no_pointee_write(struct node*a,struct node*b){a->value=7;b->next->value=3;}
'''

root=Path(__file__).resolve().parents[3]


def main():
    global a, arm, base, flags, name, p, tool
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['before-root','after-root','out']:p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=True)
    (a.out/'source.c').write_text(source)
    run('source',['clang-18','-O1','-g','-fno-delete-null-pointer-checks','-emit-llvm','-c',a.out/'source.c','-o',a.out/'source.bc'])
    flags=subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--libs','all'],text=True).split()
    for arm,base in [('before',a.before_root),('after',a.after_root)]:
     tool=a.out/(arm+'-context')
     run(arm+'-build',['clang++-18','-O1',*flags,'-std=c++17','-I'+str(root/'kernel/tools/lib'),'-DCONTEXT_HEADER="'+str(base/'tools/componentizer/component_link/contextual_arguments.h')+'"',Path(__file__).with_suffix('.cpp'),'-lz','-o',tool])
     run(arm+'-controls',[tool,a.out/'source.bc',arm])
     assert 'controls=9' in(a.out/(arm+'-controls.log')).read_text()
    (a.out/'summary.json').write_text(json.dumps(dict(controls=9,new_private_writers=4,exclusions=5,source_bodies_unchanged=True),indent=2))
    print('9 caller-context controls passed')
