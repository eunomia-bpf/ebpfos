#!/usr/bin/env python3
"""One-way narrow-input ABI reconciliation; native host differential only."""
import argparse,hashlib,json,subprocess,tempfile
from pathlib import Path

META='''
!llvm.dbg.cu = !{!0}
!llvm.module.flags = !{!3, !4}
!0 = distinct !DICompileUnit(language: DW_LANG_C99, file: !1, producer: "argument-extension-control", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug)
!1 = !DIFile(filename: "extensions.c", directory: "/")
!3 = !{i32 2, !"Dwarf Version", i32 4}
!4 = !{i32 2, !"Debug Info Version", i32 3}
!5 = !DIBasicType(name: "long unsigned int", size: 64, encoding: DW_ATE_unsigned)
!6 = !DIBasicType(name: "value", size: WIDTH, encoding: ENCODING)
!7 = !DICompositeType(tag: DW_TAG_structure_type, name: "payload", file: !1, size: 64, elements: !8)
!8 = !{!9}
!9 = !DIDerivedType(tag: DW_TAG_member, name: "value", scope: !7, file: !1, baseType: !5, size: 64)
!10 = !DIDerivedType(tag: DW_TAG_pointer_type, baseType: !7, size: 64)
!11 = !DISubroutineType(types: !12)
!12 = !{!5, !10, !6}
!13 = !{!11}
!14 = !DISubprogram(name: "provider", scope: !1, file: !1, type: !11, flags: DIFlagPrototyped, spFlags: 0)
!15 = distinct !DISubprogram(name: "provider", scope: !1, file: !1, type: !11, flags: DIFlagPrototyped, spFlags: DISPFlagDefinition, unit: !0)
'''
def source(width,extension):
 meta=META.replace('WIDTH',str(width)).replace('ENCODING','DW_ATE_signed' if extension=='signext' else 'DW_ATE_unsigned')
 header='target datalayout = "e-m:e-p:64:64-i64:64-i128:128-n32:64-S128"\ntarget triple = "bpf"\n'
 ty='i'+str(width)
 caller=header+'''define i64 @root(ptr %p, i64 %raw) {
 %narrow = trunc i64 %raw to TYPE
 %result = call i64 @provider(ptr %p, TYPE EXT %narrow)
 ret i64 %result
}
declare !dbg !14 !ebpfos.source.value-abi !13 i64 @provider(ptr, TYPE EXT)
'''.replace('TYPE',ty).replace('EXT',extension)+meta
 provider=header+'''define i64 @provider(ptr %p, TYPE %value) !dbg !15 !ebpfos.source.value-abi !13 {
 %wide = OP TYPE %value to i64
 %loaded = load i64, ptr %p, align 8
 %changed = add i64 %loaded, 1
 store i64 %changed, ptr %p, align 8
 %result = add i64 %loaded, %wide
 ret i64 %result
}
'''.replace('TYPE',ty).replace('OP','sext' if extension=='signext' else 'zext')+meta
 return caller,provider

def main():
 p=argparse.ArgumentParser();p.add_argument('--linker',type=Path,required=True);p.add_argument('--previous-linker',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);checks=[];pairs=0
 with tempfile.TemporaryDirectory(prefix='compiled-extensions-') as tmp:
  w=Path(tmp)
  def run(argv):
   r=subprocess.run(list(map(str,argv)),capture_output=True,text=True);assert r.returncode==0,(argv,r.stdout,r.stderr);return r
  def link(name,caller,provider,accept,tool=None,compiled=True):
   d=w/name;d.mkdir()
   for symbol,text in [('caller',caller),('provider',provider)]:
    (d/(symbol+'.ll')).write_text(text);run(['llvm-as-18',d/(symbol+'.ll'),'-o',d/(symbol+'.bc')])
   symbol='zz_provider' if '@zz_provider' in provider else 'provider'
   (d/'members').write_text(symbol+'\nroot\n');(d/'units.tsv').write_text('function\tunit\n'+symbol+'\t'+str(d/'provider.bc')+'\nroot\t'+str(d/'caller.bc')+'\n')
   argv=[(tool or a.linker).resolve(),'--units',d/'units.tsv','--members',d/'members','--entry','root','--out',d/'linked.bc','--graph',d/'graph.tsv']
   if compiled:argv+=['--compiled-units']
   r=subprocess.run(list(map(str,argv)),capture_output=True,text=True);assert (r.returncode==0)==accept,(name,r.stdout,r.stderr)
   checks.append(dict(case=name,accepted=not r.returncode,diagnostic=(r.stdout+r.stderr).strip()))
   if accept:run(['opt-18','-passes=verify',d/'linked.bc','-disable-output'])
   return d
  for width in [1,8,16,32,63]:
   for extension in ['zeroext','signext']:
    caller,provider=source(width,extension);name=str(width)+'-'+extension
    link(name+'-previous',caller,provider,False,a.previous_linker)
    d=link(name,caller,provider,True)
    text=run(['llvm-dis-18',d/'linked.bc','-o','-']).stdout
    definition=next(x for x in text.splitlines() if x.startswith('define ') and '@provider(' in x)
    assert 'zeroext' not in definition and 'signext' not in definition
    assert 'call i64 @provider(ptr %p, i'+str(width)+' '+extension+' %narrow)' in text
    # The actual provider body remains unchanged; its BPF entry normalization
    # cannot be replaced by a caller-only promise at the reconstructed join.
    run(['llvm-diff-18',d/'provider.bc',d/'linked.bc','provider'])
    for variant in ['provider','linked']:
     run(['llc-18','-mcpu=v3','-filetype=asm',d/(variant+'.bc'),'-o',d/(variant+'.s')])
    def body(name):
     assembly=(d/(name+'.s')).read_text();return assembly.split('provider:',1)[1].split('.Lfunc_end',1)[0]
    assert body('provider')==body('linked'),(name,'BPF provider changed')
    checks[-1].update(provider_bpf_sha256=hashlib.sha256(body('provider').encode()).hexdigest(),
                     linked_bpf_sha256=hashlib.sha256(body('linked').encode()).hexdigest(),provider_body_equal=True)
    artifacts=a.out/name;artifacts.mkdir(exist_ok=True)
    for artifact in ['caller.ll','provider.ll','provider.s','linked.s']:
     (artifacts/artifact).write_bytes((d/artifact).read_bytes())
    mask=(1<<width)-1;sign=(1<<(width-1)) if extension=='signext' else 0
    harness='''extern unsigned long root(unsigned long *, unsigned long);
int main(void) { for(unsigned long i=0;i<1025;++i) { unsigned long raw=i*18446744073709551557UL,old=i*170000003UL,value=old; unsigned long bits=raw&MASKUL; unsigned long expected=(bits^SIGNUL)-SIGNUL; if(root(&value,raw)!=old+expected || value!=old+1) return 1; } return 0; }
'''.replace('MASK',str(mask)).replace('SIGN',str(sign))
    (d/'oracle.c').write_text(harness);(artifacts/'oracle.c').write_text(harness);run(['clang-18','-Wno-override-module',d/'linked.bc',d/'oracle.c','-o',d/'native']);run([d/'native']);pairs+=1025
  caller,provider=source(8,'zeroext')
  link('reverse-unit-order',caller.replace('@provider','@zz_provider'),provider.replace('@provider','@zz_provider'),True)
  # Runtime code addresses keep their exact function identity and source graph;
  # dropping an input precondition does not change their value or users.
  escaped=caller.replace(' ret i64 %result',' call void @observe(ptr @provider)\n ret i64 %result')+'\ndeclare void @observe(ptr)\n'
  d=link('typed-code-address-retained',escaped,provider,True)
  assert 'call void @observe(ptr @provider)' in run(['llvm-dis-18',d/'linked.bc','-o','-']).stdout
  link('ordinary-source-mode',caller,provider,False,compiled=False)
  link('native-target',caller.replace('"bpf"','"x86_64-pc-linux-gnu"'),provider.replace('"bpf"','"x86_64-pc-linux-gnu"'),False)
  link('opposite-extension',caller,provider.replace('i8 %value','i8 signext %value',1),False)
  link('provider-adds-precondition',caller.replace('i8 zeroext','i8'),provider.replace('i8 %value','i8 zeroext %value',1),False)
  link('result-precondition',caller.replace('i64 @provider','zeroext i64 @provider'),provider,False)
  link('register-inreg',caller.replace('i8 zeroext','i8 inreg zeroext'),provider,False)
  link('pointer-contract',caller.replace('@provider(ptr,','@provider(ptr byref(i64),'),provider,False)
  link('native-ksym-import',caller.replace('i8 zeroext)\n','i8 zeroext) section ".ksyms"\n'),provider,False)
  link('changed-source-layout',caller,provider.replace('name: "payload", file: !1, size: 64','name: "payload", file: !1, size: 128'),False)
  link('changed-source-width',caller,provider.replace('name: "value", size: 8','name: "value", size: 16'),False)
  link('changed-calling-convention',caller.replace('i64 @provider','fastcc i64 @provider'),provider,False)
  link('packet-descriptor',caller.replace('i8 zeroext)\n','i8 zeroext) "ebpfos.scalar-tail"="r0,;1:i8z;"\n'),provider,False)
  # Full-width words do not inherit a source-width normalization argument.
  full_caller=caller.replace('i8 zeroext','i64 zeroext').replace(' %narrow = trunc i64 %raw to i8',' %narrow = add i64 %raw, 0').replace('name: "value", size: 8','name: "value", size: 64')
  full_provider=provider.replace('i8 %value','i64 %value').replace('%wide = zext i64 %value to i64','%wide = add i64 %value, 0').replace('name: "value", size: 8','name: "value", size: 64')
  link('full-width-word',full_caller,full_provider,False)
  output=dict(controls=len(checks),host_pairs=pairs,checks=checks,kvm=False,failures=0);(a.out/'summary.json').write_text(json.dumps(output,indent=2)+'\n');print(json.dumps({k:v for k,v in output.items() if k!='checks'}))
if __name__=='__main__':main()
