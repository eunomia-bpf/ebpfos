#!/usr/bin/env python3
"""Check a source C import join, including native return-and-memory pairs."""
import argparse,json,subprocess
from pathlib import Path
from tools.componentizer.component_link.test_packet_imports import META

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for name in ['tool','previous','out']:p.add_argument('--'+name,type=Path,required=True)
 a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 header='target datalayout = "e-m:e-p:64:64-i64:64-i128:128-n32:64-S128"\ntarget triple = "bpf"\n'
 meta=META.replace('TYPES','!5, !10, !5')
 caller=header+'''define i64 @root(ptr %p, i64 %x) {
 %a = call fastcc i64 @provider(ptr %p, i64 %x)
 ret i64 %a
}
declare !dbg !14 !ebpfos.source.value-abi !13 fastcc i64 @provider(ptr, i64)
'''+meta
 provider=header+'''define i64 @provider(ptr %p, i64 %x) !dbg !15 !ebpfos.source.value-abi !13 {
 %old = load i64, ptr %p, align 8
 %sum = add i64 %old, %x
 store i64 %sum, ptr %p, align 8
 %result = xor i64 %sum, %x
 ret i64 %result
}
'''+meta
 records=[]
 def run(argv,accepted=True):
  r=subprocess.run(list(map(str,argv)),capture_output=True,text=True)
  assert(r.returncode==0)==accepted,(argv,r.stdout,r.stderr)
  return r
 def check(label,source,body,accepted,tool=None,normalized=False):
  d=a.out/label;d.mkdir(exist_ok=True)
  for name,text in [('caller',source),('provider',body)]:
   (d/(name+'.ll')).write_text(text);run(['llvm-as-18',d/(name+'.ll'),'-o',d/(name+'.bc')]);run(['opt-18','-passes=verify',d/(name+'.bc'),'-disable-output'])
  r=run([(tool or a.tool).resolve(),d/'caller.bc',d/'joined.bc',d/'provider.bc'],accepted)
  records.append(dict(case=label,accepted=accepted,message=(r.stdout+r.stderr).strip()))
  if accepted:
   run(['opt-18','-passes=verify',d/'joined.bc','-disable-output']);text=run(['llvm-dis-18',d/'joined.bc','-o','-']).stdout
   assert('compiled_c_import'in r.stdout)==normalized
   if normalized:assert'call fastcc'not in text and'declare fastcc'not in text
  return d
 check('previous',caller,provider,False,a.previous)
 d=check('direct',caller,provider,True,normalized=True)
 run(['llvm-link-18',d/'joined.bc',d/'provider.bc','-o',d/'linked.bc'])
 (d/'oracle.c').write_text('''extern unsigned long root(unsigned long *, unsigned long);
int main(void) { for (unsigned long i=0;i<4097;++i) {
 unsigned long value=i*18446744073709551557UL, x=i*170000003UL, expected=value+x;
 if(root(&value,x)!=(expected^x) || value!=expected) return 1;
} return 0; }
''')
 run(['clang-18','-Wno-override-module',d/'linked.bc',d/'oracle.c','-o',d/'native']);run([d/'native'])
 run(['llc-18','-mtriple=bpf','-mcpu=v4','-filetype=obj',d/'linked.bc','-o',d/'program.o'])
 r=run([a.tool.resolve(),d/'joined.bc',d/'twice.bc',d/'provider.bc']);assert'compiled_c_import'not in r.stdout
 check('address-escape',caller+'\n@escaped = global ptr @provider\n',provider,False)
 check('source-field',caller,provider.replace('name: "value"','name: "different"'),False)
 check('source-missing',caller.replace(' !ebpfos.source.value-abi !13',''),provider,False)
 check('source-convention',caller.replace('!DISubroutineType(types:','!DISubroutineType(cc: DW_CC_nocall, types:'),provider.replace('!DISubroutineType(types:','!DISubroutineType(cc: DW_CC_nocall, types:'),False)
 check('musttail',caller.replace('define i64 @root','define fastcc i64 @root').replace('%a = call','%a = musttail call'),provider,False)
 check('bundled',caller.replace('i64 %x)\n','i64 %x) [ "deopt"(i32 0) ]\n'),provider,False)
 check('site-extension',caller.replace('ptr %p, i64 %x)','ptr %p, i64 zeroext %x)'),provider,False)
 check('provider-extension',caller,provider.replace('ptr %p, i64 %x)','ptr %p, i64 zeroext %x)'),False)
 check('native-boundary',caller.replace('@provider(ptr, i64)','@provider(ptr, i64) section ".ksyms"'),provider,True)
 check('same-fast',caller,provider.replace('define i64 @provider','define fastcc i64 @provider'),True)
 (a.out/'summary.json').write_text(json.dumps(dict(controls=records,host_return_and_memory_pairs=4097,stock_BPF_codegen=True,idempotent_conversion=True,new_timing_samples=0),indent=2))
 print(json.dumps(dict(controls=len(records),host_return_and_memory_pairs=4097)))
