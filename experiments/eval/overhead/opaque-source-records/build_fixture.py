#!/usr/bin/env python3
"""Test fixture only: assemble source IR, use the product linker, then BPF codegen."""
import argparse,gzip,json,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'tools/componentizer/component_link'))
from test_packet_imports import META

def main():
 p=argparse.ArgumentParser(__doc__)
 for name in ['tool','previous','packets','work','out']:p.add_argument('--'+name,type=Path,required=True)
 a=p.parse_args();a.work.mkdir(parents=True,exist_ok=True);a.out.mkdir(parents=True,exist_ok=True)
 def run(label,argv,accepted=True):
  argv=list(map(str,argv));q=subprocess.run(argv,capture_output=True,text=True)
  with gzip.open(a.out/(label+'.json.gz'),'wt')as f:json.dump(dict(argv=argv,rc=q.returncode,stdout=q.stdout,stderr=q.stderr),f)
  assert(q.returncode==0)==accepted,(label,q.stdout,q.stderr)
  return q.stdout
 header='target datalayout = "e-m:e-p:64:64-i64:64-i128:128-n32:64-S128"\ntarget triple = "x86_64-unknown-linux-gnu"\n'
 meta=META.replace('TYPES','!5, !10, !5').replace('file: !1, size: 64, elements: !8)','file: !1, flags: DIFlagFwdDecl)')
 extra='''
!20 = distinct !DISubprogram(name: "root", scope: !1, file: !1, type: !11, flags: DIFlagPrototyped, spFlags: DISPFlagDefinition | DISPFlagLocalToUnit, unit: !0, retainedNodes: !44)
!21 = !DISubroutineType(types: !22)
!22 = !{!10,!10}
!23 = distinct !DISubprogram(name: "produce", scope: !1, file: !1, type: !21, flags: DIFlagPrototyped, spFlags: DISPFlagDefinition | DISPFlagLocalToUnit, unit: !0, retainedNodes: !45)
!24 = !DIDerivedType(tag: DW_TAG_pointer_type, baseType: null, size: 64)
!25 = !DISubroutineType(types: !27)
!26 = distinct !DISubprogram(name: "fixture", scope: !1, file: !1, type: !25, flags: DIFlagPrototyped, spFlags: DISPFlagDefinition, unit: !0, retainedNodes: !46)
!27 = !{!6,!24}
!30 = !DIGlobalVariableExpression(var: !31, expr: !DIExpression())
!31 = distinct !DIGlobalVariable(name: "producer_calls", scope: !0, file: !1, type: !5, isLocal: false, isDefinition: true)
!32 = !{!30}
!33 = !DILocation(line: 1, column: 1, scope: !20)
!34 = !DILocation(line: 1, column: 1, scope: !26)
!35 = !DILocation(line: 1, column: 1, scope: !23)
!40 = !DILocalVariable(name: "p", arg: 1, scope: !20, file: !1, type: !10)
!41 = !DILocalVariable(name: "x", arg: 2, scope: !20, file: !1, type: !5)
!42 = !DILocalVariable(name: "p", arg: 1, scope: !23, file: !1, type: !10)
!43 = !DILocalVariable(name: "ctx", arg: 1, scope: !26, file: !1, type: !24)
!44 = !{!40,!41}
!45 = !{!42}
!46 = !{!43}
'''
 caller=header+'''
@producer_calls = global i64 0, align 8, !dbg !30
@fixture_license = constant [4 x i8] c"GPL\\00", section "license"
define internal ptr @produce(ptr %p) noinline !dbg !23 {
 call void @llvm.dbg.value(metadata ptr %p, metadata !42, metadata !DIExpression()), !dbg !35
 %before = load volatile i64, ptr @producer_calls
 %after = add i64 %before, 1
 store volatile i64 %after, ptr @producer_calls
 ret ptr %p
}
define internal i64 @root(ptr %p, i64 %x) noinline !dbg !20 {
 call void @llvm.dbg.value(metadata ptr %p, metadata !40, metadata !DIExpression()), !dbg !33
 call void @llvm.dbg.value(metadata i64 %x, metadata !41, metadata !DIExpression()), !dbg !33
 %address = call ptr @produce(ptr %p), !dbg !33
 %result = call i64 @provider(ptr %address, i64 %x), !dbg !33
 ret i64 %result
}
declare !dbg !14 !ebpfos.source.value-abi !13 i64 @provider(ptr, i64)
define i32 @fixture(ptr %ctx) section "syscall" !dbg !26 {
entry:
 call void @llvm.dbg.value(metadata ptr %ctx, metadata !43, metadata !DIExpression()), !dbg !34
 store volatile i64 0, ptr @producer_calls
 br label %loop
loop:
 %i = phi i64 [0, %entry], [%next, %ok]
 %low = and i64 %i, 1
 %address = inttoptr i64 %low to ptr
 %x = mul i64 %i, -59
 %result = call i64 @root(ptr %address, i64 %x), !dbg !34
 %extra = xor i64 %low, 1
 %expected = add i64 %x, %extra
 %value_ok = icmp eq i64 %result, %expected
 %count = load volatile i64, ptr @producer_calls
 %next = add nuw nsw i64 %i, 1
 %producer_ok = icmp eq i64 %count, %next
 %both_ok = and i1 %value_ok, %producer_ok
 br i1 %both_ok, label %ok, label %fail
ok:
 %more = icmp ult i64 %next, 1025
 br i1 %more, label %loop, label %done
done:
 ret i32 0
fail:
 ret i32 1
}
declare void @llvm.dbg.value(metadata, metadata, metadata)
'''+meta.replace('emissionKind: FullDebug)','emissionKind: FullDebug, globals: !32)')+extra
 provider=header+'''define i64 @provider(ptr %p, i64 %x) noinline !dbg !15 !ebpfos.source.value-abi !13 {
 call void @llvm.dbg.value(metadata ptr %p, metadata !40, metadata !DIExpression()), !dbg !42
 call void @llvm.dbg.value(metadata i64 %x, metadata !41, metadata !DIExpression()), !dbg !42
 %null = icmp eq ptr %p, null
 %extra = zext i1 %null to i64
 %result = add i64 %x, %extra
 ret i64 %result
}
declare void @llvm.dbg.value(metadata, metadata, metadata)
'''+meta.replace('spFlags: DISPFlagDefinition, unit: !0)', 'spFlags: DISPFlagDefinition, unit: !0, retainedNodes: !43)')+'''
!40 = !DILocalVariable(name: "p", arg: 1, scope: !15, file: !1, type: !10)
!41 = !DILocalVariable(name: "x", arg: 2, scope: !15, file: !1, type: !5)
!42 = !DILocation(line: 1, column: 1, scope: !15)
!43 = !{!40,!41}
'''
 for name,text in [('caller',caller),('provider',provider)]:
  (a.work/(name+'.ll')).write_text(text);run('assemble-'+name,['llvm-as-18',a.work/(name+'.ll'),'-o',a.work/(name+'.bc')]);run('verify-'+name,['opt-18','-passes=verify',a.work/(name+'.bc'),'-disable-output'])
 run('before-refusal',[a.previous,'--source-closure',a.work/'caller.bc',a.work/'before.bc',a.work/'provider.bc'],False)
 run('after-source-join',[a.tool,'--source-closure',a.work/'caller.bc',a.work/'joined.bc',a.work/'provider.bc'])
 run('verify-after',['opt-18','-passes=verify',a.work/'joined.bc','-disable-output'])
 run('physical-arguments',['opt-18','-mtriple=bpfel','-load-pass-plugin='+str(a.packets.resolve()),'-passes=ebpfos-scalar-arg-packets,verify',a.work/'joined.bc','-o',a.work/'physical.bc'])
 run('bpf-codegen',['llc-18','-mtriple=bpfel','-mcpu=v3','-filetype=obj',a.work/'physical.bc','-o',a.work/'program.o'])
 # Independent native linkage uses the original two source inputs.
 run('native-link',['llvm-link-18',a.work/'caller.bc',a.work/'provider.bc','-o',a.work/'native.bc'])
 (a.work/'main.cpp').write_text('''#include <cstdio>
extern "C" int fixture(void *);extern "C" unsigned long producer_calls;
int main(){int rc=fixture(nullptr);printf("form,records,result,producer_calls,btf_id\\nnative,1025,%d,%lu,0\\n",rc,producer_calls);return rc||producer_calls!=1025;}
''')
 run('native-build',['clang++-18','-static','-O2',a.work/'native.bc',a.work/'main.cpp','-o',a.work/'native'])
 run('loader-build',['clang++-18','-static','-O2','-I'+str(ROOT/'.build/u-rq4-20261019/source/include/uapi'),'-I'+str(ROOT/'.build/u-rq4-20261019/source/tools/include'),'-I'+str(ROOT/'.build/u-rq4-20261019/source/tools/lib'),Path(__file__).with_name('fixture.cpp'),'/workspaces/canonical/u-entry-spans-20261019/libbpf.a','-lelf','-lz','-lzstd','-o',a.work/'compiled'])
 print('fixture assembled, original native linked, product source join accepted, BPF generated')
if __name__=='__main__':main()
