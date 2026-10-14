#!/usr/bin/env python3
"""The context packager retains independent reader and pure-scalar contracts."""
import argparse,subprocess,tempfile
from pathlib import Path

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--tool',type=Path,required=True);a=p.parse_args()
 with tempfile.TemporaryDirectory(prefix='rt-context-test-') as directory:
  root=Path(directory);source=root/'source.ll'
  source.write_text('''@owned = global i64 0
@private_data = global i64 1
@pointer_cell = global ptr null
define i64 @entry(ptr %p) section "fentry/native_root" {
 %v = call i64 @reader(ptr %p)
 %r = call i64 @member(i64 %v)
 %s = call i64 @calculation(i64 %r)
 ret i64 %s
}
define void @pointer_choice(i1 %condition) {
 %pointer = select i1 %condition, ptr @private_data, ptr null
 store ptr %pointer, ptr @pointer_cell
 ret void
}
define i64 @member(i64 %v) section "fexit/native_root" { ret i64 %v }
define i64 @calculation(i64 %v) #1 section ".text.calculation" { %r = add i64 %v, 1
 ret i64 %r }
define i64 @memory_reader(i64 %v) #2 { %r = load i64, ptr @private_data
 ret i64 %r }
define i64 @pointer_calculation(ptr %v) #1 { %r = ptrtoint ptr %v to i64
 ret i64 %r }
define linkonce_odr i64 @reader(ptr %p) #0 section "fexit/native_reader" !dbg !4 {
 %v = load volatile i64, ptr %p, !dbg !9
 ret i64 %v, !dbg !9
}
declare i64 @native_word() section ".ksyms"
attributes #0 = { noinline "ebpfos.checked.read" }
attributes #1 = { noinline memory(none) }
attributes #2 = { noinline memory(read) }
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
  assert 'select i1 %condition, ptr' not in text
  assert 'phi ptr [ @private_data, %pointer.choice.yes ], [ null, %pointer.choice.no ]' in text
  assert text.count('store ptr ')==1
  assert 'define internal i64 @member(' in text
  assert 'define linkonce_odr i64 @reader(' in text
  assert 'define i64 @calculation(' in text
  assert 'define internal i64 @memory_reader(' in text and 'define internal i64 @pointer_calculation(' in text
  assert '"ebpfos.checked.read"' in text and '!"arg:untrusted"' in text
  assert '@owned = global' in text and '@private_data = internal global' in text
  assert 'load volatile i64' in text and 'define i64 @entry(' in text
  lines=text.splitlines()
  assert 'section "fentry/native_root"' in next(line for line in lines if line.startswith('define ') and '@entry(' in line)
  for name in ['member','calculation','reader']:
   assert 'section ".text"' in next(line for line in lines if line.startswith('define ') and '@'+name+'(' in line),name
  assert 'declare i64 @native_word() section ".ksyms"' in text
  assembly=subprocess.check_output(['llc-18','-mtriple=bpf','-mcpu=v3',result,'-o','-'],text=True)
  assert not __import__('re').search(r'r[0-9]+ &= r[0-9]+',assembly),assembly
 print('PASS: only declared program roots retain entry sections; members use .text and native declarations retain .ksyms; source member internal; checked reader global; untrusted BTF debug tag, volatile read and exported data preserved; pure scalar global; memory/pointer computations internal; pointer alternatives use CFG/PHI and BPF emits no register mask')
if __name__=='__main__':main()
