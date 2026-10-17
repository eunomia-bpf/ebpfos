#!/usr/bin/env python3
"""Exercise real source interfaces and refusal to compose absent/erased bodies."""
import argparse,hashlib,subprocess,tempfile,re
from pathlib import Path
p=argparse.ArgumentParser()
for name in ['tool','original','candidate','image']:p.add_argument('--'+name,type=Path,required=True)
a=p.parse_args();before=[hashlib.sha256(x.read_bytes()).digest()for x in [a.original,a.candidate]]
with tempfile.TemporaryDirectory(prefix='process-router-')as directory:
 root=Path(directory)
 def run(candidate,name,tgid,output):
  return subprocess.run([str(a.tool),str(a.original),str(candidate),name,str(tgid),str(a.image),str(output)],capture_output=True)
 output=root/'valid.bc';r=run(a.candidate,'is_mergeable_anon_vma',1,output);assert not r.returncode,r.stderr
 subprocess.run(['opt-18','-passes=verify',str(output),'-disable-output'],check=True)
 ir=subprocess.check_output(['llvm-dis-18',str(output),'-o','-'],text=True)
 offset=int(re.search(rb'task_tgid_offset=(\d+)',r.stdout).group(1))
 assert 'inttoptr (i64 158 to ptr)'in ir and ('i64 '+str(offset))in ir
 for label,name,pid in [('zero','is_mergeable_anon_vma',0),('overflow','is_mergeable_anon_vma',4294967296),('missing','not_a_source_function',1)]:
  dest=root/(label+'.bc');assert run(a.candidate,name,pid,dest).returncode and not dest.exists()
 missing=root/'declaration.bc';subprocess.run(['llvm-extract-18','--delete','--func=is_mergeable_anon_vma',str(a.candidate),'-o',str(missing)],check=True)
 assert run(missing,'is_mergeable_anon_vma',1,root/'placeholder.bc').returncode
 stripped=root/'erased.bc';subprocess.run(['opt-18','-passes=strip',str(a.candidate),'-o',str(stripped)],check=True)
 assert run(stripped,'is_mergeable_anon_vma',1,root/'erased-output.bc').returncode
 assert before==[hashlib.sha256(x.read_bytes()).digest()for x in [a.original,a.candidate]]
print('PASS: composed real bodies;zero/overflow PID;missing body;declaration-only body;erased source interface;unchanged inputs')
