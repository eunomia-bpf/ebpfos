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
  expected=hashlib.md5(debug.read_bytes()).hexdigest()
  assert rows['owned']['source_checksum']==rows['owned']['unit_checksum']==expected,rows
  assert rows['unknown']['unit']==rows['unknown']['source']=='<invalid>',rows
  assert rows['unknown']['source_checksum']==rows['unknown']['unit_checksum']=='',rows
  assert hashlib.sha256(unit.read_bytes()).digest()==before
  # The checksum describes the compiled definition, even after its source
  # path changes. It must not silently read today's file for an older body.
  debug.write_text('extern int external(int);\nint owned(int n) { return external(n)+1; }\n')
  subprocess.run(['clang-18','-O0','-g','-emit-llvm','-c',str(debug),'-o',str(root/'fresh.bc')],check=True)
  fresh=json.loads(subprocess.check_output([str(tool),str(root/'fresh.bc')],text=True))
  assert fresh['source_checksum']==hashlib.md5(debug.read_bytes()).hexdigest()!=expected
  old={r['function']:r for r in map(json.loads,subprocess.check_output([str(tool),str(unit)],text=True).splitlines())}
  assert old['owned']['source_checksum']==expected
  both=list(map(json.loads,subprocess.check_output([str(tool),str(unit),str(root/'fresh.bc')],text=True).splitlines()))
  assert {(r['input'],r['function']) for r in both}=={
   (str(unit),'owned'),(str(unit),'unknown'),(str(root/'fresh.bc'),'owned')},both
  broken=root/'broken.bc';broken.write_bytes(b'not LLVM bitcode')
  refusal=subprocess.run([str(tool),str(broken)],capture_output=True)
  assert refusal.returncode!=0 and not refusal.stdout
 print('PASS: lazy ownership, external declarations, unknown ownership, unchanged input, malformed refusal')
