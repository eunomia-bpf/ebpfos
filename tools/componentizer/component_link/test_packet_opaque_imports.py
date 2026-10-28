#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Forward identical opaque declarations without inventing their layout."""
import argparse,ctypes,json,subprocess,tempfile
from pathlib import Path
from tools.componentizer.component_link.test_packet_imports import META


def sources():
 meta=META.replace('TYPES','!5, !22, !10, !5')+'''
!20 = !DICompositeType(tag: DW_TAG_structure_type, name: "opaque", file: !1, line: 1, flags: DIFlagFwdDecl)
!22 = !DIDerivedType(tag: DW_TAG_pointer_type, baseType: !20, size: 64)
'''
 header='target datalayout = "e-m:e-p:64:64-i64:64-i128:128-n32:64-S128"\ntarget triple = "bpf"\n'
 caller=header+'''define i64 @root(ptr %opaque, ptr %payload, i64 %x) {
 %packet = alloca [1 x i64], align 8
 %bits = ptrtoint ptr %payload to i64
 store i64 %bits, ptr %packet, align 8
 %r = call i64 @provider(ptr %opaque, i64 %x, ptr nocapture readonly %packet) #0
 ret i64 %r
}
declare !dbg !14 !ebpfos.source.value-abi !13 !ebpfos.source.transport-abi !13 i64 @provider(ptr, i64, ptr nocapture readonly) #0
attributes #0 = { "ebpfos.scalar-tail"="r0,2;1:i64;" }
'''+meta
 provider=header+'''define i64 @provider(ptr %opaque, ptr %payload, i64 %x) !dbg !15 !ebpfos.source.value-abi !13 !ebpfos.source.transport-abi !13 {
 %missing = icmp eq ptr %opaque, null
 br i1 %missing, label %null, label %live
null:
 %n = xor i64 %x, 34981
 ret i64 %n
live:
 %old = load i64, ptr %payload, align 8
 %next = add i64 %old, 1
 store i64 %next, ptr %payload, align 8
 %r = add i64 %old, %x
 ret i64 %r
}
'''+meta
 return caller,provider


def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--linker',type=Path,required=True);p.add_argument('--previous-linker',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);checks=[]
 with tempfile.TemporaryDirectory(prefix='opaque-packet-') as tmp:
  w=Path(tmp)
  def run(args):
   r=subprocess.run(list(map(str,args)),capture_output=True,text=True)
   assert not r.returncode and 'ignoring invalid debug info' not in r.stderr,(args,r.stdout,r.stderr)
   return r
  def link(name,c,b,accept,tool=None,compiled=True):
   d=w/name;d.mkdir()
   for n,s in [('caller',c),('provider',b)]:
    (d/(n+'.ll')).write_text(s);run(['llvm-as-18',d/(n+'.ll'),'-o',d/(n+'.bc')])
   symbol='zz_provider' if '@zz_provider' in b else 'provider'
   (d/'members').write_text(symbol+'\nroot\n');(d/'units').write_text('function\tunit\n'+symbol+'\t'+str(d/'provider.bc')+'\nroot\t'+str(d/'caller.bc')+'\n')
   args=[(tool or a.linker).resolve(),'--units',d/'units','--members',d/'members','--entry','root','--out',d/'linked.bc','--graph',d/'graph']
   if compiled:args+=['--compiled-units']
   r=subprocess.run(list(map(str,args)),capture_output=True,text=True);assert(not r.returncode)==accept,(name,r.stdout,r.stderr)
   checks.append(dict(case=name,accepted=not r.returncode,diagnostic=(r.stdout+r.stderr).strip()))
   if accept:
    run(['opt-18','-passes=verify',d/'linked.bc','-disable-output']);run(['llvm-diff-18',d/'provider.bc',d/'linked.bc',symbol])
    text=run(['llvm-dis-18',d/'linked.bc','-o','-']).stdout;assert 'inttoptr' not in text and 'ebpfos.scalar-tail' not in text
   return d
  c,b=sources();link('opaque-before',c,b,False,a.previous_linker);positive=link('opaque',c,b,True)
  link('reverse',c.replace('@provider','@zz_provider'),b.replace('@provider','@zz_provider'),True)
  marker='!DICompositeType(tag: DW_TAG_structure_type, name: "opaque", file: !1, line: 1, flags: DIFlagFwdDecl)'
  changes={
   'distinct-opaque':b.replace(marker,'distinct '+marker),
   'other-opaque-name':b.replace('name: "opaque"','name: "other"'),
   'other-header':b.replace('name: "opaque", file: !1','name: "opaque", file: !23')+'\n!23 = !DIFile(filename: "other.h", directory: "/")\n',
   'other-declaration-line':b.replace('name: "opaque", file: !1, line: 1','name: "opaque", file: !1, line: 2'),
   'opaque-to-complete':b.replace(marker,'!DICompositeType(tag: DW_TAG_structure_type, name: "opaque", file: !1, line: 1, size: 64, elements: !8)'),
   'changed-complete-record':b.replace('name: "payload", file: !1, size: 64','name: "payload", file: !1, size: 128'),
   'source-mismatch':b.replace('!12 = !{!5, !22, !10, !5}','!12 = !{!5, !10, !10, !5}'),
   'native-provider':b.replace('"bpf"','"x86_64-pc-linux-gnu"'),
  }
  for name,text in changes.items():link(name,c,text,False)
  for name,text in {
   'missing-source':c.replace(' !ebpfos.source.value-abi !13',''),
   'runtime-address':c+'\n@address = global ptr @provider\n',
   'captured-packet':c.replace(' %r = call',' call void @escape(ptr %packet)\n %r = call')+'\ndeclare void @escape(ptr)\n',
   'volatile-store':c.replace('store i64 %bits','store volatile i64 %bits'),
   'duplicate-store':c.replace(' %r = call',' store i64 %bits, ptr %packet, align 8\n %r = call'),
   'numeric-pointer':c.replace('store i64 %bits','store i64 %x'),
   'nonzero-pointer':c.replace('store i64 %bits','store i64 1'),
   'null-packet':c.replace('ptr nocapture readonly %packet','ptr nocapture readonly null'),
   'native-import':c.replace(') #0\nattributes',') #0 section ".ksyms"\nattributes'),
   'native-caller':c.replace('"bpf"','"x86_64-pc-linux-gnu"'),
  }.items():link(name,text,b,False)
  link('opaque-by-value',c.replace('!5, !22, !10, !5','!5, !20, !10, !5'),b.replace('!5, !22, !10, !5','!5, !20, !10, !5'),False)
  link('ordinary-source-mode',c,b,False,compiled=False)
  # An already identical ordinary interface keeps the existing join behavior;
  # no packet marker remains on that direct call.
  direct=c.replace('i64 %x, ptr nocapture readonly %packet','ptr %payload, i64 %x').replace('i64 @provider(ptr, i64, ptr nocapture readonly) #0','i64 @provider(ptr, ptr, i64)')
  direct='\n'.join(line for line in direct.splitlines() if not line.startswith('attributes #0 ='))+'\n'
  link('opaque-without-packet-adaptation',direct.replace(' #0',''),b,True)
  oracle='''typedef unsigned long word;struct opaque;struct payload{word value;};
word root(struct opaque *p,struct payload *q,word x){if(!p)return x^34981UL;word old=q->value;q->value=old+1;return old+x;}
'''
  (w/'oracle.c').write_text(oracle);run(['clang-18','-O2','-shared','-fPIC',w/'oracle.c','-o',w/'oracle.so']);run(['clang-18','-Wno-override-module','-shared','-fPIC',positive/'linked.bc','-o',positive/'linked.so'])
  functions=[ctypes.CDLL(str(path)).root for path in [w/'oracle.so',positive/'linked.so']]
  for fn in functions:fn.argtypes=[ctypes.c_void_p,ctypes.POINTER(ctypes.c_ulong),ctypes.c_ulong];fn.restype=ctypes.c_ulong
  pairs=0;sentinel=ctypes.c_ulong(9)
  for opaque in [None,ctypes.cast(ctypes.byref(sentinel),ctypes.c_void_p)]:
   for i in range(4096):
    seed=(i*18446744073709551557)&((1<<64)-1);old=i*170000003;x,y=ctypes.c_ulong(old),ctypes.c_ulong(old)
    assert (functions[0](opaque,ctypes.byref(x),seed),x.value)==(functions[1](opaque,ctypes.byref(y),seed),y.value);pairs+=1
  result=dict(controls=len(checks),host_pairs=pairs,checks=checks,kvm=False,failures=0)
  (a.out/'summary.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({k:v for k,v in result.items() if k!='checks'}))
