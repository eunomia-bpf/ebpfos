#!/usr/bin/env python3
"""A lazy function must retain its real compilation unit; unknowns stay unknown."""
import re,json,subprocess,sys,tempfile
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
  before=unit.read_bytes()
  rows={r['function']:r for r in map(json.loads,subprocess.check_output([str(tool),str(unit)],text=True).splitlines())}
  assert set(rows)=={'owned','unknown'},rows
  assert Path(rows['owned']['unit']).name=='owner.c'and Path(rows['owned']['source']).name=='owner.c',rows
  def compiler_checksum(path):
   ir=subprocess.check_output(['llvm-dis-18',path,'-o','-'],text=True)
   return re.search(r'filename: "[^"]*owner.c"[^\n]*checksum: "([0-9a-f]+)"',ir)[1]
  expected=compiler_checksum(unit)
  assert rows['owned']['source_checksum']==rows['owned']['unit_checksum']==expected,rows
  assert rows['unknown']['unit']==rows['unknown']['source']=='<invalid>',rows
  assert rows['unknown']['source_checksum']==rows['unknown']['unit_checksum']=='',rows
  assert unit.read_bytes()==before
  # The checksum describes the compiled definition, even after its source
  # path changes. It must not silently read today's file for an older body.
  debug.write_text('extern int external(int);\nint owned(int n) { return external(n)+1; }\n')
  subprocess.run(['clang-18','-O0','-g','-emit-llvm','-c',str(debug),'-o',str(root/'fresh.bc')],check=True)
  fresh=json.loads(subprocess.check_output([str(tool),str(root/'fresh.bc')],text=True))
  assert fresh['source_checksum']==compiler_checksum(root/'fresh.bc')!=expected
  old={r['function']:r for r in map(json.loads,subprocess.check_output([str(tool),str(unit)],text=True).splitlines())}
  assert old['owned']['source_checksum']==expected
  # Header/configuration changes can move fields without changing the C
  # file checksum. Compare the compiled layouts, never today's header.
  header=root/'shape.h';consumer=root/'consumer.c'
  consumer.write_text('#include "shape.h"\nlong field(struct shape *p){return p->value;}\n')
  header.write_text('struct shape { union { long first; }; long value; };\n')
  before_layout=root/'before-layout.bc';after_layout=root/'after-layout.bc'
  subprocess.run(['clang-18','-O0','-g','-emit-llvm','-c',consumer,'-o',before_layout],check=True)
  header.write_text('struct shape { union { long first; }; long added[3]; long value; };\n')
  subprocess.run(['clang-18','-O0','-g','-emit-llvm','-c',consumer,'-o',after_layout],check=True)
  owners=[json.loads(subprocess.check_output([tool,path],text=True)) for path in [before_layout,after_layout]]
  assert owners[0]['source_checksum']==owners[1]['source_checksum']
  def layouts(path):
   return [json.loads(row['layout']) for row in map(json.loads,subprocess.check_output([tool,'--layouts',path],text=True).splitlines())]
  before_shape=next(r for r in layouts(before_layout) if r['name']=='shape')
  after_shape=next(r for r in layouts(after_layout) if r['name']=='shape')
  assert before_shape['size']==128 and after_shape['size']==320
  assert before_shape['members'][-1]['offset']==64 and after_shape['members'][-1]['offset']==256
  anonymous=next(r for r in layouts(before_layout) if not r['name'])
  assert anonymous['members'][0]['name']=='first' and anonymous['size']==64
  assert Path(anonymous['file']).name=='shape.h' and anonymous['line']==1
  assert layouts(before_layout)==layouts(before_layout)
  # The shared record enumeration preserves all source record kinds while
  # the migration reader still selects named structs and its own policies.
  cpp=root/'records.cpp'
  cpp.write_text('struct base { long first; };\n'
    'class derived : public base { public: union { long inner; }; long value; };\n'
    'union choice { long number; double real; };\n'
    'long use(derived *p, choice *q) { return p->value + q->number; }\n')
  cpp_ir=root/'records.bc'
  subprocess.run(['clang++-18','-O0','-g','-emit-llvm','-c',cpp,'-o',cpp_ir],check=True)
  cpp_layouts=layouts(cpp_ir)
  tagged={r['name']:r for r in cpp_layouts if r['name']}
  assert tagged['derived']['tag']==2 and tagged['choice']['tag']==23
  assert tagged['base']['tag']==19
  assert any(member['tag']==28 for member in tagged['derived']['members'])
  assert any(not r['name'] and r['tag']==23 for r in cpp_layouts)
  classifier=root/'layout-types'
  repository=Path(__file__).resolve().parents[3]
  subprocess.run([sys.executable,repository/'tools/compiler.py','migrate',
                  'build-layout-types',classifier],check=True)
  report=root/'classification.json'
  subprocess.run([classifier,before_layout,after_layout,report,'shape'],check=True)
  classified=json.loads(report.read_text())['types']
  assert len(classified)==1 and classified[0]['type']=='shape'
  assert classified[0]['old_bytes']==16 and classified[0]['new_bytes']==40
  # Retained members plus an added field take the side route (5d10a910ad).
  assert classified[0]['strategy']=='side'
  named=root/'named.c'
  named.write_text('struct plain { unsigned long value; };\nunsigned long read(struct plain *p){return p->value;}\n')
  named_old=root/'named-old.bc';named_new=root/'named-new.bc'
  subprocess.run(['clang-18','-O0','-g','-emit-llvm','-c',named,'-o',named_old],check=True)
  named.write_text('struct plain { unsigned long value,added; };\nunsigned long read(struct plain *p){return p->value+p->added;}\n')
  subprocess.run(['clang-18','-O0','-g','-emit-llvm','-c',named,'-o',named_new],check=True)
  subprocess.run([classifier,named_old,named_new,report,'plain'],check=True)
  assert json.loads(report.read_text())['types'][0]['strategy']=='side'
  for excluded in ['derived','choice']:
   refusal=subprocess.run([classifier,cpp_ir,cpp_ir,report,excluded],capture_output=True)
   assert refusal.returncode!=0 and b'missing complete source layout' in refusal.stderr
  both=list(map(json.loads,subprocess.check_output([str(tool),str(unit),str(root/'fresh.bc')],text=True).splitlines()))
  assert {(r['input'],r['function']) for r in both}=={
   (str(unit),'owned'),(str(unit),'unknown'),(str(root/'fresh.bc'),'owned')},both
  broken=root/'broken.bc';broken.write_bytes(b'not LLVM bitcode')
  refusal=subprocess.run([str(tool),str(broken)],capture_output=True)
  assert refusal.returncode!=0 and not refusal.stdout
 print('PASS: lazy ownership, shared record enumeration, compiled layouts, unchanged input, malformed refusal')
