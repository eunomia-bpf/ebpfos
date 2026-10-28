"""Effect-shape and composition regressions; host diagnostics, not admission."""

import argparse,json,subprocess,tempfile

from pathlib import Path


def main():
    global a, accepted, base, bounded, cases, d, ir, label, out, p, r, report, row, source, temp, text
    p=argparse.ArgumentParser()
    p.add_argument('tool',type=Path)
    a=p.parse_args()
    with tempfile.TemporaryDirectory()as temp:
     d=Path(temp);base=d/'base.ll';base.write_text('''
declare i64 @stateful(i64, i64)
define i64 @root(i64 %a, i64 %b) {
 %r = call i64 @stateful(i64 %a, i64 %b)
 ret i64 %r
}
''')
     cases={
     'scalar':('define i64 @policy(i64 %x) { %y = add i64 %x, 1\n ret i64 %y }',True),
     'write':('@g = global i64 0\ndefine i64 @policy(i64 %x) { store i64 %x, ptr @g\n ret i64 %x }',False),
     'read':('@g = global i64 0\ndefine i64 @policy(i64 %x) { %y = load i64, ptr @g\n ret i64 %y }',False),
     'callback':('declare i64 @callback(i64)\ndefine i64 @policy(i64 %x) { %y = call i64 @callback(i64 %x)\n ret i64 %y }',False),
     'loop':('define i64 @policy(i64 %x) { br label %loop\nloop: br label %loop }',False),
     'poison':('define i64 @policy(i64 %x) { ret i64 poison }',False),
     'hidden-global':('@g = global i64 0\ndefine i64 @policy(i64 %x) { ret i64 ptrtoint (ptr @g to i64) }',False),
     'overflow':('define i64 @policy(i64 %x) { %y = add nuw i64 %x, 1\n ret i64 %y }',False),
     'shift':('define i64 @policy(i64 %x) { %y = shl i64 %x, %x\n ret i64 %y }',False),
     'declaration':('declare i64 @policy(i64)',False),
     'signature':('define i32 @policy(i32 %x) { ret i32 %x }',False),
     'unrelated':('define i64 @policy(i64 %x) { ret i64 %x }\ndefine i64 @unrelated() { store i64 3, ptr null\n ret i64 0 }',True),
     }
     for label,(text,accepted)in cases.items():
      source=d/(label+'.ll');source.write_text(text);out=d/(label+'.bc');report=d/(label+'.json')
      r=subprocess.run([str(a.tool.resolve()),str(base),str(source),'root','stateful','0',str(out),str(report),'policy'],capture_output=True)
      assert (r.returncode==0)==accepted,(label,r.stderr)
      row=json.loads(report.read_text());assert row['accepted']==accepted,(label,row)
      if accepted:
       ir=subprocess.check_output(['llvm-dis-18',out,'-o','-'],text=True)
       assert ir.count('call i64 @stateful(')==1 and 'i64 %b)'in ir
       assert '@unrelated'not in ir and '__ebpfos_policy.'not in ir
      else:assert not out.exists(),label
      print(label,'accept'if accepted else'refuse')
     bounded={
      'constant-bit':('define i64 @policy(i64 %x) { ret i64 32768 }',True),
      'select-bit':('define i64 @policy(i64 %x) { %c = icmp eq i64 %x, 1\n %v = select i1 %c, i64 32768, i64 0\n ret i64 %v }',True),
      'phi-bit':('define i64 @policy(i64 %x) { %c = icmp eq i64 %x, 1\n br i1 %c, label %yes, label %no\nyes: br label %end\nno: br label %end\nend: %v = phi i64 [32768,%yes],[0,%no]\n ret i64 %v }',True),
      'unrelated-bit':('define i64 @policy(i64 %x) { ret i64 2 }',False),
      'dynamic-output':('define i64 @policy(i64 %x) { ret i64 %x }',False),
      'arithmetic-output':('define i64 @policy(i64 %x) { %v = and i64 %x, 32768\n ret i64 %v }',False),
      'effectful-bit':('@g = global i64 0\ndefine i64 @policy(i64 %x) { store i64 1, ptr @g\n ret i64 32768 }',False),
     }
     for label,(text,accepted)in bounded.items():
      source=d/(label+'.ll');source.write_text(text);out=d/(label+'.bc');report=d/(label+'.json')
      r=subprocess.run([str(a.tool.resolve()),str(base),str(source),'root','stateful','0',str(out),str(report),'policy','--or-mask=0x8000'],capture_output=True)
      assert (r.returncode==0)==accepted,(label,r.stderr)
      row=json.loads(report.read_text());assert row['accepted']==accepted and row['allowed_bits']=='32768'
      if accepted:
       ir=subprocess.check_output(['llvm-dis-18',out,'-o','-'],text=True)
       assert 'or i64 %a,'in ir and ir.count('call i64 @stateful(')==1 and 'i64 %b)'in ir
      else:assert not out.exists(),label
      print(label,'accept'if accepted else'refuse')
