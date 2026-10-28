"""Private call composition preserves source contracts at every call site."""

import argparse,json,subprocess

from pathlib import Path

rows=[]

def run(argv):
 q=subprocess.run(list(map(str,argv)),capture_output=True,text=True)
 assert q.returncode==0,dict(argv=list(map(str,argv)),rc=q.returncode,stdout=q.stdout,stderr=q.stderr)
 return q.stdout+q.stderr

base='''typedef unsigned long u64;
struct cell {u64 word[8];};
#define NN __attribute__((btf_decl_tag("arg:nonnull")))
#define TRUST __attribute__((btf_decl_tag("arg:trusted")))
__attribute__((noinline)) u64 *helper(struct cell *p,struct cell *q ANNOTATION) {if(q)p->word[0]^=q->word[1];return &p->word[3];}
u64 root(struct cell *q,u64 n){struct cell p={{1,2,3,4,5,6,7,8}}; BODY}
'''

cases={
 'plain':('', 'return *helper(&p,q)+n;',True),
 'null':('NN','return *helper(&p,(struct cell *)0)+n;',False),
 'unknown':('NN','return *helper(&p,q)+n;',False),
 'alloca':('NN','return *helper(&p,&p)+n;',True),
 'guarded':('NN','if(!q)return 17;return *helper(&p,q)+n;',True),
 'multiple':('NN','u64 x=*helper(&p,&p);return x+*helper(&p,q)+n;',False),
 'trusted':('TRUST','return *helper(&p,&p)+n;',False),
 'function-contract':('','return *helper(&p,&p)+n;',False),
 'return-contract':('','return *helper(&p,&p)+n;',False),
 'type-contract':('','return *helper(&p,&p)+n;',False),
 'caller-contract':('NN','return *helper(&p,q)+n;',True),
 'optimizer-nonnull':('NN','return *helper(&p,q)+n;',False),
 'address':('NN','extern u64 *(*volatile address)(struct cell *,struct cell *); address=helper;return *helper(&p,&p)+n;',False),
 'unretained':('NN','return *helper(&p,q)+n;',False),
 'no-debug':('','return *helper(&p,q)+n;',True),
}


def main():
    global a, actual, annotation, arm, body, d, definition, inline, ir, l, log, name, p, source, text, tool
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['before','after','out']:p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=True)
    for name,(annotation,body,inline)in cases.items():
     d=a.out/name;d.mkdir(exist_ok=True);source=base.replace('ANNOTATION',annotation).replace('BODY',body)
     if name=='function-contract':source=source.replace('__attribute__((noinline))','__attribute__((noinline,btf_decl_tag("contract")))')
     if name=='return-contract':source=source.replace('u64 *helper(', 'u64 __attribute__((btf_type_tag("user"))) *helper(')
     if name=='type-contract':source=source.replace('struct cell *q )','struct cell __attribute__((btf_type_tag("user"))) *q )')
     if name=='caller-contract':source=source.replace('u64 root(struct cell *q,','u64 root(struct cell *q NN,')
     if name=='optimizer-nonnull':source=source.replace('u64 root(', '__attribute__((nonnull(1))) u64 root(')
     if name=='address':source=source.replace('struct cell {u64 word[8];};','struct cell {u64 word[8];};\nu64 *(*volatile address)(struct cell *,struct cell *);')
     (d/'source.c').write_text(source)
     run(['clang-18','-O1',*(['-g']if name!='no-debug'else[]),'-target','bpf','-emit-llvm','-S',d/'source.c','-o',d/'source.ll'])
     if name=='unretained':
      text=(d/'source.ll').read_text();import re
      text=re.sub(r', retainedNodes: !\d+(?=[,)])','',text);(d/'source.ll').write_text(text)
     (d/'members').write_text('root\nhelper\n')
     for arm,tool in [('before',a.before),('after',a.after)]:
      log=run([tool.resolve(),'--input',d/'source.ll','--members',d/'members','--entry','root','--out',d/(arm+'.bc'),'--graph',d/(arm+'.tsv')]);(d/(arm+'.log')).write_text(log)
      ir=run(['llvm-dis-18',d/(arm+'.bc'),'-o','-']);(d/(arm+'.ll')).write_text(ir)
      definition=next((l for l in ir.splitlines()if l.startswith('define ')and'@helper('in l),'')
      actual=not bool(definition)
      if arm=='after':
       assert actual==inline,(name,definition,log)
       if not inline:assert 'internal'not in definition,(name,definition)
      run(['opt-18','-passes=verify',d/(arm+'.bc'),'-disable-output'])
      run(['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',d/(arm+'.bc'),'-o',d/(arm+'.o')])
      rows.append(dict(case=name,arm=arm,inlined=actual,global_contract=bool(definition)and'internal'not in definition))
    (a.out/'summary.json').write_text(json.dumps(rows,indent=2)+'\n')
    print(json.dumps(dict(cases=len(cases),checks=len(rows),kvm=False)))
