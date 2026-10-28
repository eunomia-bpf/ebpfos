from tests.compiler.ir import assert_same_ir
#!/usr/bin/env python3
"""Erased opaque formals need no layout; surviving source values still do."""
import argparse,json,subprocess
from pathlib import Path

META='''
!llvm.dbg.cu = !{!0}
!llvm.module.flags = !{!3,!4}
!0 = distinct !DICompileUnit(language: DW_LANG_C99, file: !1, producer: "projection-control", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug)
!1 = !DIFile(filename: "projection.c", directory: "/")
!3 = !{i32 2, !"Dwarf Version", i32 4}
!4 = !{i32 2, !"Debug Info Version", i32 3}
!5 = !DIBasicType(name: "unsigned long", size: 64, encoding: DW_ATE_unsigned)
!6 = !DIBasicType(name: "unsigned", size: 32, encoding: DW_ATE_unsigned)
!7 = !DICompositeType(tag: DW_TAG_structure_type, name: "opaque", file: !1, flags: DIFlagFwdDecl)
!8 = !DIDerivedType(tag: DW_TAG_pointer_type, baseType: !7, size: 64)
!9 = !DIBasicType(name: "char", size: 8, encoding: DW_ATE_signed_char)
!10 = !DIDerivedType(tag: DW_TAG_pointer_type, baseType: !9, size: 64)
!11 = !DICompositeType(tag: DW_TAG_structure_type, name: "word", file: !1, size: 64, elements: !12)
!12 = !{!16}
!16 = !DIDerivedType(tag: DW_TAG_member, name: "bits", scope: !11, file: !1, baseType: !5, size: 64)
!17 = !DIDerivedType(tag: DW_TAG_pointer_type, baseType: !11, size: 64)
!18 = !DIDerivedType(tag: DW_TAG_pointer_type, baseType: !7, size: 64, annotations: !60)
!19 = !DIBasicType(name: "long", size: 64, encoding: DW_ATE_signed)
!60 = !{!61}
!61 = !{!"btf_type_tag", !"restricted"}
!13 = !{!30}
!30 = !DISubroutineType(types: !31)
!31 = !{!5, LOGICAL}
!43 = !{!40}
!40 = !DISubroutineType(types: !41)
!41 = !{!5, TRANSPORT}
!14 = !DISubprogram(name: "provider", scope: !1, file: !1, type: !40, flags: DIFlagPrototyped, spFlags: 0)
!15 = distinct !DISubprogram(name: "provider", scope: !1, file: !1, type: !40, flags: DIFlagPrototyped, spFlags: DISPFlagDefinition, unit: !0)
'''

BPF_ENTRY='''
@_license = constant [4 x i8] c"GPL\\00", section "license"
define i32 @projected_probe(ptr %ctx) section "syscall" !dbg !90 {
 call void @llvm.dbg.value(metadata ptr %ctx, metadata !95, metadata !DIExpression()), !dbg !94
 %state=load i64, ptr %ctx, align 8, !dbg !94
 %seed=xor i64 %state, -7046029254386353131, !dbg !94
 %cell=getelementptr i64, ptr %ctx, i64 24, !dbg !94
 store i64 %seed, ptr %cell, align 8, !dbg !94
 %result=call i64 @root(ptr %cell, i64 %state), !dbg !94
 %value=load i64, ptr %cell, align 8, !dbg !94
 %out0=getelementptr i64, ptr %ctx, i64 22, !dbg !94
 %out1=getelementptr i64, ptr %ctx, i64 23, !dbg !94
 store i64 %result, ptr %out0, align 8, !dbg !94
 store i64 %value, ptr %out1, align 8, !dbg !94
 %check=xor i64 %value, %result, !dbg !94
 store i64 %check, ptr %cell, align 8, !dbg !94
 ret i32 0, !dbg !94
}
declare void @llvm.dbg.value(metadata, metadata, metadata)
!95 = !DILocalVariable(name: "ctx", arg: 1, scope: !90, file: !1, line: 1, type: !93)
!96 = !{!95}
!90 = distinct !DISubprogram(name: "projected_probe", scope: !1, file: !1, line: 1, type: !91, flags: DIFlagPrototyped, spFlags: DISPFlagDefinition, unit: !0, retainedNodes: !96)
!91 = !DISubroutineType(types: !92)
!92 = !{!6,!93}
!93 = !DIDerivedType(tag: DW_TAG_pointer_type, baseType: !5, size: 64)
!94 = !DILocation(line: 1, column: 1, scope: !90)
'''


def main():
 p=argparse.ArgumentParser(description=__doc__)
 for key in ['tool','previous','out']:p.add_argument('--'+key,type=Path,required=True)
 a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);commands=[];checks=[]
 def run(argv,accept=True):
  q=subprocess.run(list(map(str,argv)),capture_output=True,text=True)
  commands.append(dict(argv=list(map(str,argv)),returncode=q.returncode,stdout=q.stdout,stderr=q.stderr));(a.out/'commands.json').write_text(json.dumps(commands))
  assert(q.returncode==0)==accept,(argv,q.stdout,q.stderr)
  return q
 def check(name,logical,transport,types,accept,mutate=lambda c,b:(c,b),flags=('--source-closure',)):
  d=a.out/name;d.mkdir(exist_ok=True);meta=META.replace('LOGICAL',logical).replace('TRANSPORT',transport)
  params=', '.join(t+' %a'+str(i)for i,t in enumerate(types));values=', '.join(t+' %a'+str(i)for i,t in enumerate(types))
  header='target datalayout = "e-m:e-p:64:64-i64:64-i128:128-n32:64-S128"\ntarget triple = "bpf"\n'
  caller=header+'define i64 @root('+params+') {\n %r=call i64 @provider('+values+')\n ret i64 %r\n}\ndeclare !dbg !14 !ebpfos.source.value-abi !13 !ebpfos.source.transport-abi !43 i64 @provider('+', '.join(types)+')\n'+meta
  body=header+'define i64 @provider('+params+') !dbg !15 !ebpfos.source.value-abi !13 !ebpfos.source.transport-abi !43 {\n %r=add i64 '+('%a'+str(len(types)-1)if types and types[-1]=='i64'else'0')+', 7\n ret i64 %r\n}\n'+meta
  caller,body=mutate(caller,body)
  for key,text in [('caller',caller),('provider',body)]:
   (d/(key+'.ll')).write_text(text);run(['llvm-as-18',d/(key+'.ll'),'-o',d/(key+'.bc')])
  q=run([a.tool,*flags,d/'caller.bc',d/'joined.bc',d/'provider.bc'],accept)
  checks.append(dict(case=name,accepted=accept,diagnostic=q.stderr))
  if accept:
   run(['opt-18','-passes=verify',d/'joined.bc','-disable-output']);run(['llvm-diff-18',d/'provider.bc',d/'joined.bc','provider'])
  return d
 d=check('erased-prefix','!8,!5','!5',['i64'],True)
 check('erased-suffix','!5,!8','!5',['i64'],True)
 check('erased-both','!8,!5,!8','!5',['i64'],True)
 check('record-word','!8,!11','!11',['i64'],True)
 ordinary=check('ordinary-unchanged','!5','!5',['i64'],True)
 check('live-opaque','!8,!5','!8,!5',['ptr','i64'],False)
 check('opaque-mapped-to-concrete','!8,!5,!8','!17,!5',['ptr','i64'],False)
 check('erased-record-value','!7,!5','!5',['i64'],False)
 check('tagged-erased-pointer','!18,!5','!5',['i64'],False)
 check('ambiguous-value','!8,!5,!5','!5',['i64'],False)
 check('reordered-values','!8,!6,!5','!5,!6',['i64','i32'],False)
 check('wrong-width','!8,!6','!6',['i64'],False)
 check('missing-transport','!8,!5','!5',['i64'],False,lambda c,b:(c.replace(' !ebpfos.source.transport-abi !43',''),b))
 check('different-source','!8,!5','!5',['i64'],False,lambda c,b:(c,b.replace('name: "opaque"','name: "different"')))
 check('ordinary-mode-refuses','!8,!5','!5',['i64'],False,flags=('--link',))
 check('native-mode-refuses','!8,!5','!5',['i64'],False,lambda c,b:(c.replace('i64 @provider(i64)\n','i64 @provider(i64) section ".ksyms"\n'),b),flags=('--replace-native','--source-closure'))
 # Keep a real surviving pointer identical in source and transport.
 check('pointer-survives','!10,!8,!5','!10,!5',['ptr','i64'],True)
 check('changed-surviving-pointer','!10,!8,!5','!10,!5',['ptr','i64'],False,lambda c,b:(c,b.replace('type: !40, flags:', 'type: !30, flags:')))
 check('different-projections','!8,!5,!19','!5',['i64'],False,lambda c,b:(c,b.replace('!41 = !{!5, !5}','!41 = !{!5, !19}')))
 check('pointer-to-word','!8,!17','!17',['i64'],False)
 check('different-surviving-layout','!8,!17,!5','!17,!5',['ptr','i64'],False,lambda c,b:(c,b.replace('name: "word", file: !1, size: 64','name: "word", file: !1, size: 128')))
 check('pointer-write','!8,!17,!5','!17,!5',['ptr','i64'],True,lambda c,b:(c+BPF_ENTRY,b.replace(' %r=add i64 %a1, 7',' %old=load i64, ptr %a0, align 8\n %sum=add i64 %old, %a1\n store i64 %sum, ptr %a0, align 8\n %r=xor i64 %sum, %a1')))
 run([a.previous,'--source-closure',ordinary/'caller.bc',ordinary/'previous.bc',ordinary/'provider.bc'])
 assertassert_same_ir(ordinary/'previous.bc', ordinary/'joined.bc') is None
 old=run([a.previous,'--source-closure',d/'caller.bc',d/'previous.bc',d/'provider.bc'],False);assert 'incompatible logical source prototype'in old.stderr
 (d/'oracle.c').write_text('extern unsigned long root(unsigned long);int main(void){for(unsigned long i=0;i<4096;++i)if(root(i*0x9e3779b97f4a7c15UL)!=i*0x9e3779b97f4a7c15UL+7)return 1;return 0;}')
 run(['clang-18','-Wno-override-module',d/'joined.bc',d/'oracle.c','-o',d/'host']);run([d/'host'])
 (a.out/'summary.json').write_text(json.dumps(dict(cases=checks,host_pairs=4096),indent=2));print('projected record arguments:',len(checks),'controls;4096 host pairs PASS')
