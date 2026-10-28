from tests.compiler.ir import assert_same_ir
#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Equal private packets retain bodies, writes and narrow input normalization."""
import argparse,importlib.util,json,subprocess
from pathlib import Path
spec=importlib.util.spec_from_file_location('extensions',Path(__file__).with_name('test_compiled_argument_extensions.py'))
extensions=importlib.util.module_from_spec(spec);spec.loader.exec_module(extensions)
spec=importlib.util.spec_from_file_location('projection',Path(__file__).with_name('test_projected_record_arguments.py'))
projection=importlib.util.module_from_spec(spec);spec.loader.exec_module(projection)


def sources(width,extension):
 c,b=extensions.source(width,extension);ty='i'+str(width)
 c=c.replace(' %narrow =',' %packet=alloca i64, align 8\n store i64 %raw, ptr %packet, align 8\n %narrow =')
 c=c.replace(ty+' '+extension+' %narrow)',ty+' '+extension+' %narrow, ptr nocapture readonly %packet) #0')
 c=c.replace(ty+' '+extension+')\n',ty+' '+extension+', ptr nocapture readonly) #0\n')
 b=b.replace(ty+' %value) !dbg',ty+' %value, ptr nocapture readonly %scalar_tail) #0 !dbg')
 b=b.replace(' %result = add i64 %loaded, %wide',' %partial = add i64 %loaded, %wide\n %tail=load i64, ptr %scalar_tail, align 8\n %result=add i64 %partial, %tail')
 def metadata(s):
  s=s.replace('!12 = !{!5, !10, !6}','!12 = !{!5, !10, !6, !5}').replace('type: !11, flags:', 'type: !200, flags:')
  return s+'''\nattributes #0 = { "ebpfos.scalar-tail"="r0,1;2:i64;" }
!200 = !DISubroutineType(types: !201)
!201 = !{!5,!10,!6,!202}
!202 = !DIDerivedType(tag: DW_TAG_pointer_type, baseType: !203, size: 64)
!203 = !DICompositeType(tag: DW_TAG_structure_type, name: "__ebpfos_scalar_tail_1", file: !1, size: 64, elements: !204)
!204 = !{!205}
!205 = !DIDerivedType(tag: DW_TAG_member, name: "slot0", scope: !203, file: !1, baseType: !5, size: 64)
'''
 return metadata(c),metadata(b)


def main():
 p=argparse.ArgumentParser(description=__doc__)
 for key in ['tool','previous','out']:p.add_argument('--'+key,type=Path,required=True)
 a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);commands=[];checks=[];pairs=0
 def run(argv,accept=True):
  q=subprocess.run(list(map(str,argv)),capture_output=True,text=True);commands.append(dict(argv=list(map(str,argv)),rc=q.returncode,stdout=q.stdout,stderr=q.stderr));(a.out/'commands.json').write_text(json.dumps(commands));assert(q.returncode==0)==accept,(argv,q.stdout,q.stderr);return q
 def link(name,c,b,accept=True,tool=None):
  d=a.out/name;d.mkdir(exist_ok=True)
  for n,s in [('caller',c),('provider',b)]:
   (d/(n+'.ll')).write_text(s);run(['llvm-as-18',d/(n+'.ll'),'-o',d/(n+'.bc')])
  q=run([tool or a.tool,'--source-closure',d/'caller.bc',d/'joined.bc',d/'provider.bc'],accept);checks.append(dict(case=name,accepted=accept,diagnostic=q.stdout+q.stderr))
  if accept:
   run(['opt-18','-passes=verify',d/'joined.bc','-disable-output']);run(['llvm-diff-18',d/'provider.bc',d/'joined.bc','provider'])
  return d
 for width in [1,8,16,32,63]:
  for ext in ['zeroext','signext']:
   c,b=sources(width,ext);name=str(width)+'-'+ext
   if width==8 and ext=='zeroext':c+=projection.BPF_ENTRY.replace('!92 = !{!6,!93}','!92 = !{!206,!93}')+'\n!206 = !DIBasicType(name: \"unsigned\", size: 32, encoding: DW_ATE_unsigned)\n'
   link(name+'-before',c,b,False,a.previous);d=link(name,c,b)
   text=run(['llvm-dis-18',d/'joined.bc','-o','-']).stdout
   for variant in ['provider','joined']:run(['llc-18','-mcpu=v4','-filetype=asm',d/(variant+'.bc'),'-o',d/(variant+'.s')])
   def body(variant):
    assembly=(d/(variant+'.s')).read_text().split('provider:',1)[1].split('.Lfunc_end',1)[0]
    return [line.split('#')[0].strip() for line in assembly.splitlines() if line.startswith('\t') and not line.lstrip().startswith('.')]
   assert body('provider')==body('joined'),name
   assert 'i'+str(width)+' '+ext+' %narrow, ptr nocapture readonly %packet)'in text
   mask=(1<<width)-1;sign=(1<<(width-1))if ext=='signext'else 0
   (d/'oracle.c').write_text('extern unsigned long root(unsigned long *,unsigned long);int main(void){for(unsigned long i=0;i<1025;i++){unsigned long raw=i*18446744073709551557UL,old=i*170000003UL,value=old,bits=raw&'+str(mask)+'UL,expected=(bits^'+str(sign)+'UL)-'+str(sign)+'UL;if(root(&value,raw)!=old+expected+raw||value!=old+1)return 1;}return 0;}')
   run(['clang-18','-O2','-Wno-override-module',d/'joined.bc',d/'oracle.c','-o',d/'host']);run([d/'host']);pairs+=1025
 c,b=sources(8,'zeroext')
 controls={
  'provider-adds-extension':(c.replace('i8 zeroext','i8'),b.replace('i8 %value','i8 zeroext %value',1)),
  'opposite-extension':(c,b.replace('i8 %value','i8 signext %value',1)),
  'result-extension':(c.replace('i64 @provider','zeroext i64 @provider'),b),
  'pointer-contract':(c.replace('@provider(ptr,','@provider(ptr byref(i64),'),b),
  'different-layout':(c,b.replace('name: "payload", file: !1, size: 64','name: "payload", file: !1, size: 128')),
  'native-boundary':(c.replace('ptr nocapture readonly) #0','ptr nocapture readonly) #0 section ".ksyms"'),b),
  'different-packet':(c,b.replace('r0,1;2:i64;','r0;1:i8z;2:i64;')),
  'different-register-convention':(c.replace('i64 @provider','fastcc i64 @provider'),b.replace('define i64 @provider','define coldcc i64 @provider')),
 }
 for name,(caller,provider)in controls.items():link(name,caller,provider,False)
 c,b=sources(8,'zeroext');c=c.replace('i8 zeroext','i8');d=link('ordinary-unchanged',c,b,True,a.previous)
 run([a.tool,'--source-closure',d/'caller.bc',d/'current.bc',d/'provider.bc'])
 assertassert_same_ir(d/'joined.bc', d/'current.bc') is None
 (a.out/'summary.json').write_text(json.dumps(dict(controls=len(checks),host_pairs=pairs,checks=checks),indent=2));print('packet argument extensions:',len(checks),'controls;',pairs,'host pairs PASS')
