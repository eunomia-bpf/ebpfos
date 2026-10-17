#!/usr/bin/env python3
"""A lazy function must retain its real compilation unit; unknowns stay unknown."""
import hashlib,json,subprocess,sys,tempfile
from pathlib import Path

def main():
 tool=Path(sys.argv[1]).resolve()
 with tempfile.TemporaryDirectory(prefix='source-ownership-')as directory:
  root=Path(directory);debug=root/'owner.c';plain=root/'unknown.c'
  debug.write_text('extern int external(int);\nint owned(int n) { return external(n); }\n')
  plain.write_text('int unknown(int n) { return n + 1; }\n')
  for source,flags in [(debug,['-g']), (plain,[])]:
   subprocess.run(['clang-18','-O0','-emit-llvm','-c',*flags,str(source),'-o',str(source.with_suffix('.bc'))],check=True)
  unit=root/'linked.bc';subprocess.run(['llvm-link-18',str(debug.with_suffix('.bc')),str(plain.with_suffix('.bc')),'-o',str(unit)],check=True)
  before=hashlib.sha256(unit.read_bytes()).digest()
  rows={r['function']:r for r in map(json.loads,subprocess.check_output([str(tool),str(unit)],text=True).splitlines())}
  assert set(rows)=={'owned','unknown'},rows
  assert Path(rows['owned']['unit']).name=='owner.c'and Path(rows['owned']['source']).name=='owner.c',rows
  assert rows['unknown']['unit']==rows['unknown']['source']=='<invalid>',rows
  assert hashlib.sha256(unit.read_bytes()).digest()==before
  broken=root/'broken.bc';broken.write_bytes(b'not LLVM bitcode')
  refusal=subprocess.run([str(tool),str(broken)],capture_output=True)
  assert refusal.returncode!=0 and not refusal.stdout
 print('PASS: lazy ownership, external declarations, unknown ownership, unchanged input, malformed refusal')
if __name__=='__main__':main()
