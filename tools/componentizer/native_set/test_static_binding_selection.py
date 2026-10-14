#!/usr/bin/env python3
"""Generic bulk selection of original static-call member prototypes."""
import argparse,json,subprocess,tempfile
from pathlib import Path

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--selector',type=Path,required=True);p.add_argument('--pahole',type=Path,required=True);a=p.parse_args()
 with tempfile.TemporaryDirectory(prefix='static-binding-selection-') as tmp:
  w=Path(tmp);c=w/'image.c';o=w/'image.o'
  c.write_text('''struct object {unsigned value;};
struct operations {void (*run)(unsigned value); struct object *(*get)(void); void (*buffer)(void *); unsigned not_callback;};
struct operations operations;
void real_run(unsigned value) {} struct object *real_get(void) {return 0;}
void mismatch(unsigned long value) {} void real_buffer(void *value) {}
asm(".globl run\\n.type run,@function\\n.set run,real_run\\n.globl get\\n.type get,@function\\n.set get,real_get\\n.globl buffer\\n.type buffer,@function\\n.set buffer,real_buffer");
unsigned data;
''')
  subprocess.run(['clang-18','-g','-O0','-c',c,'-o',o],check=True);subprocess.run([a.pahole.resolve(),'-J','--btf_features=var,global_var',o],check=True)
  (w/'plan.md').write_text('## Entries\nWK extends\n');(w/'base.def').write_text('');(w/'capture.c').write_text('')
  cases=[('run','operations','run',True,None),('get','operations','get',True,None),('missing','operations','run',False,'missing original executable symbol'),('run','operations','missing',False,'missing unique original callback member prototype'),('run','missing','run',False,'missing unique original callback member prototype'),('run','operations','not_callback',False,'missing unique original callback member prototype'),('mismatch','operations','run',False,'original FUNC differs from callback member prototype'),('buffer','operations','buffer',False,'void-pointer extent has no BTF contract'),('data','operations','run',False,'missing original executable symbol')]
  for i,(native,record,field,selected,reason) in enumerate(cases):
   (w/'bindings.tsv').write_text('source\tnative\trecord\tfield\nsource_'+str(i)+'\t'+native+'\t'+record+'\t'+field+'\n')
   q=subprocess.run([a.selector.resolve(),w/'plan.md',w/'base.def',w/'capture.c',o,o,o,w/'out.def',o,w/'bindings.tsv'],capture_output=True,text=True,check=True);s=json.loads(q.stdout);x=s['entries'][0];assert s['declared']==1 and (x['status']=='selected')==selected,(i,x)
   if reason:assert x['reason']==reason,(i,x)
   if native=='get':assert 'KF_RET_NULL' in (w/'out.def').read_text()
   if selected:assert 'NATIVE_STATIC_CALL(source_'+str(i)+', '+native+', '+record+', '+field+', ' in (w/'out.def').read_text()
   print(str(i)+' PASS '+native+' '+str(selected))
if __name__=='__main__':main()
