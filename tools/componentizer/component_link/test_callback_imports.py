#!/usr/bin/env python3
"""Class controls: restore erased, unobserved pointer formals for callbacks."""
import argparse,hashlib,json,subprocess
from pathlib import Path

META='''
!llvm.module.flags = !{!0, !1}
!llvm.dbg.cu = !{!2}
!0 = !{i32 2, !"Dwarf Version", i32 4}
!1 = !{i32 2, !"Debug Info Version", i32 3}
!2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "callback ABI control", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug)
!3 = !DIFile(filename: "callback.c", directory: "/")
!4 = !DIBasicType(name: "unsigned long", size: 64, encoding: DW_ATE_unsigned)
!5 = !DIBasicType(name: "unsigned int", size: 32, encoding: DW_ATE_unsigned)
!6 = !DIBasicType(name: "__ebpfos_unused_argument", size: 64, encoding: DW_ATE_unsigned)
!7 = !DICompositeType(tag: DW_TAG_structure_type, name: "record", file: !3, size: 64, elements: !8)
!8 = !{!9}
!9 = !DIDerivedType(tag: DW_TAG_member, name: "value", baseType: !4, size: 64)
!10 = !DIDerivedType(tag: DW_TAG_pointer_type, baseType: !7, size: 64)
!11 = !DISubroutineType(types: !12)
!12 = !{!4, SOURCE_TYPES}
!13 = !{!11}
!14 = !DISubprogram(name: "provider", scope: !3, file: !3, line: 1, type: !11, flags: DIFlagPrototyped, spFlags: 0)
!15 = distinct !DISubprogram(name: "provider", scope: !3, file: !3, line: 1, type: !16, flags: DIFlagPrototyped, spFlags: DISPFlagDefinition | DISPFlagOptimized, unit: !2)
!16 = !DISubroutineType(types: !17)
!17 = !{!4, PHYSICAL_TYPES}
!18 = !DILocation(line: 2, column: 1, scope: !15)
'''

def case(count,pointers,width=64,mode='forward'):
 types=['ptr' if i in pointers else 'i'+str(width) for i in range(count)]
 source=', '.join('!10' if t=='ptr' else '!4' if width==64 else '!5' for t in types)
 physical=', '.join('!6' if t=='ptr' else '!4' if width==64 else '!5' for t in types)
 meta=META.replace('SOURCE_TYPES',source).replace('PHYSICAL_TYPES',physical)
 header='source_filename = "callback.c"\ntarget datalayout = "e-m:e-p:64:64-i64:64-i128:128-n32:64-S128"\ntarget triple = "bpf"\n'
 declaration='declare !dbg !14 !ebpfos.source.value-abi !13 i64 @provider('+', '.join(types)+')\n'
 pointer='@provider';prefix='';body=''
 if mode=='table':prefix='@callbacks = constant [1 x ptr] [ptr @provider]\n';body=' %callback = load ptr, ptr @callbacks\n';pointer='%callback'
 if mode=='store':body=' %slot = alloca ptr\n store ptr @provider, ptr %slot\n %callback = load ptr, ptr %slot\n';pointer='%callback'
 if mode=='returned':prefix='define ptr @get_callback() { ret ptr @provider }\n';body=' %callback = call ptr @get_callback()\n';pointer='%callback'
 caller=header+prefix+'define i64 @root(ptr %p, i64 %x) {\n'+body+' %r = call i64 @invoke(ptr '+pointer+', ptr %p, i64 %x)\n ret i64 %r\n}\n'+declaration+'declare i64 @invoke(ptr, ptr, i64)\n'+meta
 parameters=', '.join(('i64' if t=='ptr' else t)+' %a'+str(i) for i,t in enumerate(types))
 lines=[' %sum0 = add i64 17, 0, !dbg !18'];j=0
 for i,t in enumerate(types):
  if t=='ptr':continue
  arg='%a'+str(i)
  if width<64:lines+=[' %wide'+str(i)+' = zext '+t+' '+arg+' to i64, !dbg !18'];arg='%wide'+str(i)
  lines+=[' %sum'+str(j+1)+' = add i64 %sum'+str(j)+', '+arg+', !dbg !18'];j+=1
 lines+=[' ret i64 %sum'+str(j)+', !dbg !18']
 provider=header+'define i64 @provider('+parameters+') !dbg !15 !ebpfos.source.value-abi !13 {\n'+'\n'.join(lines)+'\n}\n'+meta
 original=provider
 for i in pointers:original=original.replace('i64 %a'+str(i), 'ptr %a'+str(i))
 original=original.replace('!17 = !{!4, '+physical+'}', '!17 = !{!4, '+source+'}')
 ctypes=['void *' if t=='ptr' else 'unsigned long' if width==64 else 'unsigned int' for t in types]
 args=['p' if t=='ptr' else '(('+ctypes[i]+')(x ^ '+str(i+1)+'UL))' for i,t in enumerate(types)]
 shim='unsigned long invoke(void *f, void *p, unsigned long x) { return ((unsigned long (*)('+', '.join(ctypes)+'))f)('+', '.join(args)+'); }\n'
 return caller,provider,original,shim

def packet_case(registers,width=64):
 caller,provider,original,_=case(4,{0,2},width)
 scalar='!4' if width==64 else '!5';word='i'+str(width)
 header='!12 = !{!4, !10, '+scalar+', !10, '+scalar+'}'
 source=['!4']*6
 for physical,logical in enumerate(registers):source[logical]='!10' if physical in {0,2} else scalar
 descriptor='r'+''.join(str(i)+',' for i in registers)+';'+''.join(str(i)+':i64;' for i in range(6) if i not in registers)
 extra='\n!20 = !DIDerivedType(tag: DW_TAG_pointer_type, baseType: null, size: 64)\n!21 = !DISubroutineType(types: !22)\n!22 = !{!4, !10, '+scalar+', !10, '+scalar+', !20}\n'
 def transform(text):
  text=text.replace(header,'!12 = !{!4, '+', '.join(source)+'}')
  for pointer in ['!6','!10']:
   old='!17 = !{!4, '+pointer+', '+scalar+', '+pointer+', '+scalar+'}'
   text=text.replace(old,old[:-1]+', !20}')
  text=text.replace(' !ebpfos.source.value-abi !13',' !ebpfos.source.value-abi !13 !ebpfos.source.transport-abi !13')
  text=text.replace(word+' %a3)',word+' %a3, ptr %tail) "ebpfos.scalar-tail"="'+descriptor+'"')
  text=text.replace(' %sum0 =', ' %tailvalue = load volatile i64, ptr %tail\n %sum0 =')
  text=text.replace('ret i64 %sum2', ' %result = add i64 %sum2, %tailvalue\n ret i64 %result')
  return text+extra
 provider=transform(provider);original=transform(original)
 caller=transform(caller).replace('type: !11, flags: DIFlagPrototyped, spFlags: 0)', 'type: !21, flags: DIFlagPrototyped, spFlags: 0)')
 caller=caller.replace('i64 @provider(ptr, '+word+', ptr, '+word+')', 'i64 @provider(ptr, '+word+', ptr, '+word+', ptr) "ebpfos.scalar-tail"="'+descriptor+'"')
 ctype='unsigned long'if width==64 else'unsigned int'
 shim='unsigned long invoke(void *f, void *p, unsigned long x) { unsigned long tail[2]={x^73UL, x}; return ((unsigned long (*)(void *,'+ctype+',void *,'+ctype+',void *))f)(p,x^2UL,p,x^4UL,tail); }\n'
 return caller,provider,original,shim

def main():
 p=argparse.ArgumentParser();p.add_argument('--linker',type=Path,required=True);p.add_argument('--previous-linker',type=Path);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);checks=[];pairs=0;composition_cases=0
 def run(argv):return subprocess.run(list(map(str,argv)),capture_output=True,text=True)
 def checked(argv):
  q=run(argv);assert q.returncode==0,(argv,q.stdout,q.stderr);return q
 def link(name,caller,provider,accept,tool=None,callee='provider',extra=None):
  d=a.out/name;d.mkdir();(d/'caller.ll').write_text(caller);(d/'provider.ll').write_text(provider)
  checked(['llvm-as-18',d/'caller.ll','-o',d/'caller.bc']);checked(['llvm-as-18',d/'provider.ll','-o',d/'provider.bc'])
  units={'root':d/'caller.bc',callee:d/'provider.bc'}
  for symbol,text in (extra or {}).items():
   (d/(symbol+'.ll')).write_text(text);checked(['llvm-as-18',d/(symbol+'.ll'),'-o',d/(symbol+'.bc')]);units[symbol]=d/(symbol+'.bc')
  (d/'members').write_text('\n'.join(units)+'\n');(d/'units.tsv').write_text('function\tunit\n'+''.join(n+'\t'+str(path.resolve())+'\n' for n,path in units.items()))
  argv=[tool or a.linker,'--compiled-units','--units',d/'units.tsv','--members',d/'members','--entry','root','--out',d/'joined.bc','--graph',d/'graph.tsv']
  q=run(argv);assert (q.returncode==0)==accept,(name,q.stdout,q.stderr)
  checks.append(dict(case=name,accepted=accept,diagnostic=(q.stdout+q.stderr).strip()));(d/'receipt.json').write_text(json.dumps(dict(argv=list(map(str,argv)),rc=q.returncode,stdout=q.stdout,stderr=q.stderr),indent=2)+'\n');return d
 driver='''#include <stdio.h>
#include <stdint.h>
extern unsigned long root(void *, unsigned long);
int main(void) { unsigned long p=0; for(unsigned long i=0;i<257;i++) {
 unsigned long x=(i*0x9e3779b97f4a7c15UL)^(i<<31); unsigned long r=root(i&1?&p:0,x);
 printf("%lu:%lu:%lu\\n",i,r,p); } return 0; }
'''
 shapes=[(n,{i},width,'forward') for width in [32,64] for n in range(1,6) for i in range(n)]
 shapes += [(4,{0,2},64,m) for m in ['forward','table','store','returned']]
 for number,(n,indices,width,mode) in enumerate(shapes):
  caller,provider,original,shim=case(n,indices,width,mode);d=link('positive-'+str(number),caller,provider,True)
  checked(['opt-18','-passes=verify',d/'joined.bc','-disable-output']);checked(['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',d/'joined.bc','-o',d/'joined.o'])
  # Full actual provider instructions, including all operations and calls, agree.
  checked(['llvm-diff-18',d/'provider.bc',d/'joined.bc','provider'])
  text=checked(['llvm-dis-18',d/'joined.bc','-o','-']).stdout
  assert 'inttoptr' not in text and 'ptrtoint' not in text
  definition=next(x for x in text.splitlines() if x.startswith('define ') and '@provider(' in x)
  assert definition.count('ptr')==len(indices),definition
  (d/'original.ll').write_text(original);(d/'driver.c').write_text(driver);(d/'shim.c').write_text(shim)
  checked(['llvm-as-18',d/'original.ll','-o',d/'original.bc']);checked(['llvm-link-18',d/'caller.bc',d/'original.bc','-o',d/'reference.bc'])
  outputs=[]
  for arm in ['reference','joined']:
   checked(['clang-18','-Wno-override-module','-O2','-target','x86_64-linux-gnu',d/(arm+'.bc'),d/'driver.c',d/'shim.c','-o',d/arm]);outputs.append(checked([d/arm]).stdout)
  assert outputs[0]==outputs[1],number;pairs+=257
  (d/'host.json').write_text(json.dumps(dict(pairs=257,equal=True,sha256=hashlib.sha256(outputs[0].encode()).hexdigest()))+'\n')
 for number,registers in enumerate([(0,1,2,3),(4,1,0,5)]):
  caller,provider,original,shim=packet_case(registers);d=link('packet-'+str(number),caller,provider,True)
  checked(['opt-18','-passes=verify',d/'joined.bc','-disable-output']);checked(['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',d/'joined.bc','-o',d/'joined.o'])
  checked(['llvm-diff-18',d/'provider.bc',d/'joined.bc','provider'])
  text=checked(['llvm-dis-18',d/'joined.bc','-o','-']).stdout
  assert 'inttoptr' not in text and 'ptrtoint' not in text and 'load volatile i64' in text
  (d/'original.ll').write_text(original);(d/'driver.c').write_text(driver);(d/'shim.c').write_text(shim)
  checked(['llvm-as-18',d/'original.ll','-o',d/'original.bc']);checked(['llvm-link-18',d/'caller.bc',d/'original.bc','-o',d/'reference.bc'])
  outputs=[]
  for arm in ['reference','joined']:
   checked(['clang-18','-Wno-override-module','-O2','-target','x86_64-linux-gnu',d/(arm+'.bc'),d/'driver.c',d/'shim.c','-o',d/arm]);outputs.append(checked([d/arm]).stdout)
  assert outputs[0]==outputs[1];pairs+=257
  (d/'host.json').write_text(json.dumps(dict(pairs=257,equal=True,sha256=hashlib.sha256(outputs[0].encode()).hexdigest()))+'\n')
  link('packet-observed-'+str(number),caller,provider.replace(' %sum0 =',' %observed = icmp eq i64 %a0, 0\n %sum0 ='),False)
  link('packet-no-transport-'+str(number),caller,provider.replace(' !ebpfos.source.transport-abi !13',''),False)
  link('packet-invalid-layout-'+str(number),caller,provider.replace('r'+str(registers[0])+',','r99,'),False)
  link('packet-both-invalid-layout-'+str(number),caller.replace('r'+str(registers[0])+',','r99,'),provider.replace('r'+str(registers[0])+',','r99,'),False)
  link('packet-unproved-word-'+str(number),caller,provider.replace('__ebpfos_unused_argument','unproved_word'),False)
  scalar='define i64 @zz_scalar(ptr %tail) { %v = call i64 @provider(i64 73, i64 5, i64 97, i64 9, ptr %tail)\n ret i64 %v }\n'
  declaration=next(x for x in provider.splitlines() if x.startswith('define i64 @provider')).replace('define ', 'declare ',1).replace(' !dbg !15',' !dbg !24').removesuffix(' {')
  signature,metadata=declaration.split(' !dbg ',1);declaration=signature.replace('declare i64','declare !dbg '+metadata+' i64')
  scalar=provider[:provider.index('define i64 @provider')]+scalar+declaration+'\n'+provider[provider.index('!llvm.module.flags'):]+ '\n!24 = !DISubprogram(name: "provider", scope: !3, file: !3, line: 1, type: !16, flags: DIFlagPrototyped, spFlags: 0)\n'
  d=link('packet-later-scalar-import-'+str(number),caller,provider,True,extra={'zz_scalar':scalar})
  checked(['opt-18','-passes=verify',d/'joined.bc','-disable-output']);checked(['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',d/'joined.bc','-o',d/'joined.o'])
  if a.previous_linker:link('packet-previous-refusal-'+str(number),caller,provider,False,a.previous_linker)
 caller,provider,original,_=case(2,{0})
 # Force both lexical unit-load orders without changing the call shape.
 link('caller-first',caller.replace('@provider','@zz_provider'),provider.replace('@provider','@zz_provider'),True,callee='zz_provider')
 link('existing-bound-scalar-call',caller,provider+'\ndefine i64 @old_user() { %v = call i64 @provider(i64 73, i64 9)\n ret i64 %v }\n',True)
 link('old-musttail-call',caller,provider+'\ndefine i64 @old_user(i64 %a, i64 %b) { %v = musttail call i64 @provider(i64 %a, i64 %b)\n ret i64 %v }\n',False)
 link('old-call-bundle',caller,provider+'\ndefine i64 @old_user() { %v = call i64 @provider(i64 73, i64 9) [ "deopt"(i32 0) ]\n ret i64 %v }\n',False)
 annotated=provider.replace('unit: !2)', 'unit: !2, retainedNodes: !20)')+'\n!20 = !{!21}\n!21 = !DILocalVariable(name: "address_bits0", arg: 1, scope: !15, file: !3, line: 1, type: !6, align: 64, annotations: !22)\n!22 = !{!23}\n!23 = !{!"btf_decl_tag", !"arg:untrusted"}\n'
 d=link('provider-annotations-retained',caller,annotated,True)
 text=checked(['llvm-dis-18',d/'joined.bc','-o','-']).stdout
 variable=next(x for x in text.splitlines() if 'DILocalVariable(name: "address_bits0"' in x)
 assert 'annotations:' in variable and 'align: 64' in variable and '!"arg:untrusted"' in text
 # Callback, pointer call, erased scalar call and real provider in four orders.
 # This catches both declaration/declaration joins and later bound-call rewrites.
 for number,(target,pointer,callback,scalar) in enumerate([
  ('aa_target','ab_pointer','ac_callback','ad_scalar'),
  ('zz_target','ab_pointer','ac_callback','aa_scalar'),
  ('ac_target','aa_pointer','zz_callback','ab_scalar'),
  ('zz_target','ab_pointer','aa_callback','ac_scalar'),
 ]):
  d=a.out/('composition-'+str(number));d.mkdir()
  cb=caller.replace('@provider','@'+target).replace('@root','@'+callback)
  pr=provider.replace('@provider','@'+target)
  md=provider[provider.index('!llvm.module.flags'):]
  scalar_unit='target triple = "bpf"\ntarget datalayout = "e-m:e-p:64:64-i64:64-i128:128-n32:64-S128"\ndefine i64 @'+scalar+'(i64 %word, i64 %x) {\n %produced = call i64 @produce(i64 %word)\n %r = call i64 @'+target+'(i64 %produced, i64 %x)\n ret i64 %r\n}\ndeclare i64 @produce(i64)\ndeclare !dbg !19 !ebpfos.source.value-abi !13 i64 @'+target+'(i64, i64)\n'+md+'\n!19 = !DISubprogram(name: "provider", scope: !3, file: !3, line: 1, type: !16, flags: DIFlagPrototyped, spFlags: 0)\n'
  pointer_unit=caller.replace('define i64 @root(ptr %p, i64 %x)', 'define i64 @'+pointer+'(ptr %p, i64 %x)').replace(' %r = call i64 @invoke(ptr @provider, ptr %p, i64 %x)', ' %produced = call ptr @pointer_producer(ptr %p)\n %r = call i64 @provider(ptr %produced, i64 %x)').replace('declare i64 @invoke(ptr, ptr, i64)', 'declare ptr @pointer_producer(ptr)').replace('@provider','@'+target)
  units={target:pr,callback:cb,scalar:scalar_unit,pointer:pointer_unit}
  for name,text in units.items():
   (d/(name+'.ll')).write_text(text);checked(['llvm-as-18',d/(name+'.ll'),'-o',d/(name+'.bc')])
  (d/'members').write_text('\n'.join(units)+'\n');(d/'units.tsv').write_text('function\tunit\n'+''.join(n+'\t'+str((d/(n+'.bc')).resolve())+'\n' for n in units))
  argv=[a.linker,'--compiled-units','--units',d/'units.tsv','--members',d/'members','--entry',callback,'--out',d/'joined.bc','--graph',d/'graph.tsv'];q=checked(argv)
  checks.append(dict(case='composition-'+str(number),accepted=True,diagnostic=q.stdout.strip()))
  (d/'receipt.json').write_text(json.dumps(dict(argv=list(map(str,argv)),stdout=q.stdout,stderr=q.stderr,rc=q.returncode))+'\n')
  checked(['opt-18','-passes=verify',d/'joined.bc','-disable-output']);checked(['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',d/'joined.bc','-o',d/'joined.o']);checked(['llvm-diff-18',d/(target+'.bc'),d/'joined.bc',target])
  (d/'shim.c').write_text(case(2,{0})[3]+'\nunsigned produced_count; unsigned long produce(unsigned long x) { ++produced_count;return x; } void *pointer_producer(void *p) { ++produced_count;return p; }\n')
  c='extern unsigned long CALLBACK(void *,unsigned long), POINTER(void *,unsigned long), SCALAR(unsigned long,unsigned long);extern unsigned produced_count;int main(void){unsigned long p=0;for(unsigned long i=0;i<257;i++){produced_count=0;unsigned long x=i*0x9e3779b97f4a7c15UL;if(CALLBACK(&p,x)!=17+(x^2UL) || POINTER(&p,x)!=17+x || SCALAR(~i,x)!=17+x || produced_count!=2 || p)return 1;}return 0;}'
  (d/'driver.c').write_text(c.replace('CALLBACK',callback).replace('POINTER',pointer).replace('SCALAR',scalar))
  checked(['clang-18','-Wno-override-module','-O2','-target','x86_64-linux-gnu',d/'joined.bc',d/'driver.c',d/'shim.c','-o',d/'host']);checked([d/'host']);composition_cases+=257
 negatives={
  'observed-word':provider.replace('ret i64 %sum1','ret i64 %a0'),
  'word-compared':provider.replace(' %sum0 =',' %observed = icmp eq i64 %a0, 0\n %sum0 ='),
  'word-encoded':provider.replace(' %sum0 =',' %observed = inttoptr i64 %a0 to ptr\n %sum0 ='),
  'source-layout':provider.replace('name: "record", file: !3, size: 64','name: "record", file: !3, size: 128'),
  'missing-source':provider.replace(' !ebpfos.source.value-abi !13',''),
  'unproved-physical-map':provider.replace('__ebpfos_unused_argument','unproved_word'),
  'provider-runtime-address':provider+'\n@old_address = global ptr @provider\n',
  'native-provider':provider.replace(' !dbg !15',' section ".ksyms" !dbg !15',1),
  'register-result':provider.replace('define i64 @provider','define zeroext i64 @provider'),
  'source-count':provider.replace('!12 = !{!4, !10, !4}','!12 = !{!4, !10}'),
  'source-scalar':provider.replace('!12 = !{!4, !10, !4}','!12 = !{!4, !4, !4}'),
 }
 for name,other in negatives.items():link(name,caller,other,False)
 for name,other in {
  'byref-slot':caller.replace('i64 @provider(ptr, i64)','i64 @provider(ptr byref(i64), i64)'),
  'native-import':caller.replace('i64 @provider(ptr, i64)','i64 @provider(ptr, i64) section ".ksyms"'),
  'result-domain':caller.replace('i64 @provider(ptr, i64)','i64 @provider(ptr, i64) "ebpfos.integer.result"="offset"'),
  'address-space':caller.replace('i64 @provider(ptr, i64)','i64 @provider(ptr addrspace(1), i64)'),
 }.items():
  # Address-space changes require matching actual call uses; these are data-only.
  link(name,other,provider,False)
 summary=dict(controls=len(checks),positive_shapes=len(shapes),host_pairs=pairs,composition_cases=composition_cases,checks=checks,kvm=False,admissions='unmeasured')
 (a.out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps({k:v for k,v in summary.items() if k!='checks'}))
if __name__=='__main__':main()
