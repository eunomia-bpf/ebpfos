"""Private pointer returns keep actual caller state; exports keep their ABI."""

import argparse,csv,json,subprocess

from pathlib import Path

checks=[]

pairs=0

def run(argv):
 q=subprocess.run(list(map(str,argv)),capture_output=True,text=True)
 assert q.returncode==0,dict(argv=list(map(str,argv)),rc=q.returncode,stdout=q.stdout,stderr=q.stderr)
 return q.stdout

base='''typedef unsigned long u64;
struct cell {u64 word[8];};
__attribute__((noinline)) u64 *helper(struct cell *p,u64 x) {BODY}
u64 root(struct cell *p,u64 x) {if(!p)return 17;u64 *q=helper(p,x);return q?*q+p->word[0]:19;}
'''

bodies={
 'input':'if(!p)return 0;return &p->word[x&7];',
 'write':'if(!p)return 0;p->word[0]+=17;return &p->word[x&7];',
 'nullable':'return !p || (x&8)?0:&p->word[x&7];',
 'global':'static u64 data[8]={3,5,7,11,13,17,19,23};return &data[x&7];',
}


def main():
    global a, argv, arm, d, definition, driver, fixture, inv, ir, l, local, name, outputs, p, pairs, r, selected, source, text, tool
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['before','after','units','out']:p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=True)
    for name in ['input','write','nullable','global','public','manifest-export','native','no-debug','scalar','stack','stack-export','nested-stack']:
     d=a.out/name;d.mkdir();source=base.replace('BODY',bodies.get(name,bodies['input']))
     local=name not in ['public','manifest-export','native','scalar','stack-export']
     if name in ['stack','stack-export','nested-stack']:
      source=source.split('u64 root(')[0]+'''u64 root(struct cell *unused,u64 x){struct cell p;
for(unsigned j=0;j<8;j++)p.word[j]=x^(j*170000003UL);
u64 *q=helper(&p,x);return *q+p.word[0];}
'''
     if name=='nested-stack':
      source=source.replace('u64 *helper(struct cell *p,u64 x) {'+bodies['input']+'}', 'u64 *helper(struct cell *p,u64 x) {return inner(p,x);}')
      source=source.replace('__attribute__((noinline)) u64 *helper', '__attribute__((noinline)) static u64 *inner(struct cell *p,u64 x){'+bodies['input']+'}\n__attribute__((noinline)) u64 *helper')
     if name=='scalar':
      source=source.replace('u64 *helper','u64 helper').replace('return &p->word[x&7];','return p->word[x&7];').replace('u64 *q=helper(p,x);return q?*q+p->word[0]:19;','u64 q=helper(p,x);return q+p->word[0];')
     (d/'source.c').write_text(source)
     run(['clang-18','-O1',*(['-g']if name!='no-debug'else[]),'-target','x86_64-linux-gnu'if name=='native'else'bpf','-emit-llvm','-c',d/'source.c','-o',d/'source.bc'])
     selected='root,helper,inner'if name=='nested-stack'else'root,helper'
     run([a.units,'--input',d/'source.bc','--out',d/'units','--select-function',selected])
     inv=list(csv.DictReader((d/'units/functions-0.tsv').open(),delimiter='\t'))
     (d/'members').write_text(selected.replace(',', '\n')+'\n');(d/'units.tsv').write_text('function\tunit\n'+''.join(r['function']+'\t'+str((d/'units'/(r['id']+'.bc')).resolve())+'\n'for r in inv))
     for arm,tool in [('before',a.before),('after',a.after)]:
      argv=[tool.resolve(),'--compiled-units','--units',d/'units.tsv','--members',d/'members','--entry','root','--out',d/(arm+'.bc'),'--graph',d/(arm+'.tsv')]
      if name in ['public','stack-export']:argv+=['--entry','helper']
      if name=='manifest-export':
       (d/'manifest.json').write_text(json.dumps(dict(components=[dict(id='selected',member_functions=['root','helper'],imports=[],exports=[dict(symbol='root'),dict(symbol='helper')])])));argv+=['--manifest',d/'manifest.json','--component','selected']
      text=run(argv);(d/(arm+'.log')).write_text(text)
      ir=run(['llvm-dis-18',d/(arm+'.bc'),'-o','-']);definition=next((l for l in ir.splitlines()if l.startswith('define ')and'@helper('in l),'')
      assert ('internal'in definition)==(local and arm=='after'and name not in ['stack','nested-stack']),(name,arm,definition)
      assert bool(definition)==(not(name in ['stack','nested-stack']and arm=='after'))
      assert 'internal'not in next(l for l in ir.splitlines()if l.startswith('define ')and'@root('in l)
      run(['opt-18','-passes=verify',d/(arm+'.bc'),'-disable-output'])
      if name!='native':run(['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',d/(arm+'.bc'),'-o',d/(arm+'.o')])
     if name not in ['stack','nested-stack']:run(['llvm-diff-18',d/'before.bc',d/'after.bc','helper','root'])
     driver='''#include <stdio.h>
typedef unsigned long u64;struct cell {u64 word[8];};extern u64 root(struct cell *,u64);
int main(void){for(u64 i=0;i<513;i++){u64 seed=i*0x9e3779b97f4a7c15UL;struct cell p;
for(unsigned j=0;j<8;j++)p.word[j]=seed^(j*170000003UL);u64 r=root(i%17?&p:0,seed);
printf("%lu",r);for(unsigned j=0;j<8;j++)printf(":%lu",p.word[j]);puts("");}return 0;}
''';(d/'driver.c').write_text(driver);outputs=[]
     for arm in ['before','after']:
      run(['clang-18','-O2','-Wno-override-module','-target','x86_64-linux-gnu',d/(arm+'.bc'),d/'driver.c','-o',d/(arm+'.host')]);outputs.append(run([d/(arm+'.host')]))
     assert outputs[0]==outputs[1],name;pairs+=513
     checks.append(dict(case=name,private_result_context=local,instructions_unchanged=name not in ['stack','nested-stack'],stack_call_inlined=name in ['stack','nested-stack'],entry_global=True,host_pairs=513))
    fixture=base.replace('BODY',bodies['input'])+'''
volatile struct {u64 input,result;} io;
__attribute__((used)) void *source_address(void){return helper;}
__attribute__((section("socket"),used)) int packet(void *ctx){static struct cell p={{1,2,3,4,5,6,7,8}};u64 x=io.input;
for(unsigned j=0;j<8;j++)p.word[j]=x^(j*170000003UL);io.result=root(&p,x);return 0;}
__attribute__((section("license"),used)) char fixture_license[]="GPL";
'''
    (a.out/'fixture.c').write_text(fixture)
    (a.out/'summary.json').write_text(json.dumps(dict(controls=len(checks),host_pairs=pairs,checks=checks,kvm=False),indent=2)+'\n')
    print(json.dumps(dict(controls=len(checks),host_pairs=pairs,kvm=False)))
