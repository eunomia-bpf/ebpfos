#!/usr/bin/env python3
"""Retain source pointer tags without granting lifetime or numeric facts."""
import argparse
import csv
import gzip
import json
from pathlib import Path
import subprocess
import sys
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT))
from tools.componentizer.effects.contract import compare

SOURCE='''struct node {unsigned long value,other;};
struct owner {struct node __attribute__((btf_type_tag("rcu"))) *first;
struct node __attribute__((btf_type_tag("rcu"))) *second;};
int entry(struct owner *p,unsigned long x){p->first->value=x&7;return 1;}
'''
FORMAL='''struct node {unsigned long value,other;};
int entry(struct node __attribute__((btf_type_tag("rcu"))) *p,unsigned long x){p->value=x&7;return 1;}
'''
PROTOCOL=SOURCE.replace('struct node {','void rcu_read_lock(void){}\nvoid rcu_read_unlock(void){}\nstruct node {').replace('{p->first->value=x&7;', '{rcu_read_lock();p->first->value=x&7;rcu_read_unlock();')
GLOBAL=SOURCE.replace('int entry(', 'static struct node __attribute__((btf_type_tag("rcu"))) *current;\nint entry(').replace('p->first->value','current->value')


def main():
 p=argparse.ArgumentParser(description=__doc__)
 for n in ['reader','before-reader','host','full-host','out']:p.add_argument('--'+n,type=Path,required=True)
 a=p.parse_args();out=a.out.resolve();out.mkdir(parents=True,exist_ok=True);commands=[];rows=[];reports={};old_reports={};inputs={}
 def run(label,argv,data=None):
  argv=list(map(str,argv));r=subprocess.run(argv,input=data,capture_output=True,text=True)
  commands.append(dict(label=label,argv=argv,rc=r.returncode,stdout=r.stdout,stderr=r.stderr));(out/'commands.json.gz').write_bytes(gzip.compress(json.dumps(commands).encode()));r.check_returncode();return r.stdout
 cases=[
 ('original','original',SOURCE,True,True,True),
 ('entry-return','original',SOURCE.replace('return 1;','return 7;'),True,True,True),
 ('location','original','\n/* moved */\n'+SOURCE,True,True,True),
 ('cast','original',SOURCE.replace('p->first->value','((struct node *)p->first)->value'),True,True,True),
 ('narrow','original',SOURCE.replace('x&7','x&3'),True,True,True),
 ('wide','original',SOURCE.replace('x&7','x&15'),False,True,True),
 ('other-field','original',SOURCE.replace('->value=','->other='),False,True,True),
 ('other-pointer-cell','original',SOURCE.replace('p->first->','p->second->'),False,True,True),
 ('volatile','original',SOURCE.replace('p->first->value=', '*(volatile unsigned long *)&p->first->value='),False,True,True),
 ('other-domain','original',SOURCE.replace('btf_type_tag("rcu")','btf_type_tag("user")'),False,True,True),
 ('percpu-domain','original',SOURCE.replace('btf_type_tag("rcu")','btf_type_tag("percpu")'),False,True,True),
 ('removed-tag','original',SOURCE.replace('__attribute__((btf_type_tag("rcu")))',''),False,True,True),
 ('unused-tag','original',SOURCE.replace('btf_type_tag("rcu"))) *second','btf_type_tag("user"))) *second'),False,True,True),
 ('layered-tags','layered-tags',SOURCE.replace('btf_type_tag("rcu")','btf_type_tag("rcu"),btf_type_tag("owned")'),True,True,True),
 ('layered-tag-removed','layered-tags',SOURCE,False,True,True),
 ('unused-layout','original',SOURCE.replace('value,other','value,renamed'),False,True,True),
 ('member-contract','member-contract',SOURCE.replace('*first;','*first __attribute__((btf_decl_tag("member")));'),False,False,True),
 ('invalid-annotation-kind','original','invalid-kind',False,False,True),
 ('empty-annotation','original','empty-name',False,False,True),
 ('formal','formal',FORMAL,True,True,True),
 ('formal-result','formal',FORMAL.replace('return 1;','return 7;'),True,True,True),
 ('formal-narrow','formal',FORMAL.replace('x&7','x&3'),True,True,True),
 ('formal-tag-removed','formal',FORMAL.replace('__attribute__((btf_type_tag("rcu")))',''),False,True,True),
 ('formal-tag-changed','formal',FORMAL.replace('"rcu"','"user"'),False,True,True),
 ('protocol','protocol',PROTOCOL,True,True,True),
 ('protocol-return','protocol',PROTOCOL.replace('return 1;','return 7;'),True,True,True),
 ('protocol-lock-removed','protocol',PROTOCOL.replace('{rcu_read_lock();','{'),False,True,True),
 ('protocol-unlock-removed','protocol',PROTOCOL.replace(';rcu_read_unlock();',';'),False,True,True),
 ('protocol-narrow','protocol',PROTOCOL.replace('x&7','x&3'),False,True,True),
 ('global','global',GLOBAL,True,True,True),
 ('global-return','global',GLOBAL.replace('return 1;','return 7;'),True,True,True),
 ('global-tag-removed','global',GLOBAL.replace('__attribute__((btf_type_tag("rcu"))) *current','*current'),False,True,True),
 ('global-tag-changed','global',GLOBAL.replace('btf_type_tag("rcu"))) *current','btf_type_tag("user"))) *current'),False,True,True),
 ('integer-cell-read','integer-cell-read',SOURCE.replace('p->first->value','((struct node *)(unsigned long)__atomic_load_n((unsigned long *)&p->first,0))->value'),False,False,True),
 ('opaque-target','opaque-target',SOURCE.replace('struct node {unsigned long value,other;};','struct node;struct concrete {unsigned long value,other;};').replace('p->first->value','((struct concrete *)p->first)->value'),False,False,True),
 ('full','full',SOURCE,True,True,False),
 ('full-entry-result','full',SOURCE.replace('return 1;','return 7;'),False,True,False),
 ('full-removed-tag','full',SOURCE.replace('__attribute__((btf_type_tag("rcu")))',''),False,True,False),
 ]
 for name,family,source,allowed,complete,shared in cases:
  w=out/name;w.mkdir(exist_ok=True)
  if source in ('invalid-kind','empty-name'):
   text=run(name+'-disassemble',['llvm-dis-18',inputs['original'],'-o','-'])
   text=text.replace('!"btf_type_tag", !"rcu"','!"other_tag", !"rcu"'if source=='invalid-kind'else '!"btf_type_tag", !""')
   ir=w/'source.ll';ir.write_text(text);run(name+'-verify',['opt-18','-passes=verify',ir,'-disable-output'])
  else:
   (w/'source.c').write_text(source);run(name+'-compile',['clang-18','-O1','-g','-fno-discard-value-names','-Xclang','-disable-llvm-passes','-emit-llvm','-c',w/'source.c','-o',w/'frontend.bc'])
   ir=w/'source.bc';run(name+'-promote',['opt-18','-passes=sroa,mem2reg,simplifycfg',w/'frontend.bc','-o',ir])
  inputs[name]=ir
  for side,reader in [('before',a.before_reader),('after',a.reader)]:run(name+'-'+side,[reader.resolve(),'--input',ir,'--function','entry','--linux-primitives',*(['--shared-state']if shared else []),'--output',w/(side+'.json')])
  old=json.loads((w/'before.json').read_text());new=json.loads((w/'after.json').read_text());reports.setdefault(family,new);old_reports.setdefault(family,old);host=a.host if shared else a.full_host
  previous=compare(old_reports[family],old)
  if name in ('formal-tag-removed','formal-tag-changed'):
   previous_host=json.loads(run(name+'-before-host',[host.resolve()],json.dumps(dict(old=old_reports[family],new=old))))
   assert previous['allowed']==previous_host['allowed']==True,(name,previous,previous_host)
  result=compare(reports[family],new);actual=json.loads(run(name+'-host',[host.resolve()],json.dumps(dict(old=reports[family],new=new))));own=compare(new,new);actual_self=json.loads(run(name+'-self-host',[host.resolve()],json.dumps(dict(old=new,new=new))))
  assert new['complete']==own['allowed']==actual_self['allowed']==complete,(name,new['unresolved'])
  assert result['allowed']==actual['allowed']==allowed,(name,result,actual)
  rows.append(dict(case=name,before_complete=int(old['complete']),before_allowed=int(previous['allowed']),complete=int(complete),allowed=int(allowed),self_allowed=int(complete),reason=result['reason'],kvm_runs=0))
 for name,candidate,allowed in [('range-extension','wide',True),('tag-removal-extension','removed-tag',False)]:
  original=reports['original'];candidate=json.loads((out/candidate/'after.json').read_text());extensions=[]
  for b,block in enumerate(original['definitions']['$entry']['blocks']):
   for e,event in enumerate(block['events']):
    if event.get('kind')=='write' and event.get('value_range'):
     extensions.append(dict(path='/definitions/$entry/blocks/'+str(b)+'/events/'+str(e),bits=64,minimum='0',maximum='15'))
  assert extensions
  extension=dict(format=1,write_ranges=extensions);result=compare(original,candidate,extension)
  actual=json.loads(run(name+'-host',[a.host.resolve()],json.dumps(dict(old=original,new=candidate,extensions=extension))))
  assert result['allowed']==actual['allowed']==allowed,(name,result,actual)
  rows.append(dict(case=name,before_complete='',before_allowed='',complete=1,allowed=int(allowed),self_allowed=1,reason=result['reason'],kvm_runs=0))
 with (out/'controls.csv').open('w')as f:
  writer=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n');writer.writeheader();writer.writerows(rows)
 print(json.dumps(dict(controls=len(rows),kvm_runs=0)))
if __name__=='__main__':main()
