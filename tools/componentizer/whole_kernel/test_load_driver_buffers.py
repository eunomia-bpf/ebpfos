#!/usr/bin/env python3
"""Host diagnostic: valid sized callers retain independent global bodies."""
import argparse,os,re,subprocess
from pathlib import Path

def main():
 p=argparse.ArgumentParser(__doc__)
 for name in ['driver','baseline','btf','image-btf','legacy-btf','source','out']:p.add_argument('--'+name,type=Path,required=True)
 a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 def run(label,argv,env):
  r=subprocess.run(list(map(str,argv)),env=env,capture_output=True,text=True);(a.out/(label+'.log')).write_text(r.stdout+r.stderr);r.check_returncode()
 def body(text,name):
  lines=text.splitlines();start=next(i for i,line in enumerate(lines) if line.startswith('define ') and '@'+name+'(' in line);stop=next(i for i in range(start,len(lines)) if lines[i]=='}')
  return '\n'.join(re.sub(r'(?:, )?![\w.]+ !\d+','',line) for line in lines[start:stop+1] if '@llvm.dbg.' not in line)
 for name in ['ordinary','address','fixed_extent']:
  texts={}
  for label,driver,image in [('before',a.baseline,a.image_btf),('after',a.driver,a.image_btf),('legacy',a.driver,a.legacy_btf)]:
   output=a.out/(name+'-'+label+'.bc');env={**os.environ,'EBPFOS_TYPE_BTF':str(image.resolve())}
   run(name+'-'+label,[driver,'--input',a.source,'--entry',name,'--btf',a.btf,'--out',output],env)
   run(name+'-'+label+'-verify',['opt-18','-passes=verify',output,'-disable-output'],env)
   texts[label]=subprocess.check_output(['llvm-dis-18',output,'-o','-'],text=True)
  assert body(texts['before'],name)==body(texts['after'],name)==body(texts['legacy'],name),name
  assert texts['before'].splitlines()[1:]==texts['legacy'].splitlines()[1:],name
  if name in ['ordinary','address']:
   assert re.search(r'and i64 .*?, 1',texts['after']),name
   assert 'arg:sz:2' in texts['after'],name
   if name=='address':assert '__wk_address_1' in texts['after'] and 'inttoptr i64' in texts['after']
  else:assert body(texts['before'],'__wk_load_test')==body(texts['after'],'__wk_load_test'),name
 print('two generic sized callers use variable counts 0..1; address input is a value; global instructions and legacy/ordinary entries unchanged')
if __name__=='__main__':main()
