#!/usr/bin/env python3
"""Entry results ignore unrelated tables; actual escaped callbacks stay exact."""
import argparse,csv,gzip,json,os,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT))
from tools.componentizer.effects.contract import compare

PREFIX='struct state {unsigned long value,other;int (*callback)(struct state *,unsigned long);};\n'
BODY='int entry(struct state *s,unsigned long x){s->value=0;return 1;}\n'
TABLE=PREFIX+BODY+'int (*const outside_table[])(struct state *,unsigned long)={entry};\n'
SELF=TABLE.replace('s->value=0;','s->callback=entry;s->value=0;')
LATE=PREFIX+'int entry(struct state *,unsigned long);\n__attribute__((noinline)) static int callback(struct state *s,unsigned long x){s->callback=entry;return 3;}\n'+BODY.replace('s->value=0;','s->callback=callback;s->value=0;')
CALLEE=PREFIX+'__attribute__((noinline)) static int callback(struct state *s,unsigned long x){return 3;}\n'+BODY.replace('s->value=0;','s->value=callback(s,x);')
PURE=TABLE.replace('s->value=0;','')

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for name in ['reader','before-reader','host','out']:p.add_argument('--'+name,type=Path,required=True)
 a=p.parse_args();out=a.out.resolve();out.mkdir(parents=True,exist_ok=True)
 os.environ.setdefault('EBPFOS_EFFECTS_CACHE',str(out/'cache'))
 commands=[];rows=[];reports={}
 def run(label,argv,data=None):
  argv=list(map(str,argv));r=subprocess.run(argv,input=data,text=True,capture_output=True)
  commands.append(dict(label=label,argv=argv,rc=r.returncode,stdout=r.stdout,stderr=r.stderr))
  (out/'commands.json.gz').write_bytes(gzip.compress(json.dumps(commands).encode()))
  r.check_returncode();return r.stdout
 cases=[
  ('table','table',TABLE,True,True),
  ('table-return','table',TABLE.replace('return 1;','return 7;'),True,True),
  ('table-write','table',TABLE.replace('s->value=0;','s->value=17;'),False,True),
  ('table-field','table',TABLE.replace('s->value=','s->other='),False,True),
  ('table-volatile','table',TABLE.replace('s->value=','*(volatile unsigned long *)&s->value='),False,True),
  ('pure','pure',PURE,True,True),
  ('pure-return','pure',PURE.replace('return 1;','return 7;'),True,True),
  ('pure-write','pure',PURE.replace('return 1;','s->value=0;return 1;'),False,True),
  ('table-pointer-return','table',TABLE.replace('int entry(', 'struct state *entry(').replace('return 1;','return s;').replace('int (*const outside_table[])','struct state *(*const outside_table[])'),False,True),
  ('self','self',SELF,True,True),
  ('self-return','self',SELF.replace('return 1;','return 7;'),False,True),
  ('late','late',LATE,True,True),
  ('late-root-return','late',LATE.replace('return 1;','return 7;'),False,True),
  ('late-callback-return','late',LATE.replace('return 3;','return 4;'),False,True),
  ('callee','callee',CALLEE,True,True),
  ('callee-return','callee',CALLEE.replace('return 3;','return 4;'),False,True),
  ('callee-entry-return','callee',CALLEE.replace('return 1;','return 7;'),True,True),
  ('full','full',TABLE,True,False),
  ('full-return','full',TABLE.replace('return 1;','return 7;'),False,False),
 ]
 for name,family,source,allowed,shared in cases:
  w=out/name;w.mkdir(exist_ok=True);(w/'source.c').write_text(source)
  run(name+'-compile',['clang-18','-O1','-g','-fno-discard-value-names','-Xclang','-disable-llvm-passes','-emit-llvm','-c',w/'source.c','-o',w/'frontend.bc'])
  run(name+'-promote',['opt-18','-passes=sroa,mem2reg,simplifycfg',w/'frontend.bc','-o',w/'source.bc'])
  pair={}
  for side,reader in [('before',a.before_reader),('after',a.reader)]:
   run(name+'-'+side,[reader.resolve(),'--input',w/'source.bc','--function','entry',*(['--shared-state']if shared else []),'--output',w/(side+'.json')])
   pair[side]=json.loads((w/(side+'.json')).read_text());reports.setdefault((family,side),pair[side])
   assert pair[side]['complete'],(name,side,pair[side]['unresolved'])
  result=compare(reports[(family,'after')],pair['after'])
  previous=compare(reports[(family,'before')],pair['before'])
  assert result['allowed']==allowed,(name,result)
  if shared:
   actual=json.loads(run(name+'-host',[a.host.resolve()],json.dumps(dict(old=reports[(family,'after')],new=pair['after']))))
   assert actual['allowed']==allowed,(name,actual)
  rows.append(dict(case=name,before_allowed=int(previous['allowed']),allowed=int(allowed),complete=1,reason=result['reason']))
 with (out/'controls.csv').open('w')as f:
  writer=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n');writer.writeheader();writer.writerows(rows)
 print(json.dumps(dict(controls=len(rows),passed=True)))

if __name__=='__main__':main()
