#!/usr/bin/env python3
"""Source flexible-array fields supply element paths, never allocation bounds."""
import argparse
import copy
import csv
import gzip
import json
from pathlib import Path
import re
import subprocess
import sys
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT))
from tools.componentizer.effects.contract import compare

SOURCE='''struct item {unsigned long value,other;};
struct owner {unsigned long count;struct item items[];};
int entry(struct owner *p,unsigned long i,unsigned long x){p->items[i].value=x&7;return 1;}
'''
POINTERS='''struct item {unsigned long value,other;};
struct owner {unsigned long count;struct item *items[];};
int entry(struct owner *p,unsigned long i,unsigned long x){p->items[i]->value=x&7;return 1;}
'''
LOOP=SOURCE.replace('p->items[i].value=x&7;', 'for(unsigned long j=0;j<p->count;j++)p->items[j].value=x&7;')
UNION=SOURCE.replace('struct item {unsigned long value,other;};','union item {unsigned long value,other;void *pointer;};').replace('struct item items','union item items')
ALIAS='''struct holder {void *pointer;};
int entry(struct holder *p,unsigned long x){((unsigned char *)&p->pointer)[1]=x&7;return 1;}
'''
FLEX_ALIAS=POINTERS.replace('p->items[i]->value=x&7;', '((unsigned char *)&p->items[i])[1]=x&7;')
FILL=SOURCE.replace('p->items[i].value=x&7;', '__builtin_memset(&p->items[i],0,sizeof(p->items[i]));')
BYTEVIEW=SOURCE.replace('struct item items[];', 'unsigned char data[];').replace('p->items[i].value=x&7;', 'struct item *view=(struct item *)(p->data+i);view->value=x&7;')
COPY=FILL.replace('unsigned long i,unsigned long x)', 'struct owner *q,unsigned long i,unsigned long x)').replace('__builtin_memset(&p->items[i],0,sizeof(p->items[i]))','__builtin_memcpy(&p->items[i],&q->items[i],sizeof(p->items[i]))')
GLOBAL=SOURCE.replace('struct owner {unsigned long count;struct item items[];};', 'struct owner {unsigned long count;struct item items[];};extern struct item external[];').replace('p->items[i].value','external[i].value')


def main():
 p=argparse.ArgumentParser(description=__doc__)
 for n in ['reader','before-reader','host','full-host','out']:p.add_argument('--'+n,type=Path,required=True)
 a=p.parse_args();out=a.out.resolve();out.mkdir(parents=True,exist_ok=True);commands=[];rows=[];reports={};old_reports={};inputs={}
 def run(label,argv,data=None):
  argv=list(map(str,argv));r=subprocess.run(argv,input=data,capture_output=True,text=True)
  commands.append(dict(label=label,argv=argv,rc=r.returncode,stdout=r.stdout,stderr=r.stderr));(out/'commands.json.gz').write_bytes(gzip.compress(json.dumps(commands).encode()));r.check_returncode();return r.stdout
 cases=[
 ('original','original',SOURCE,True,True,True),
 ('return-only','original',SOURCE.replace('return 1;','return 7;'),True,True,True),
 ('location','original','\n/* moved */\n'+SOURCE,True,True,True),
 ('narrow','original',SOURCE.replace('x&7','x&3'),True,True,True),
 ('wide','original',SOURCE.replace('x&7','x&15'),False,True,True),
 ('other-index','original',SOURCE.replace('items[i]','items[i+1]'),False,True,True),
 ('other-field','original',SOURCE.replace('].value=','].other='),False,True,True),
 ('member-name','original',SOURCE.replace('items','entries'),False,True,True),
 ('header-layout','original',SOURCE.replace('unsigned long count;','unsigned long count,padding;'),False,True,True),
 ('element-layout','original',SOURCE.replace('value,other','value,renamed'),False,True,True),
 ('zero-array','zero-array',SOURCE.replace('items[]','items[0]'),True,True,True),
 ('zero-array-index','zero-array',SOURCE.replace('items[]','items[0]').replace('items[i]','items[i+1]'),False,True,True),
 ('constant-zero','constant-zero',SOURCE.replace('items[i]','items[0]'),True,True,True),
 ('constant-one','constant-zero',SOURCE.replace('items[i]','items[1]'),False,True,True),
 ('negative','negative',SOURCE.replace('items[i]','items[-1]'),False,False,True),
 ('interior-zero','interior-zero',SOURCE.replace('items[];','items[0];unsigned long following;'),False,False,True),
 ('global','global',GLOBAL,False,False,True),
 ('global-type-reuse','global-type-reuse',GLOBAL.replace('external[i].value=x&7;', 'p->items[i].value=x&7;external[i].value=x&7;'),False,False,True),
 ('wrong-stride','wrong-stride','wrong-stride',False,False,True),
 ('wrong-count','wrong-count','wrong-count',False,False,True),
 ('wrong-lower','wrong-lower','wrong-lower',False,False,True),
 ('pointer-elements','pointer-elements',POINTERS,True,True,True),
 ('pointer-field','pointer-elements',POINTERS.replace('->value=','->other='),False,True,True),
 ('pointer-index','pointer-elements',POINTERS.replace('items[i]','items[i+1]'),False,True,True),
 ('tagged-pointer','tagged-pointer',POINTERS.replace('struct item *items','struct item __attribute__((btf_type_tag("rcu"))) *items'),True,True,True),
 ('tagged-pointer-removed','tagged-pointer',POINTERS,False,True,True),
 ('loop','loop',LOOP,True,True,True),
 ('loop-bound','loop',LOOP.replace('j<p->count','j<p->count+1'),False,True,True),
 ('fill','fill',FILL,True,True,True),
 ('fill-constant','fill-constant',FILL.replace('items[i]','items[0]'),True,True,True),
 ('fill-value','fill',FILL.replace('items[i],0,','items[i],1,'),False,True,True),
 ('fill-two-elements','fill-two-elements',FILL.replace('sizeof(p->items[i])','2*sizeof(p->items[i])'),False,False,True),
 ('copy','copy',COPY,True,True,True),
 ('copy-constant','copy-constant',COPY.replace('items[i]','items[0]'),True,True,True),
 ('copy-source','copy',COPY.replace('&q->items[i]','&p->items[i]'),False,True,True),
 ('copy-operation','copy',COPY.replace('__builtin_memcpy','__builtin_memmove'),False,True,True),
 ('member-tag','member-tag',SOURCE.replace('items[];', 'items[] __attribute__((btf_decl_tag("counted")));'),False,False,True),
 ('byte-record-view','byte-record-view',BYTEVIEW,True,True,True),
 ('byte-record-narrow','byte-record-view',BYTEVIEW.replace('x&7','x&3'),True,True,True),
 ('byte-record-layout','byte-record-view',BYTEVIEW.replace('value,other','value,renamed'),False,True,True),
 ('byte-record-index','byte-record-view',BYTEVIEW.replace('p->data+i','p->data+i+1'),False,True,True),
 ('union','union',UNION,True,True,True),
 ('union-narrow','union',UNION.replace('x&7','x&3'),False,True,True),
 ('pointer-byte','pointer-byte',ALIAS,True,True,True),
 ('pointer-byte-narrow','pointer-byte',ALIAS.replace('x&7','x&3'),False,True,True),
 ('flex-pointer-byte','flex-pointer-byte',FLEX_ALIAS,True,True,True),
 ('flex-pointer-byte-narrow','flex-pointer-byte',FLEX_ALIAS.replace('x&7','x&3'),False,True,True),
 ('full','full',SOURCE,True,True,False),
 ('full-return','full',SOURCE.replace('return 1;','return 7;'),False,True,False),
 ]
 for name,family,source,allowed,complete,shared in cases:
  w=out/name;w.mkdir(exist_ok=True)
  if source.startswith('wrong-'):
   text=run(name+'-disassemble',['llvm-dis-18',inputs['original'],'-o','-'])
   if source=='wrong-stride':text=text.replace('[0 x %struct.item]','[0 x i64]')
   elif source=='wrong-count':text=text.replace('!DISubrange(count: -1)','!DISubrange(count: 2)')
   elif source=='wrong-lower':text=text.replace('!DISubrange(count: -1)','!DISubrange(count: -1, lowerBound: 1)')
   ir=w/'source.ll';ir.write_text(text);run(name+'-verify',['opt-18','-passes=verify',ir,'-disable-output'])
  else:
   (w/'source.c').write_text(source);run(name+'-compile',['clang-18','-O1','-g','-fno-discard-value-names','-Xclang','-disable-llvm-passes','-emit-llvm','-c',w/'source.c','-o',w/'frontend.bc'])
   ir=w/'source.bc';run(name+'-promote',['opt-18','-passes=sroa,mem2reg,simplifycfg',w/'frontend.bc','-o',ir])
  inputs[name]=ir
  for side,reader in [('before',a.before_reader),('after',a.reader)]:run(name+'-'+side,[reader.resolve(),'--input',ir,'--function','entry',*(['--shared-state']if shared else []),'--output',w/(side+'.json')])
  old=json.loads((w/'before.json').read_text());new=json.loads((w/'after.json').read_text());reports.setdefault(family,new);old_reports.setdefault(family,old);host=a.host if shared else a.full_host
  result=compare(reports[family],new);actual=json.loads(run(name+'-host',[host.resolve()],json.dumps(dict(old=reports[family],new=new))));own=compare(new,new);actual_self=json.loads(run(name+'-self-host',[host.resolve()],json.dumps(dict(old=new,new=new))))
  assert new['complete']==own['allowed']==actual_self['allowed']==complete,(name,new['unresolved'])
  assert result['allowed']==actual['allowed']==allowed,(name,result,actual)
  previous=compare(old_reports[family],old)
  if name=='pointer-byte-narrow':
   previous_host=json.loads(run(name+'-before-host',[host.resolve()],json.dumps(dict(old=old_reports[family],new=old))))
   assert previous['allowed']==previous_host['allowed']==True,(name,previous,previous_host)
  for declaration in new.get('source_flexible_arrays',{}).values():assert declaration['extent_proved']is False,name
  rows.append(dict(case=name,before_complete=int(old['complete']),before_allowed=int(previous['allowed']),complete=int(complete),allowed=int(allowed),self_allowed=int(complete),reason=result['reason'],kvm_runs=0))
 for name,extension in [('pointer-word-extension',True),('forged-pointer-proof',False)]:
  original=copy.deepcopy(reports['pointer-byte']);candidate=json.loads((out/'pointer-byte-narrow/after.json').read_text());candidate=copy.deepcopy(candidate)
  for report in [original,candidate]:
   for block in report['definitions']['$entry']['blocks']:
    for event in block['events']:
     if event.get('kind')=='write':assert event['overlapping'];event['range_independent']=True
  declaration=dict(format=1,write_ranges=[dict(path='/definitions/$entry/blocks/0/events/0',bits=8,minimum='0',maximum='15')])if extension else None
  result=compare(original,candidate,declaration);actual=json.loads(run(name+'-host',[a.host.resolve()],json.dumps(dict(old=original,new=candidate,extensions=declaration))))
  assert result['allowed']==actual['allowed']==False,(name,result,actual)
  rows.append(dict(case=name,before_complete='',before_allowed='',complete=1,allowed=0,self_allowed=1,reason=result['reason'],kvm_runs=0))
 with (out/'controls.csv').open('w')as f:
  writer=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n');writer.writeheader();writer.writerows(rows)
 print(json.dumps(dict(controls=len(rows),kvm_runs=0)))
if __name__=='__main__':main()
