#!/usr/bin/env python3
"""Real separately lowered Linux entry: bind an erased, unused pointer to zero."""
import argparse,json,re,subprocess,tempfile
from pathlib import Path

def main():
 p=argparse.ArgumentParser();p.add_argument('--imports',type=Path,required=True);p.add_argument('--previous-imports',type=Path,required=True)
 p.add_argument('--caller',type=Path,required=True);p.add_argument('--provider',type=Path,required=True);p.add_argument('--symbol',default='__x64_sys_rseq');p.add_argument('--metadata-only',action='store_true');p.add_argument('--root');p.add_argument('--linker',type=Path);p.add_argument('--previous-linker',type=Path);p.add_argument('--record',default='pt_regs');a=p.parse_args();checks=[]
 with tempfile.TemporaryDirectory(prefix='unused-import-') as d:
  w=Path(d)
  def invoke(name,tool,caller,provider,accept):
   result=subprocess.run([str(tool.resolve()),str(caller.resolve()),str(w/(name+'.bc')),str(provider.resolve())],capture_output=True,text=True)
   assert (result.returncode==0)==accept,(name,result.stdout,result.stderr)
   checks.append(dict(name=name,accepted=result.returncode==0,message=result.stderr.strip() or result.stdout.strip()))
   return w/(name+'.bc')
  if a.metadata_only:
   caller=subprocess.check_output(['llvm-dis-18',a.caller,'-o','-'],text=True)
   provider=subprocess.check_output(['llvm-dis-18',a.provider,'-o','-'],text=True)
   symbol=a.symbol
   def assemble(name,text):
    (w/(name+'.ll')).write_text(text)
    subprocess.run(['llvm-as-18',w/(name+'.ll'),'-o',w/(name+'.bc')],check=True,capture_output=True)
    return w/(name+'.bc')
   invoke('previous-metadata-witness-refusal',a.previous_imports,a.caller,a.provider,False)
   output=invoke('metadata-witness-retained',a.imports,a.caller,a.provider,True)
   result=subprocess.check_output(['llvm-dis-18',output,'-o','-'],text=True)
   assert re.search(r'declare[^\n]*void @'+re.escape(symbol)+r'\(i64[^\n]*, i64',result)
   def witnesses(text):
    return [line.split(' = ',1)[1] for line in text.splitlines() if line.startswith('!') and symbol in line and 'ptr @' in line]
   assert witnesses(caller) and witnesses(caller)==witnesses(result)
   assert '!ebpfos.source.value-abi' in result
   if a.root:subprocess.run(['llvm-diff-18',str(a.caller),str(output),a.root],check=True,capture_output=True)
   last=max(map(int,re.findall(r'^!(\d+) =',caller,re.M)))+1
   nested=caller+'\n!sc.nested = !{!'+str(last)+'}\n!'+str(last)+' = !{ { [1 x i64] } { [1 x i64] [i64 ptrtoint (ptr @'+symbol+' to i64)] } }\n'
   invoke('nested-metadata-only-constant',a.imports,assemble('nested',nested),a.provider,True)
   direct=caller+'\ndefine void @direct_user(ptr %a, ptr %b) {\n call void @'+symbol+'(ptr %a, ptr %b)\n ret void\n}\n'
   mixed=invoke('direct-call-and-witness',a.imports,assemble('direct',direct),a.provider,True)
   text=subprocess.check_output(['llvm-dis-18',mixed,'-o','-'],text=True)
   assert re.search(r'call void @'+re.escape(symbol)+r'\(i64 0, i64 0\)',text)
   for label,declaration in [('external-storage','@escaped_import = global ptr @'),('private-storage','@escaped_import = private constant ptr @')]:
    invoke(label,a.imports,assemble(label,caller+'\n'+declaration+symbol+'\n'),a.provider,False)
   shared=re.search(r', (%[^ ]+ \{.*\})\}$',witnesses(caller)[0]);assert shared
   invoke('metadata-witness-also-in-storage',a.imports,assemble('shared-storage',caller+'\n@escaped_witness = private constant '+shared.group(1)+'\n'),a.provider,False)
   for label,extra in [
    ('noncallee-code-use','declare void @code_consumer(ptr)\ndefine void @observer() {\n call void @code_consumer(ptr @'+symbol+')\n ret void\n}\n'),
    ('callee-also-passed-as-data','define void @self_value() {\n call void @'+symbol+'(ptr @'+symbol+', ptr null)\n ret void\n}\n'),
    ('musttail-caller','define void @tail_user(ptr %a, ptr %b) {\n musttail call void @'+symbol+'(ptr %a, ptr %b)\n ret void\n}\n'),
    ('operand-bundle-caller','define void @bundle_user() {\n call void @'+symbol+'(ptr null, ptr null) [ \"deopt\"(i32 0) ]\n ret void\n}\n')]:
    invoke(label,a.imports,assemble(label,caller+'\n'+extra),a.provider,False)
   observed,count=re.subn(r'\bret void\b','call void asm sideeffect \"\", \"r\"(i64 %0)\n  ret void',provider,count=1)
   assert count==1
   invoke('provider-observes-word',a.imports,a.caller,assemble('observed',observed),False)
   pattern=r'(!DICompositeType\(tag: DW_TAG_structure_type, name: \"'+re.escape(a.record)+r'\"[^\n]*?size: )\d+'
   layout,count=re.subn(pattern,r'\g<1>8',provider);assert count>=1
   invoke('source-layout-mismatch',a.imports,a.caller,assemble('layout',layout),False)
   changed,count=re.subn(r'(define[^\n]*@'+re.escape(symbol)+r'\()i64 ',r'\g<1>i64 signext ',provider,count=1);assert count==1
   invoke('register-contract-mismatch',a.imports,a.caller,assemble('register',changed),False)
   byref,count=re.subn(r'(declare[^\n]*@'+re.escape(symbol)+r'\()ptr ',r'\g<1>ptr byref(i64) ',caller,count=1);assert count==1
   byref_input=assemble('byref',byref)
   invoke('byref-register-contract-mismatch',a.imports,byref_input,a.provider,False)
   if a.linker:
    assert a.root
    def link(label,tool,left,right,target,accept,compiled=True):
     directory=w/label;directory.mkdir();(directory/'members').write_text(a.root+'\n'+target+'\n')
     (directory/'units.tsv').write_text('function\tunit\n'+a.root+'\t'+str(left.resolve())+'\n'+target+'\t'+str(right.resolve())+'\n')
     argv=[str(tool.resolve()),'--units',str(directory/'units.tsv'),'--members',str(directory/'members'),'--out',str(directory/'linked.bc'),'--graph',str(directory/'graph.tsv')]
     if compiled:argv+=['--compiled-units']
     run=subprocess.run(argv,capture_output=True,text=True)
     assert (run.returncode==0)==accept,(label,run.stdout,run.stderr)
     checks.append(dict(name=label,accepted=run.returncode==0,message=run.stderr.strip() or run.stdout.strip()))
     return directory/'linked.bc'
    if a.previous_linker:link('previous-compiled-unit-refusal',a.previous_linker,a.caller,a.provider,symbol,False)
    linked=link('compiled-unit-provider-first',a.linker,a.caller,a.provider,symbol,True)
    subprocess.run(['llvm-diff-18',str(a.caller),str(linked),a.root],check=True,capture_output=True)
    link('ordinary-source-mode-unchanged',a.linker,a.caller,a.provider,symbol,False,compiled=False)
    renamed='zz_'+symbol
    link('compiled-unit-caller-first',a.linker,assemble('reverse-caller',caller.replace('@'+symbol,'@'+renamed)),assemble('reverse-provider',provider.replace('@'+symbol,'@'+renamed)),renamed,True)
    restored=link('compiled-unit-callback-abi-restored',a.linker,assemble('linked-escape',caller+'\n@escaped_import = global ptr @'+symbol+'\n'),a.provider,symbol,True)
    restored_text=subprocess.check_output(['llvm-dis-18',restored,'-o','-'],text=True)
    assert re.search(r'define[^\n]*void @'+re.escape(symbol)+r'\(ptr[^\n]*, ptr',restored_text)
    subprocess.run(['llvm-diff-18',str(a.caller),str(restored),a.root],check=True,capture_output=True)
    link('compiled-unit-source-layout-mismatch',a.linker,a.caller,assemble('linked-layout',layout),symbol,False)
    link('compiled-unit-observed-provider',a.linker,a.caller,assemble('linked-observed',observed),symbol,False)
    link('compiled-unit-register-mismatch',a.linker,a.caller,assemble('linked-register',changed),symbol,False)
    link('compiled-unit-byref-mismatch',a.linker,byref_input,a.provider,symbol,False)
   print(json.dumps(dict(checks=checks,controls=len(checks),witness_retained=True,original_body_equal=bool(a.root),admitted=0,kvm=False,failures=0),indent=2));return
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
