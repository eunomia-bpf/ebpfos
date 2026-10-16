#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Host checks for verifier vocabulary in BTF containing legacy namesakes."""
import argparse
import json
from pathlib import Path
import subprocess


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--probe',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args();out=args.out.resolve();out.mkdir(parents=True,exist_ok=True)
    commands=[]

    def run(label,argv):
        argv=list(map(str,argv));p=subprocess.run(argv,capture_output=True,text=True)
        commands.append(dict(label=label,argv=argv,rc=p.returncode))
        (out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n')
        (out/(label+'.log')).write_text(p.stdout+p.stderr)
        p.check_returncode()
        assert 'ignoring invalid debug info' not in p.stderr,label
        return p.stdout

    shapes='''struct node {struct node *left,*right;unsigned long key;};
struct owner {unsigned long prefix;struct node member;unsigned long aggregate;};
'''
    (out/'source.c').write_text(shapes+'''
void root(struct node *p) {
 struct owner *x=(void *)((char *)p-8);x->aggregate=x->prefix+x->member.key;
}
''')
    run('source',['clang-18','-target','bpf','-O1','-g','-emit-llvm','-c',
                  out/'source.c','-o',out/'source.bc'])
    current='''struct bpf_subprog_arg_info {
 int arg_type;_Bool has_btf_offset:1;
 union {unsigned btf_offset;unsigned scalar_max;};
};'''
    older='struct bpf_subprog_arg_info {int arg_type;unsigned mem_size;};'
    path='''struct bpf_subprog_info {struct bpf_subprog_arg_info args[5];};
struct bpf_verifier_env {struct bpf_subprog_info subprog_info[8];};
int btf_prepare_func_args(struct bpf_verifier_env *p,int n) {
 return p->subprog_info[n].args[0].arg_type;
}
void owner_type(struct owner *p) {}
'''
    decoy='int legacy(struct bpf_subprog_arg_info *p) {return p->arg_type;}\n'
    cases=[
        ('current',current+path,None,True),
        ('older',older+path,None,False),
        ('current-with-old',current+path,older+decoy,True),
        ('old-with-new',older+path,current+decoy,False),
        ('unanchored-mixed',current+decoy,older+decoy.replace('legacy','other'),False),
        ('hidden-offset',current.replace('scalar_max;};','scalar_max;} hidden;')+path,
         older+decoy,False),
        ('empty-args',current+path.replace('args[5]','args[0]'),older+decoy,False),
        ('wrong-path',current+path.replace('args[5]','other[5]').replace('.args[0]','.other[0]'),
         older+decoy,False),
        ('wrong-environment',current+path.replace('bpf_verifier_env','other_env'),
         older+decoy,False),
    ]
    rows=[]
    for name,active,retained,expected in cases:
        folder=out/name;folder.mkdir(exist_ok=True);inputs=[]
        for index,source in enumerate([active]+([retained] if retained else [])):
            p=folder/str(index);p.with_suffix('.c').write_text(shapes+source)
            run(name+f'-source-{index}',['clang-18','-target','bpf','-O1','-g',
                '-emit-llvm','-c',p.with_suffix('.c'),'-o',p.with_suffix('.bc')])
            inputs.append(p.with_suffix('.bc'))
        run(name+'-link',['llvm-link-18',*inputs,'-o',folder/'image.bc'])
        run(name+'-image',['llc-18','-mtriple=bpf','-filetype=obj',folder/'image.bc',
                          '-o',folder/'image.o'])
        answer=run(name+'-probe',[args.probe.resolve(),folder/'image.o',out/'source.bc',
                                 folder/'after.bc']).split()
        supported,count=map(int,answer);assert bool(supported)==expected,(name,answer)
        assert bool(count)==expected,(name,answer)
        text=run(name+'-ir',['llvm-dis-18',folder/'after.bc','-o','-'])
        assert ('!"arg:offset:8"' in text)==expected,(name,text)
        run(name+'-instructions',['llvm-diff-18',out/'source.bc',folder/'after.bc'])
        # Reapplying a checked description must preserve the physical address.
        repeat=run(name+'-repeat',[args.probe.resolve(),folder/'image.o',folder/'after.bc',
                                  folder/'repeat.bc']).split()
        assert bool(int(repeat[0]))==expected
        run(name+'-repeat-instructions',['llvm-diff-18',folder/'after.bc',folder/'repeat.bc'])
        rows.append(dict(case=name,supported=bool(supported),contracts=count,
                         original_instructions_equal=True))
    (out/'controls.json').write_text(json.dumps(rows,indent=2)+'\n')
    print(json.dumps(dict(controls=len(rows),passed=len(rows))))


if __name__=='__main__':
    main()
