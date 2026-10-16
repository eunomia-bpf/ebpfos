#!/usr/bin/env python3
"""C source arrays and generated explicit-zero bounds; no KVM claim."""
import argparse
import json
from pathlib import Path
import re
import subprocess


def main():
    parser=argparse.ArgumentParser(__doc__)
    parser.add_argument('--linker',type=Path,required=True)
    parser.add_argument('--before',type=Path)
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args();work=args.out.resolve();work.mkdir(parents=True,exist_ok=True)
    commands=[]
    def run(label,argv,refusal=False):
        argv=list(map(str,argv));p=subprocess.run(argv,capture_output=True)
        commands.append(dict(label=label,argv=argv,rc=p.returncode))
        (work/(label+'.log')).write_bytes(p.stdout+p.stderr)
        (work/'commands.json').write_text(json.dumps(commands,indent=2))
        if refusal:
            assert p.returncode and b'component unit source type mismatch: foo' in p.stderr,(label,p.stderr)
        else:
            assert p.returncode==0,(label,p.stderr)
        assert b'ignoring invalid debug info' not in p.stderr,(label,p.stderr)
        return p.stdout
    source=work/'source.c'
    source.write_text('''struct payload { long values[2][2]; };
__attribute__((noinline)) long foo(struct payload *p) { return p->values[1][1]+p->values[0][1]; }
__attribute__((noinline)) long root(long x) { struct payload p={{{17,x},{31,x*3}}}; return foo(&p); }
''')
    run('source',['clang-18','-O1','-g','-emit-llvm','-c',source,'-o',work/'source.bc'])
    original=run('source-ir',['llvm-dis-18',work/'source.bc','-o','-']).decode()
    assert '!DISubrange(count: 2)' in original
    explicit=original.replace('!DISubrange(count: 2)','!DISubrange(count: 2, lowerBound: 0)')
    variants={
        'explicit-zero':(explicit,False),
        'changed-count':(explicit.replace('!DISubrange(count: 2,','!DISubrange(count: 3,'),True),
        'changed-lower':(explicit.replace('lowerBound: 0','lowerBound: 1'),True),
        'added-stride':(explicit.replace('lowerBound: 0','lowerBound: 0, stride: 64'),True),
        'dynamic-lower':(explicit.replace('lowerBound: 0','lowerBound: !DIExpression(DW_OP_constu, 0)'),True),
        'non-C-language':(re.sub(r'language: DW_LANG_C(?:89|99|11|17)?\b','language: DW_LANG_Fortran95',explicit),True),
    }
    assert variants['non-C-language'][0]!=explicit
    (work/'members').write_text('foo\nroot\n')
    table=work/'units.tsv'
    common=['--members',work/'members','--units',table,'--out',work/'linked.bc','--graph',work/'graph.tsv']
    checks=0
    for name,(text,refusal) in variants.items():
        path=work/(name+'.ll');path.write_text(text)
        run(name+'-assemble',['llvm-as-18',path,'-o',work/(name+'.bc')])
        for order in [('foo','root'),('root','foo')]:
            table.write_text('function\tunit\n'+''.join(f'{symbol}\t{name+".bc" if symbol=="foo" else "source.bc"}\n' for symbol in order))
            label=name+'-'+order[0]
            if args.before and name=='explicit-zero':
                run(label+'-before',[args.before.resolve(),*common],refusal=True)
            run(label,[args.linker.resolve(),*common],refusal=refusal);checks+=1
            if not refusal:
                run(label+'-verify',['opt-18','-passes=verify',work/'linked.bc','-disable-output'])
                run(label+'-body-diff',['llvm-diff-18',work/'source.bc',work/'linked.bc','foo','root'])
    # Matching source arrays keep their existing ABI; the original source and
    # candidate execute complete two-field results, with both member orders.
    driver=work/'driver.c';driver.write_text('''#include <stdio.h>
extern long root(long);
int main(void) { for(long x=-2048;x<2048;++x) if(root(x)!=x*4)return 1;
puts("host_vectors,4096\\ndifferences,0");return 0; }
''')
    for name in ['source','explicit-zero']:
        table.write_text('function\tunit\nfoo\t'+name+'.bc\nroot\tsource.bc\n')
        run(name+'-final-link',[args.linker.resolve(),*common])
        run(name+'-host-build',['clang-18',driver,work/'linked.bc','-o',work/(name+'-host')])
        assert run(name+'-host',[work/(name+'-host')])==b'host_vectors,4096\ndifferences,0\n'
        checks+=1
    result=dict(controls=checks,host_result_checks=8192,paired_inputs=4096,differences=0,KVM=False)
    (work/'summary.json').write_text(json.dumps(result,indent=2));print(json.dumps(result))


if __name__=='__main__':main()
