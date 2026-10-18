#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Diagnostic callers preserve optional versus mandatory object contracts."""
import argparse,json,os,re,subprocess
from pathlib import Path

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for name in ('baseline','driver','out'):p.add_argument('--'+name,type=Path,required=True)
 a=p.parse_args();out=a.out.resolve();out.mkdir(parents=True,exist_ok=True);commands=[]
 def run(label,args):
  args=list(map(str,args));q=subprocess.run(args,capture_output=True,text=True,
      env={**os.environ,'EBPFOS_TYPE_BTF':str(out/'native.o')})
  commands.append(dict(label=label,argv=args,rc=q.returncode,stdout=q.stdout,stderr=q.stderr));(out/'commands.json').write_text(json.dumps(commands,indent=2));q.check_returncode();return q.stdout
 common='struct item { struct item *next; long value; }; struct task_struct { struct item *slot; };\n'
 native=out/'native.c';native.write_text(common+'long sample(struct item *p) { return p->value; } struct item *keep(struct task_struct *t) { return t->slot; }\n')
 run('native',['clang-18','-O1','-g','-target','bpf','-c',native,'-o',out/'native.o'])
 for name,tags in [('optional',['arg:trusted','arg:nullable']),('mandatory',['arg:trusted']),('untrusted',['arg:untrusted'])]:
  source=out/(name+'.c');attrs=''.join('__attribute__((btf_decl_tag("'+t+'")))'for t in tags)
  source.write_text(common+'long sample(struct item *p '+attrs+') { return p ? p->value : 0; }\n')
  run(name+'-cc',['clang-18','-O1','-g','-target','bpf','-emit-llvm','-c',source,'-o',out/(name+'.bc')]);bodies=[]
  for arm,driver in [('before',a.baseline),('after',a.driver)]:
   path=out/(name+'-'+arm+'.bc');text=run(name+'-'+arm,[driver.resolve(),'--input',out/(name+'.bc'),'--entry','sample','--btf',out/'native.o','--out',path])
   assert ('nullable_object_input\t0' in text)==(name=='optional'and arm=='after'),(name,arm,text)
   assert ('native_field_input\t0' in text)!=(name=='optional'and arm=='after'),(name,arm,text)
   ir=run(name+'-'+arm+'-ir',['llvm-dis-18',path,'-o','-']);body=re.search(r'^define[^\n]*@sample\([^\n]*\{\n(.*?)^}',ir,re.M|re.S)[1];bodies.append(re.sub(r'!\d+','!id',body))
  assert bodies[0]==bodies[1],name
 print('OPTIONAL_OBJECT_INPUT_CONTROLS 3; source bodies unchanged')
if __name__=='__main__':main()
