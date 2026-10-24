#!/usr/bin/env python3
"""Source callback addresses retain their complete available effect closure."""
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

SOURCE='''struct state {unsigned long value,other;int (*callback)(struct state *,unsigned long);};
__attribute__((noinline)) static int callback(struct state *s,unsigned long x){s->value=x&7;return 3;}
int entry(struct state *s){s->callback=callback;return 1;}
'''
TABLE=SOURCE.replace('int entry(', 'static int (*const table[1])(struct state *,unsigned long)={callback};\nint entry(').replace('s->callback=callback;', 's->callback=table[0];')
NESTED=SOURCE.replace('__attribute__((noinline)) static int callback', '__attribute__((noinline)) static int leaf(struct state *s,unsigned long x){s->other=x;return 2;}\n__attribute__((noinline)) static int callback').replace('return 3;', 'return leaf(s,x);')
CYCLE=SOURCE.replace('s->value=x&7;', 's->callback=callback;s->value=x&7;')
EXTERN=SOURCE.replace('__attribute__((noinline)) static int callback(struct state *s,unsigned long x){s->value=x&7;return 3;}', 'extern int callback(struct state *,unsigned long);')
ROOT_ADDRESS=SOURCE[:SOURCE.index('__attribute__')]+'''int entry(struct state *s,unsigned long x){s->callback=entry;s->value=x&7;return 3;}
'''
CONSTANT=SOURCE.replace('__attribute__','static const unsigned long constant=7;\n__attribute__').replace('x&7','x&constant')

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for n in ['reader','before-reader','host','full-host','out']:p.add_argument('--'+n,type=Path,required=True)
 a=p.parse_args();out=a.out.resolve();out.mkdir(parents=True,exist_ok=True);commands=[];rows=[];reports={}
 def run(label,argv,data=None):
  argv=list(map(str,argv));r=subprocess.run(argv,input=data,capture_output=True,text=True);commands.append(dict(label=label,argv=argv,rc=r.returncode,stdout=r.stdout,stderr=r.stderr));(out/'commands.json.gz').write_bytes(gzip.compress(json.dumps(commands).encode()));r.check_returncode();return r.stdout
 cases=[
 ('original','original',SOURCE,True,True,True),
 ('entry-return','original',SOURCE.replace('return 1;','return 7;'),True,True,True),
 ('location','original','\n/* moved */\n'+SOURCE,True,True,True),
 ('callback-return','original',SOURCE.replace('return 3;','return 4;'),False,True,True),
 ('callback-field','original',SOURCE.replace('s->value=','s->other='),False,True,True),
 ('callback-narrow','original',SOURCE.replace('x&7','x&3'),False,True,True),
 ('callback-wide','original',SOURCE.replace('x&7','x&15'),False,True,True),
 ('callback-input','original',SOURCE.replace('x&7','(x+1)&7'),False,True,True),
 ('callback-volatile','original',SOURCE.replace('s->value=','*(volatile unsigned long *)&s->value='),False,True,True),
 ('callback-name','original',SOURCE.replace('callback','renamed'),False,True,True),
 ('callback-extra-write','original',SOURCE.replace('return 3;','s->other=x;return 3;'),False,True,True),
 ('callback-linkage','original',SOURCE.replace('static int callback','int callback'),False,True,True),
 ('callback-attribute','original',SOURCE.replace('noinline','noinline,cold'),False,True,True),
 ('callback-tag','original',SOURCE.replace('noinline','noinline,btf_decl_tag("contract")'),False,True,True),
 ('callback-tagged','callback-tagged',SOURCE.replace('noinline','noinline,btf_decl_tag("contract")'),True,True,True),
 ('callback-tag-changed','callback-tagged',SOURCE.replace('noinline','noinline,btf_decl_tag("changed")'),False,True,True),
 ('callback-signature','original',SOURCE.replace('int (*callback)','long (*callback)').replace('static int callback','static long callback'),False,True,True),
 ('callback-atomic','original',SOURCE.replace('s->value=x&7','__atomic_store_n(&s->value,x&7,3)'),False,True,True),
 ('constant','constant',CONSTANT,True,True,True),
 ('constant-value','constant',CONSTANT.replace('constant=7','constant=15'),False,True,True),
 ('root-address','root-address',ROOT_ADDRESS,True,True,True),
 ('root-address-result','root-address',ROOT_ADDRESS.replace('return 3;','return 4;'),False,True,True),
 ('table','table',TABLE,True,True,True),
 ('table-entry-return','table',TABLE.replace('return 1;','return 9;'),True,True,True),
 ('table-callback-return','table',TABLE.replace('return 3;','return 4;'),False,True,True),
 ('table-callback-write','table',TABLE.replace('s->value=','s->other='),False,True,True),
 ('nested','nested',NESTED,True,True,True),
 ('nested-leaf','nested',NESTED.replace('s->other=x','s->other=x+1'),False,True,True),
 ('nested-result','nested',NESTED.replace('return 2;','return 4;'),False,True,True),
 ('cycle','cycle',CYCLE,True,True,True),
 ('cycle-field','cycle',CYCLE.replace('s->value=','s->other='),False,True,True),
 ('external','external',EXTERN,False,False,True),
 ('indirect','indirect',SOURCE.replace('return 1;', 'return s->callback(s,1);'),False,False,True),
 ('callback-external-call','callback-external-call',SOURCE.replace('struct state {','extern void outside(void);\nstruct state {').replace('return 3;', 'outside();return 3;'),False,False,True),
 ('recursive-call','recursive-call',SOURCE.replace('return 3;', 'return callback(s,x-1);'),False,False,True),
 ('full','full',SOURCE,True,True,False),
 ('full-entry-return','full',SOURCE.replace('return 1;','return 7;'),False,True,False),
 ('full-callback-return','full',SOURCE.replace('return 3;','return 4;'),False,True,False),
 ]
 for name,family,source,allowed,complete,shared in cases:
  w=out/name;w.mkdir(exist_ok=True);(w/'source.c').write_text(source)
  run(name+'-compile',['clang-18','-O1','-g','-fno-discard-value-names','-Xclang','-disable-llvm-passes','-emit-llvm','-c',w/'source.c','-o',w/'frontend.bc'])
  run(name+'-promote',['opt-18','-passes=sroa,mem2reg,simplifycfg',w/'frontend.bc','-o',w/'source.bc'])
  for side,reader in [('before',a.before_reader),('after',a.reader)]:run(name+'-'+side,[reader.resolve(),'--input',w/'source.bc','--function','entry',*(['--shared-state']if shared else []),'--output',w/(side+'.json')])
  old=json.loads((w/'before.json').read_text());new=json.loads((w/'after.json').read_text());reports.setdefault(family,new);host=a.host if shared else a.full_host
  result=compare(reports[family],new);actual=json.loads(run(name+'-host',[host.resolve()],json.dumps(dict(old=reports[family],new=new))));own=compare(new,new);actual_self=json.loads(run(name+'-self-host',[host.resolve()],json.dumps(dict(old=new,new=new))))
  assert result['allowed']==actual['allowed']==allowed,(name,result,actual)
  assert new['complete']==own['allowed']==actual_self['allowed']==complete,(name,new['unresolved'])
  assert 'address_taken_function' in old['unresolved'],(name,old['unresolved'])
  for body in new['definitions'].values():
   for block in body['blocks']:
    for event in block['events']:
     if event.get('kind')=='write':assert not event.get('range_independent',False),name
  rows.append(dict(case=name,before_complete=int(old['complete']),complete=int(complete),allowed=int(allowed),self_allowed=int(complete),reason=result['reason'],kvm_runs=0))
 with (out/'controls.csv').open('w')as f:
  writer=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n');writer.writeheader();writer.writerows(rows)
 print(json.dumps(dict(controls=len(rows),kvm_runs=0)))
if __name__=='__main__':main()
