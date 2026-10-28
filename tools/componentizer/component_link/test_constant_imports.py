#!/usr/bin/env python3
"""Check constant-specialized C exports without changing source arguments."""
import argparse,json,subprocess
from pathlib import Path
from tools.componentizer.component_link.test_packet_imports import META

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for name in ['tool','previous','export-abi','out']:p.add_argument('--'+name,type=Path,required=True)
 a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);records=[]
 header='target datalayout = "e-m:e-p:64:64-i64:64-i128:128-n32:64-S128"\ntarget triple = "bpf"\n'
 meta=META.replace('TYPES','!5, !10, !5').replace('!DISubroutineType(types: !12)','!DISubroutineType(cc: DW_CC_nocall, types: !12)')+'''
!16 = !DISubroutineType(cc: DW_CC_nocall, types: !17)
!17 = !{!5, !10, !5, !6}
!18 = !{!16}
!20 = !{!16, !21}
!21 = !{!22, !23, !24}
!22 = !{i32 0, i32 0}
!23 = !{i32 0, i32 1}
!24 = !{i32 1, i32 17}
'''
 caller=header+'''define i64 @root(ptr %p, i64 %x) {
 %a = call fastcc i64 @provider(ptr %p, i64 %x)
 ret i64 %a
}
declare !dbg !14 !ebpfos.source.value-abi !18 !ebpfos.native.constant-formals !20 fastcc i64 @provider(ptr, i64)
'''+meta
 provider=header+'''define internal fastcc i64 @provider(ptr %p, i64 %x) !dbg !15 !ebpfos.source.value-abi !18 !ebpfos.native.constant-formals !20 {
 %old = load i64, ptr %p, align 8
 %sum = add i64 %old, %x
 %changed = add i64 %sum, 17
 store i64 %changed, ptr %p, align 8
 %result = xor i64 %changed, %x
 ret i64 %result
}
'''+meta
 def run(cmd,accepted=True):
  r=subprocess.run(list(map(str,cmd)),capture_output=True,text=True)
  assert(r.returncode==0)==accepted,(cmd,r.stdout,r.stderr)
  return r
 def check(name,source=caller,body=provider,accepted=False,tool=None):
  d=a.out/name;d.mkdir(exist_ok=True)
  for label,text in [('caller',source),('provider',body)]:
   (d/(label+'.ll')).write_text(text);run(['llvm-as-18',d/(label+'.ll'),'-o',d/(label+'.bc')]);run(['opt-18','-passes=verify',d/(label+'.bc'),'-disable-output'])
  (d/'members').write_text('provider\n')
  run([a.export_abi.resolve(),d/'provider.bc',d/'export.bc','--inline-entry',d/'members'])
  r=run([(tool or a.tool).resolve(),d/'caller.bc',d/'joined.bc',d/'export.bc'],accepted)
  records.append(dict(case=name,accepted=accepted,message=(r.stdout+r.stderr).strip()))
  if accepted:
   run(['llvm-link-18',d/'joined.bc',d/'export.bc','-o',d/'linked.bc']);run(['opt-18','-passes=verify',d/'linked.bc','-disable-output'])
  return d
 check('previous',tool=a.previous)
 d=check('same-constant',accepted=True)
 (d/'oracle.c').write_text('''extern unsigned long root(unsigned long *, unsigned long);
int main(void) { for(unsigned long i=0;i<4097;++i) {
 unsigned long value=i*18446744073709551557UL,x=i*170000003UL,expected=value+x+17;
 if(root(&value,x)!=(expected^x)||value!=expected)return 1;
}return 0;}
''')
 run(['clang-18','-Wno-override-module',d/'linked.bc',d/'oracle.c','-o',d/'native']);run([d/'native'])
 run(['llc-18','-mtriple=bpf','-mcpu=v4','-filetype=obj',d/'linked.bc','-o',d/'program.o'])
 r=run([a.tool.resolve(),d/'joined.bc',d/'twice.bc',d/'export.bc']);assert'compiled_c_import'not in r.stdout
 check('different-constant',body=provider.replace('i32 1, i32 17','i32 1, i32 19'))
 check('missing-caller-map',source=caller.replace(' !ebpfos.native.constant-formals !20',''))
 check('missing-provider-map',body=provider.replace(' !ebpfos.native.constant-formals !20',''))
 check('duplicate-argument',source=caller.replace('!23 = !{i32 0, i32 1}','!23 = !{i32 0, i32 0}'))
 check('out-of-range',source=caller.replace('!23 = !{i32 0, i32 1}','!23 = !{i32 0, i32 2}'))
 check('constant-width',source=caller.replace('i32 1, i32 17','i32 1, i64 17'))
 check('unknown-kind',source=caller.replace('i32 1, i32 17','i32 2, i32 17'))
 check('source-field',body=provider.replace('name: "value"','name: "different"'))
 check('source-record',source=caller.replace('!18 = !{!16}','!18 = !{!11}'))
 check('address-escape',source=caller+'\n@escape = global ptr @provider\n')
 check('call-extension',source=caller.replace('ptr %p, i64 %x)','ptr %p, i64 zeroext %x)'))
 check('musttail',source=caller.replace('define i64 @root','define fastcc i64 @root').replace('%a = call','%a = musttail call'))
 check('bundled',source=caller.replace('i64 %x)\n','i64 %x) [ "deopt"(i32 0) ]\n'))
 null_caller=caller.replace('!5, !10, !5, !6','!5, !10, !5, !10').replace('i32 1, i32 17','i32 1, ptr null')
 null_provider=provider.replace('!5, !10, !5, !6','!5, !10, !5, !10').replace('i32 1, i32 17','i32 1, ptr null')
 check('same-null',source=null_caller,body=null_provider,accepted=True)
 check('global-constant',source=null_caller.replace('ptr null','ptr @buffer')+'\n@buffer = external global i64\n',body=null_provider.replace('ptr null','ptr @buffer')+'\n@buffer = global i64 0\n')
 (a.out/'summary.json').write_text(json.dumps(dict(controls=records,host_return_and_memory_pairs=4097,stock_BPF_codegen=True,idempotent=True),indent=2))
 print(json.dumps(dict(controls=len(records),host_return_and_memory_pairs=4097)))
