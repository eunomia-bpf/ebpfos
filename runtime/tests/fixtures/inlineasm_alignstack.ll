; SPDX-License-Identifier: GPL-2.0-only
; One LLVM source body, compiled natively and by the BPF backend.
source_filename = "inlineasm_alignstack.ll"
target triple = "x86_64-unknown-linux-gnu"

define i64 @inlineasm_case_alignstack(ptr %context) noinline noredzone nounwind "frame-pointer"="all" !dbg !4 {
entry:
 %local=alloca i64,align 32
 %input=load i64,ptr %context,align 8
 store i64 %input,ptr %local,align 32
 %misaligned=call i64 asm sideeffect alignstack "movq %rsp,$0; andq $$31,$0; addq $$7,$1", "=&r,=*m,*m,~{flags}"(ptr elementtype(i64) %local,ptr elementtype(i64) %local), !dbg !9
 %value=load i64,ptr %local,align 32
 %first=getelementptr i8,ptr %context,i64 8
 store i64 %value,ptr %first,align 8
 %second=getelementptr i8,ptr %context,i64 16
 store i64 %misaligned,ptr %second,align 8
 %result=xor i64 %value,%misaligned
 ret i64 %result
}

!llvm.dbg.cu = !{!0}
!llvm.module.flags = !{!6,!7,!8}
!0 = distinct !DICompileUnit(language: DW_LANG_C99, file: !1, producer: "LLVM source fixture", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug)
!1 = !DIFile(filename: "inlineasm_alignstack.ll", directory: ".")
!2 = !DIBasicType(name: "unsigned long", size: 64, encoding: DW_ATE_unsigned)
!3 = !DIDerivedType(tag: DW_TAG_pointer_type, baseType: null, size: 64)
!4 = distinct !DISubprogram(name: "inlineasm_case_alignstack", scope: !1, file: !1, line: 6, type: !5, scopeLine: 6, spFlags: DISPFlagDefinition | DISPFlagOptimized, unit: !0, retainedNodes: !11)
!5 = !DISubroutineType(types: !10)
!6 = !{i32 2, !"Debug Info Version", i32 3}
!7 = !{i32 2, !"Dwarf Version", i32 4}
!8 = !{i32 4, !"cf-protection-branch", i32 1}
!9 = !DILocation(line: 11, column: 2, scope: !4)
!10 = !{!2,!3}
!11 = !{!12}
!12 = !DILocalVariable(name: "context", arg: 1, scope: !4, file: !1, line: 6, type: !3)
