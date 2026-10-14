#!/usr/bin/env python3
"""The context packager must retain checked-reader linkage and BTF debug tags."""
import argparse,subprocess,tempfile
from pathlib import Path

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--tool',type=Path,required=True);a=p.parse_args()
 with tempfile.TemporaryDirectory(prefix='rt-context-test-') as directory:
  root=Path(directory);source=root/'source.ll'
  source.write_text('''@owned = global i64 0
@private_data = global i64 1
define i64 @entry(ptr %p) {
 %v = call i64 @reader(ptr %p)
 %r = call i64 @member(i64 %v)
 ret i64 %r
}
define i64 @member(i64 %v) { ret i64 %v }
define linkonce_odr i64 @reader(ptr %p) #0 !dbg !4 {
 %v = load volatile i64, ptr %p, !dbg !9
 ret i64 %v, !dbg !9
}
attributes #0 = { noinline "ebpfos.checked.read" }
!llvm.dbg.cu = !{!0}
!llvm.module.flags = !{!10}
!0 = distinct !DICompileUnit(language: DW_LANG_C, file: !1, producer: "context test", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug)
!1 = !DIFile(filename: "reader.c", directory: ".")
!2 = !DIBasicType(name: "unsigned long", size: 64, encoding: DW_ATE_unsigned)
!3 = !DISubroutineType(types: !5)
!4 = distinct !DISubprogram(name: "reader", linkageName: "reader", scope: !1, file: !1, line: 1, type: !3, scopeLine: 1, spFlags: DISPFlagDefinition, unit: !0, retainedNodes: !6)
!5 = !{!2, !11}
!6 = !{!7}
!7 = !DILocalVariable(name: "address", arg: 1, scope: !4, file: !1, line: 1, type: !11, annotations: !8)
!8 = !{!12}
!9 = !DILocation(line: 1, scope: !4)
!10 = !{i32 2, !"Debug Info Version", i32 3}
!11 = !DIDerivedType(tag: DW_TAG_pointer_type, baseType: null, size: 64)
!12 = !{!"btf_decl_tag", !"arg:untrusted"}
''')
  result=root/'result.bc';subprocess.run([a.tool.resolve(),source,result,'entry','owned'],check=True)
  subprocess.run(['opt-18','-passes=verify',result,'-disable-output'],check=True)
  text=subprocess.check_output(['llvm-dis-18',result,'-o','-'],text=True)
  assert 'define internal i64 @member(' in text
  assert 'define linkonce_odr i64 @reader(' in text
  assert '"ebpfos.checked.read"' in text and '!"arg:untrusted"' in text
  assert '@owned = global' in text and '@private_data = internal global' in text
  assert 'load volatile i64' in text and 'define i64 @entry(' in text
 print('PASS: source member internal; checked reader global; untrusted BTF debug tag, volatile read and exported data preserved')
if __name__=='__main__':main()
