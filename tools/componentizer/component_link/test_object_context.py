"""Keep compulsory private object accesses in actual caller states."""

from pathlib import Path

import argparse,subprocess,json,re

r=Path('/workspaces/repository')

rows=[]

def run(args):
 q=subprocess.run(list(map(str,args)),capture_output=True,text=True);assert q.returncode==0,(args,q.returncode,q.stdout,q.stderr);return q.stdout+q.stderr

base='''typedef unsigned long u64;
struct rb_node {u64 __rb_parent_color;struct rb_node *rb_right,*rb_left;};
#define T __attribute__((btf_decl_tag("arg:trusted"),btf_decl_tag("arg:nullable")))
__attribute__((noinline)) u64 helper(struct rb_node *p T,u64 x){BODY}
u64 root(struct rb_node *p,u64 x){if(!p)return 17;return helper(p,x);}
'''

body='p->__rb_parent_color+=x;return p->__rb_parent_color^(x>>7);'


def main():
    global a, after, args, arm, attrs, before, d, definition, driver, ir, key, l, local, n, name, outputs, p, source, text, tool, wanted
    p=argparse.ArgumentParser()
    for key in ['before','after','out']:p.add_argument('--'+key,type=Path,required=True)
    a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=True)
    before=a.before.resolve()
    after=a.after.resolve()
    for name in ['write','volatile','atomic','nullable','explicit','no-extent','readonly','entry','manifest-export','function-contract']:
     d=a.out/name;d.mkdir(exist_ok=True);source=base.replace('BODY',body);wanted=name in ['write','volatile','atomic']
     if name=='volatile':source=source.replace('p->__rb_parent_color+=x;', '*(volatile u64 *)&p->__rb_parent_color+=x;')
     if name=='atomic':source=source.replace('p->__rb_parent_color+=x;', '__atomic_fetch_add(&p->__rb_parent_color,x,__ATOMIC_RELAXED);')
     if name=='nullable':source=source.replace('{'+body+'}', '{if(!p)return 19;'+body+'}')
     if name=='readonly':source=source.replace('p->__rb_parent_color+=x;', '')
     if name=='function-contract':source=source.replace('__attribute__((noinline))','__attribute__((noinline,btf_decl_tag("context")))')
     (d/'source.c').write_text(source);run(['clang-18','-O1','-g','-fno-delete-null-pointer-checks','-target','bpf','-S','-emit-llvm',d/'source.c','-o',d/'source.ll']);text=(d/'source.ll').read_text()
     attrs=(' "ebpfos.typed.object"'if name!='explicit'else'')+(' "ebpfos.record.writer.extent"="24"'if name not in ['no-extent','readonly']else'')
     text,n=re.subn(r'(^define[^\n]*@helper\(ptr)([^,]*)',lambda m:m[1]+attrs+m[2],text,flags=re.M);assert n==1;(d/'input.ll').write_text(text);(d/'members').write_text('root\nhelper\n')
     for arm,tool in [('before',before),('after',after)]:
      args=[tool,'--input',d/'input.ll','--members',d/'members','--entry','root','--out',d/(arm+'.bc'),'--graph',d/(arm+'.tsv')]
      if name=='entry':args+=['--entry','helper']
      if name=='manifest-export':
       (d/'manifest.json').write_text(json.dumps(dict(components=[dict(id='selected',member_functions=['root','helper'],imports=[],exports=[dict(symbol='root'),dict(symbol='helper')])])));args+=['--manifest',d/'manifest.json','--component','selected']
      (d/(arm+'.log')).write_text(run(args));ir=run(['llvm-dis-18',d/(arm+'.bc'),'-o','-']);(d/(arm+'.ll')).write_text(ir);definition=next(l for l in ir.splitlines()if l.startswith('define ')and'@helper('in l);local='internal'in definition;assert local==(arm=='after'and wanted),(name,arm,definition)
      run(['opt-18','-passes=verify',d/(arm+'.bc'),'-disable-output']);run(['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',d/(arm+'.bc'),'-o',d/(arm+'.o')]);rows.append(dict(case=name,arm=arm,caller_context=local))
     run(['llvm-diff-18',d/'before.bc',d/'after.bc','root','helper'])
     driver='''#include <stdio.h>
typedef unsigned long u64;struct rb_node{u64 __rb_parent_color;struct rb_node *rb_right,*rb_left;};extern u64 root(struct rb_node *,u64);
int main(void){for(u64 i=0;i<513;i++){u64 x=i*0x9e3779b97f4a7c15UL;struct rb_node p={x^170000003UL,0,0};p.rb_right=&p;u64 y=root(i%17?&p:0,x);printf("%lu:%lu:%d:%d\\n",y,p.__rb_parent_color,p.rb_right==&p,p.rb_left==0);}return 0;}
''';(d/'driver.c').write_text(driver);outputs=[]
     for arm in ['before','after']:
      run(['clang-18','-O2','-Wno-override-module','-target','x86_64-linux-gnu',d/(arm+'.bc'),d/'driver.c','-o',d/(arm+'.host')]);outputs.append(run([d/(arm+'.host')]))
     assert outputs[0]==outputs[1],name
    (a.out/'summary.json').write_text(json.dumps(dict(cases=10,host_pairs=5130,rows=rows),indent=2))
    print('10 cases; 5130 host pairs')
