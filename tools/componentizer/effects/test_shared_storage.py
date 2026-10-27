#!/usr/bin/env python3
"""Controls for the shared-storage comparison's conservative boundaries."""
import argparse
import csv
import gzip
import json
import subprocess
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];sys.path.insert(0,str(ROOT))
from runtime.link.compatibility import compare
SOURCE='''struct state { unsigned long value; union { unsigned long left, right; } u; unsigned long *next; };
unsigned long entry(struct state *s, unsigned long x) { s->value = x; return 1; }
'''

def main():
 p=argparse.ArgumentParser();p.add_argument('--work',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();w=a.work.resolve();r=a.out.resolve();w.mkdir(parents=True,exist_ok=True);r.mkdir(parents=True,exist_ok=True);records=[]
 def run(label,argv):
  q=subprocess.run(list(map(str,argv)),capture_output=True,text=True);records.append(dict(label=label,argv=list(map(str,argv)),rc=q.returncode,stdout=q.stdout,stderr=q.stderr));(r/'commands.json.gz').write_bytes(gzip.compress(json.dumps(records).encode()));q.check_returncode()
 reader=w/'source-effects';run('build',['python3', str(ROOT / 'tools/compiler.py'), 'effects', 'build',reader])
 cases={
 'baseline':(SOURCE,True),
 'entry-return':(SOURCE.replace('return 1;', 'return 9;'),True),
 'entry-return-expression':(SOURCE.replace('return 1;', 'return x+9;'),True),
 'undefined-entry-result':(SOURCE.replace('return 1;', 'unsigned long y; return y;'),False),
 'helper-result':(('__attribute__((noinline)) static unsigned long helper(unsigned long x){return x+1;}\n'+SOURCE).replace('s->value = x;', 's->value = helper(x);'),False),
 'shared-value':(SOURCE.replace('s->value = x;', 's->value = x+1;'),False),
 'write-guard':(SOURCE.replace('s->value = x;', 'if (x) s->value = x;'),True),
 'unresolved-return-call':(SOURCE.replace('return 1;', 'extern unsigned long opaque(void); return opaque();'),False),
 'union-write':(SOURCE.replace('s->value = x;', 's->u.left = x;'),False),
 'union-read':(SOURCE.replace('s->value = x;', 's->value = s->u.right;'),False),
 'union-byte-cast':(SOURCE.replace('s->value = x;', '*(unsigned char *)&s->u = x;'),False),
 'union-wide-overlap':(SOURCE.replace('s->value = x;', '*(__int128 *)&s->value = x;'),False),
 'loaded-pointer-write':(SOURCE.replace('s->value = x;', '*s->next = x;'),False),
 'loaded-pointer-read':(SOURCE.replace('s->value = x;', 's->value = *s->next;'),False),
 'global-pointer-escape':(SOURCE.replace('s->value = x;', 'extern unsigned long *escaped; escaped = &s->u.left; s->value = x;'),False),
 }
 rows=[]
 for name,(code,expected) in cases.items():
  src=w/(name+'.c');src.write_text(code);run(name+'-compile',['clang-18','-O1','-g','-fno-discard-value-names','-emit-llvm','-c',src,'-o',w/(name+'.bc')]);run(name+'-effects',[reader,'--input',w/(name+'.bc'),'--function','entry','--shared-state','--output',w/(name+'.json')])
  report=json.loads((w/(name+'.json')).read_text());baseline=json.loads((w/'baseline.json').read_text());result=compare(baseline,report);assert result['allowed']==expected,(name,result);rows.append([name,int(report['complete']),int(result['allowed']),result['reason']]);(r/(name+'.json.gz')).write_bytes(gzip.compress((w/(name+'.json')).read_bytes()))
 pointer=SOURCE.replace('unsigned long entry(', 'struct state *entry(').replace('return 1;', 'return s;')
 for name,code in [('pointer-baseline',pointer),('pointer-return-change',pointer.replace('return s;', 'return (struct state *)0;'))]:
  src=w/(name+'.c');src.write_text(code);run(name+'-compile',['clang-18','-O1','-g','-fno-discard-value-names','-emit-llvm','-c',src,'-o',w/(name+'.bc')]);run(name+'-effects',[reader,'--input',w/(name+'.bc'),'--function','entry','--shared-state','--output',w/(name+'.json')])
  report=json.loads((w/(name+'.json')).read_text());baseline=json.loads((w/'pointer-baseline.json').read_text());result=compare(baseline,report);assert result['allowed']==(name=='pointer-baseline'),(name,result);rows.append([name,int(report['complete']),int(result['allowed']),result['reason']]);(r/(name+'.json.gz')).write_bytes(gzip.compress((w/(name+'.json')).read_bytes()))
 with (r/'controls.csv').open('w') as f:
  writer=csv.writer(f,lineterminator='\n');writer.writerow(['case','complete','allowed','reason']);writer.writerows(rows)
 print('Shared controls passed:',len(rows))
if __name__=='__main__':main()
