#!/usr/bin/env python3
"""Compiled private-packet forwarding: host semantics and refusal controls."""
import argparse,json,subprocess,tempfile
from pathlib import Path

META='''
!llvm.dbg.cu = !{!0}
!llvm.module.flags = !{!3, !4}
!0 = distinct !DICompileUnit(language: DW_LANG_C99, file: !1, producer: "packet-control", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug)
!1 = !DIFile(filename: "packet.c", directory: "/")
!3 = !{i32 2, !"Dwarf Version", i32 4}
!4 = !{i32 2, !"Debug Info Version", i32 3}
!5 = !DIBasicType(name: "long unsigned int", size: 64, encoding: DW_ATE_unsigned)
!6 = !DIBasicType(name: "unsigned int", size: 32, encoding: DW_ATE_unsigned)
!7 = !DICompositeType(tag: DW_TAG_structure_type, name: "payload", file: !1, size: 64, elements: !8)
!8 = !{!9}
!9 = !DIDerivedType(tag: DW_TAG_member, name: "value", scope: !7, file: !1, baseType: !5, size: 64)
!10 = !DIDerivedType(tag: DW_TAG_pointer_type, baseType: !7, size: 64)
!11 = !DISubroutineType(types: !12)
!12 = !{TYPES}
!13 = !{!11}
!14 = !DISubprogram(name: "provider", scope: !1, file: !1, type: !11, flags: DIFlagPrototyped, spFlags: 0)
!15 = distinct !DISubprogram(name: "provider", scope: !1, file: !1, type: !11, flags: DIFlagPrototyped, spFlags: DISPFlagDefinition, unit: !0)
'''

def sources(count,registers,width):
 types=['ptr']+['i'+str(width) for _ in range(count-1)];tail=[i for i in range(count) if i not in registers]
 description='r'+','.join(map(str,registers))+';'+''.join(str(i)+':i'+str(64 if i==0 else width)+';' for i in tail)
 params=', '.join(t+' %a'+str(i) for i,t in enumerate(types));physical=[types[i] for i in registers]+['ptr']
 attrs='attributes #0 = { "ebpfos.scalar-tail"="'+description+'" }\n'
 decl=', '.join(physical[:-1]+['ptr nocapture readonly'])
 lines=[' %packet = alloca ['+str(len(tail))+' x i64], align 8']
 for slot,index in enumerate(tail):
  word='%a'+str(index)
  if index==0:lines+=[' %word0 = ptrtoint ptr %a0 to i64'];word='%word0'
  elif width!=64:lines+=[' %word'+str(index)+' = zext i'+str(width)+' %a'+str(index)+' to i64'];word='%word'+str(index)
  lines+=[' %slot'+str(slot)+' = getelementptr inbounds ['+str(len(tail))+' x i64], ptr %packet, i32 0, i32 '+str(slot),
          ' store i64 '+word+', ptr %slot'+str(slot)+', align 8']
 args=[types[i]+' %a'+str(i) for i in registers]+['ptr nocapture readonly %packet']
 lines+=[' %result = call i64 @provider('+', '.join(args)+') #0',' ret i64 %result']
 meta=META.replace('TYPES',', '.join(['!5']+['!10']+[('!6' if width==32 else '!5')]*(count-1)))
 header='target datalayout = "e-m:e-p:64:64-i64:64-i128:128-n32:64-S128"\ntarget triple = "bpf"\n'
 caller=header+'define i64 @root('+params+') {\n'+'\n'.join(lines)+'\n}\ndeclare !dbg !14 !ebpfos.source.value-abi !13 i64 @provider('+decl+') #0\n'+attrs+meta
 body=[' %loaded = load i64, ptr %a0, align 8',' %changed = add i64 %loaded, 1',' store i64 %changed, ptr %a0, align 8'];value='%loaded'
 for i in range(1,count):
  arg='%a'+str(i)
  if width==32:body+=[' %wide'+str(i)+' = zext i32 '+arg+' to i64'];arg='%wide'+str(i)
  body+=[' %sum'+str(i)+' = add i64 '+value+', '+arg];value='%sum'+str(i)
 body+=[' ret i64 '+value]
 provider=header+'define i64 @provider('+params+') !dbg !15 !ebpfos.source.value-abi !13 {\n'+'\n'.join(body)+'\n}\n'+meta
 return caller,provider

def main():
 p=argparse.ArgumentParser();p.add_argument('--linker',type=Path,required=True);p.add_argument('--previous-linker',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);checks=[]
 with tempfile.TemporaryDirectory(prefix='packet-import-') as temporary:
  w=Path(temporary)
  def run(argv):
   r=subprocess.run(list(map(str,argv)),capture_output=True,text=True)
   if r.returncode:raise AssertionError((argv,r.stdout,r.stderr))
   return r
  def link(label,caller,provider,accept,tool=None,compiled=True):
   d=w/label;d.mkdir()
   for name,text in [('caller',caller),('provider',provider)]:
    (d/(name+'.ll')).write_text(text);run(['llvm-as-18',d/(name+'.ll'),'-o',d/(name+'.bc')])
   target='zz_provider' if '@zz_provider' in provider else 'provider'
   (d/'members').write_text(target+'\nroot\n');(d/'units.tsv').write_text('function\tunit\n'+target+'\t'+str(d/'provider.bc')+'\nroot\t'+str(d/'caller.bc')+'\n')
   argv=[(tool or a.linker).resolve(),'--units',d/'units.tsv','--members',d/'members','--entry','root','--out',d/'linked.bc','--graph',d/'graph.tsv']
   if compiled:argv+=['--compiled-units']
   r=subprocess.run(list(map(str,argv)),capture_output=True,text=True);assert (r.returncode==0)==accept,(label,r.stdout,r.stderr)
   checks.append(dict(case=label,accepted=r.returncode==0,message=(r.stdout+r.stderr).strip()))
   if accept:run(['opt-18','-passes=verify',d/'linked.bc','-disable-output'])
   return d
  host_pairs=0
  for count in range(2,6):
   for width in [32,64]:
    for mode,registers in [('pointer-register',[0]),('pointer-packet',[count-1]),('all-packet',[])]:
     caller,provider=sources(count,registers,width);name=f'{count}-{width}-{mode}'
     link(name+'-before',caller,provider,False,a.previous_linker)
     d=link(name,caller,provider,True)
     text=run(['llvm-dis-18',d/'linked.bc','-o','-']).stdout
     assert 'inttoptr' not in text and 'ebpfos.scalar-tail' not in text
     ctype='unsigned int' if width==32 else 'unsigned long';params=', '.join(['unsigned long *']+[ctype]*(count-1))
     args=', '.join(['&value']+['('+ctype+')(seed+'+str(i)+')' for i in range(1,count)])
     expected=' + '.join(['old']+['('+ctype+')(seed+'+str(i)+')' for i in range(1,count)])
     harness='extern unsigned long root('+params+');\nint main(void) { for (unsigned long iteration=0;iteration<129;++iteration) { unsigned long seed=iteration*18446744073709551557UL, old=seed*170000003UL, value=old; unsigned long result=root('+args+'); if(result!=('+expected+') || value!=old+1) return 1; } return 0; }\n'
     (d/'oracle.c').write_text(harness);run(['clang-18','-Wno-override-module',d/'linked.bc',d/'oracle.c','-o',d/'native']);run([d/'native']);host_pairs+=129
  caller,provider=sources(2,[1],64)
  cases={
   'runtime-address':caller+'\n@escaped = global ptr @provider\n',
   'captured-packet':caller.replace(' %result = call',' call void @escape(ptr %packet)\n %result = call')+'\ndeclare void @escape(ptr)\n',
   'repeated-store':caller.replace(' %result = call',' store i64 0, ptr %slot0, align 8\n %result = call'),
   'volatile-store':caller.replace('store i64 %word0','store volatile i64 %word0'),
   'missing-store':caller.replace(' store i64 %word0, ptr %slot0, align 8',''),
   'arithmetic-address':caller.replace(' store i64 %word0',' %bits = add i64 %word0, 0\n store i64 %bits'),
   'arbitrary-address':caller.replace('store i64 %word0','store i64 %a1'),
   'packet-read':caller.replace(' %result = call',' %read = load i64, ptr %slot0\n %result = call'),
   'null-packet':caller.replace('ptr nocapture readonly %packet','ptr nocapture readonly null'),
   'missing-source':caller.replace(' !ebpfos.source.value-abi !13',''),
   'malformed-descriptor':caller.replace('r1;0:i64;','r1;0:i64;0:i64;'),
   'unbounded-descriptor':caller.replace('r1;0:i64;','r1;0:i65;'),
   'wrong-width':caller.replace('r1;0:i64;','r1;0:i32;'),
   'wrong-extension':caller.replace('r1;0:i64;','r1;0:i64z;'),
   'extra-call':caller.replace(' ret i64 %result',' %extra = call i64 @provider(i64 %a1, ptr nocapture readonly %packet) #0\n ret i64 %result'),
   'operand-bundle':caller.replace(') #0\n ret',') #0 [ "deopt"(i32 0) ]\n ret'),
   'call-convention':caller.replace('%result = call i64','%result = call fastcc i64'),
   'observed-packet-offset':caller.replace('i32 0, i32 0','i32 0, i32 1'),
  }
  for name,text in cases.items():link(name,text,provider,False)
  link('changed-source-layout',caller,provider.replace('name: "payload", file: !1, size: 64','name: "payload", file: !1, size: 128'),False)
  link('ordinary-source-mode',caller,provider,False,compiled=False)
  # Reverse lexicographic order exercises declaration-before-provider too.
  link('reverse-unit-order',caller.replace('@provider','@zz_provider'),provider.replace('@provider','@zz_provider'),True)
  result=dict(controls=len(checks),checks=checks,host_pairs=host_pairs,kvm=False,failures=0)
  (a.out/'summary.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({k:v for k,v in result.items() if k!='checks'}))
if __name__=='__main__':main()
