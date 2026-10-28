from tests.compiler.ir import assert_same_ir
"""Check aggregate source joins keep returns, effects and source type checks."""

import argparse,csv,json,subprocess

from pathlib import Path

records=[]

def run(argv,accepted=True):
 argv=list(map(str,argv));q=subprocess.run(argv,capture_output=True,text=True);records.append(dict(argv=argv,rc=q.returncode,stdout=q.stdout,stderr=q.stderr));(a.out/'commands.json').write_text(json.dumps(records));assert(q.returncode==0)==accepted,(argv,q.stdout,q.stderr);return q

summary=dict(ordinary_link_bytes_unchanged=True,joined_aggregate_call_legalized=True,volatile_effects_retained=True,host_return_and_state_pairs=2050,source_result_mismatch_refused=True)


def main():
    global a, flags, label, name, p, q, r, root, stream, text, tool, units
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['units','tool','previous','out']:p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=True)
    (a.out/'source.c').write_text('''
struct pair { unsigned long first,second; };
unsigned long counter;
__attribute__((noinline)) struct pair produce(unsigned long x) {
 ++*(volatile unsigned long *)&counter;
 return (struct pair){3*x,~x};
}
unsigned long root(unsigned long x) {struct pair p=produce(x);return p.first^p.second;}
''')
    run(['clang-18','-O1','-fno-inline','-g','-emit-llvm','-c',a.out/'source.c','-o',a.out/'source.bc'])
    run([a.units,'--input',a.out/'source.bc','--out',a.out/'units','--select-function=root,produce','--preserve-root-inlining'])
    with(a.out/'units/functions-0.tsv').open()as stream:units={r['function']:a.out/'units'/(r['id']+'.bc')for r in csv.DictReader(stream,delimiter='\t')}
    for label,tool,flags in [('previous',a.previous,['--link']),('ordinary',a.tool,['--link']),('source',a.tool,['--source-closure'])]:
     run([tool,*flags,units['root'],a.out/(label+'.bc'),units['produce']])
     text=run(['llvm-dis-18',a.out/(label+'.bc'),'-o','-']).stdout
     root=text.split('@root(',1)[1].split('\n}',1)[0]
     assert ('call { i64, i64 } @produce' in root)==(label!='source'),root
     if label=='source':assert 'load volatile i64' in root and 'store volatile i64' in root and '@counter' in root and 'define internal { i64, i64 } @produce' in text
     run(['opt-18','-passes=verify',a.out/(label+'.bc'),'-disable-output'])
    assertassert_same_ir(a.out/'previous.bc', a.out/'ordinary.bc') is None
    (a.out/'oracle.c').write_text('''extern unsigned long root(unsigned long),counter;
int main(void){for(unsigned long i=0;i<1025;i++){unsigned long x=i*0x9e3779b97f4a7c15UL;if(root(x)!=((3*x)^~x)||counter!=i+1)return 1;}return 0;}
''')
    for label in ['ordinary','source']:
     run(['clang-18',a.out/(label+'.bc'),a.out/'oracle.c','-o',a.out/(label+'-host')]);run([a.out/(label+'-host')])
    text=run(['llvm-dis-18',units['produce'],'-o','-']).stdout
    assert 'name: "pair", file:' in text and 'size: 128' in text
    (a.out/'wrong.ll').write_text(text.replace('size: 128','size: 64'))
    run(['llvm-as-18',a.out/'wrong.ll','-o',a.out/'wrong.bc'])
    q=run([a.tool,'--source-closure',units['root'],a.out/'refused.bc',a.out/'wrong.bc'],False)
    assert'incompatible logical source prototype'in q.stderr
    (a.out/'summary.json').write_text(json.dumps(summary))
    print(json.dumps(summary))
