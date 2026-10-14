#!/usr/bin/env python3
"""Real separately lowered Linux entry: bind an erased, unused pointer to zero."""
import argparse,json,re,subprocess,tempfile
from pathlib import Path

def main():
 p=argparse.ArgumentParser();p.add_argument('--imports',type=Path,required=True);p.add_argument('--previous-imports',type=Path,required=True)
 p.add_argument('--caller',type=Path,required=True);p.add_argument('--provider',type=Path,required=True);p.add_argument('--symbol',default='__x64_sys_rseq');a=p.parse_args();checks=[]
 with tempfile.TemporaryDirectory(prefix='unused-import-') as d:
  w=Path(d)
  def invoke(name,tool,caller,provider,accept):
   result=subprocess.run([str(tool.resolve()),str(caller.resolve()),str(w/(name+'.bc')),str(provider.resolve())],capture_output=True,text=True)
   assert (result.returncode==0)==accept,(name,result.stdout,result.stderr)
   checks.append(dict(name=name,accepted=result.returncode==0,message=result.stderr.strip() or result.stdout.strip()))
   return w/(name+'.bc')
  invoke('previous-valid-refusal',a.previous_imports,a.caller,a.provider,False)
  output=invoke('bind-unused-pointer',a.imports,a.caller,a.provider,True)
  text=subprocess.check_output(['llvm-dis-18',output,'-o','-'],text=True)
  assert re.search(r'call i64 @'+re.escape(a.symbol)+r'\(i64(?: noundef)? 0\)',text),text[:4000]
  assert '!ebpfos.source.value-abi' in text
  source=subprocess.check_output(['llvm-dis-18',a.provider,'-o','-'],text=True)
  function=re.search(r'^define[^\n]*@'+re.escape(a.symbol)+r'\(i64[^%]*%([^,) ]+)',source,re.M)
  assert function
  argument='%'+function.group(1)
  changed,count=re.subn(r'(\bret i64 )-38\b',r'\g<1>'+argument,source)
  assert count==1
  (w/'observed.ll').write_text(changed);subprocess.run(['llvm-as-18',w/'observed.ll','-o',w/'observed.bc'],check=True,capture_output=True)
  invoke('provider-observes-value',a.imports,a.caller,w/'observed.bc',False)
  caller=subprocess.check_output(['llvm-dis-18',a.caller,'-o','-'],text=True)
  (w/'escape.ll').write_text(caller+'\n@escaped_import = global ptr @'+a.symbol+'\n')
  subprocess.run(['llvm-as-18',w/'escape.ll','-o',w/'escape.bc'],check=True,capture_output=True)
  invoke('import-address-escapes',a.imports,w/'escape.bc',a.provider,False)
  # Matching source argument layouts remain mandatory even though this body
  # does not read one. Change the actual complete record description only.
  changed,count=re.subn(r'(!DICompositeType\(tag: DW_TAG_structure_type, name: "pt_regs"[^\n]*?size: )\d+',r'\g<1>8',source,count=1)
  assert count==1
  (w/'layout.ll').write_text(changed);subprocess.run(['llvm-as-18',w/'layout.ll','-o',w/'layout.bc'],check=True,capture_output=True)
  invoke('source-layout-mismatch',a.imports,a.caller,w/'layout.bc',False)
 print(json.dumps(dict(checks=checks,failures=0),indent=2))
if __name__=='__main__':main()
