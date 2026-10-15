#!/usr/bin/env python3
"""Generic source-indexed packet rebinding; host semantics, not KVM."""
import argparse,importlib.util,json,re,subprocess,tempfile
from pathlib import Path
spec=importlib.util.spec_from_file_location('packet_controls',Path(__file__).with_name('test_packet_imports.py'));base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)
def sources(count,old_registers,new_registers,width,pure=False):
 types=['ptr','ptr']+['i'+str(width)]*(count-2)
 def layout(registers):
  tail=[] if registers is None else [i for i in range(count) if i not in registers]
  registers=list(range(count)) if registers is None else registers
  physical=[types[i] for i in registers]+(['ptr'] if tail else [])
  descriptor='r'+','.join(map(str,registers))+';'+''.join(str(i)+':i'+str(64 if i<2 else width)+';' for i in tail)
  return registers,tail,physical,descriptor
 old_regs,old_tail,old_types,old_description=layout(old_registers);new_regs,new_tail,new_types,new_description=layout(new_registers)
 meta=base.META.replace('TYPES',', '.join(['!5','!10','!10']+[('!6' if width==32 else '!5')]*(count-2)))
 header='target datalayout = "e-m:e-p:64:64-i64:64-i128:128-n32:64-S128"\ntarget triple = "bpf"\n'
 root_params=', '.join(t+' %a'+str(i) for i,t in enumerate(types));old_parameters=', '.join(old_types[:-1]+['ptr nocapture readonly']) if old_tail else ', '.join(old_types)
 lines=[];values=['%a'+str(i) for i in range(count)]
 scalar='%a2'
 if width==32:lines+=[' %wide.input = zext i32 %a2 to i64'];scalar='%wide.input'
 lines+=[' %produced = call i64 @produce(i64 '+scalar+')']
 if width==32:lines+=[' %produced.narrow = trunc i64 %produced to i32'];values[2]='%produced.narrow'
 else:values[2]='%produced'
 if old_tail:
  lines.insert(0,' %packet = alloca ['+str(len(old_tail))+' x i64], align 8')
  for slot,index in enumerate(old_tail):
   word=values[index]
   if index<2:lines+=[' %word'+str(index)+' = ptrtoint ptr '+word+' to i64'];word='%word'+str(index)
   elif width==32:lines+=[' %word'+str(index)+' = zext i32 '+word+' to i64'];word='%word'+str(index)
   lines+=[' %slot'+str(slot)+' = getelementptr inbounds ['+str(len(old_tail))+' x i64], ptr %packet, i32 0, i32 '+str(slot),' store i64 '+word+', ptr %slot'+str(slot)+', align 8']
 args=[types[i]+' '+values[i] for i in old_regs]+(['ptr nocapture readonly %packet'] if old_tail else [])
 lines+=[' %result = call i64 @provider('+', '.join(args)+') #0',' ret i64 %result']
 attributes='attributes #0 = { nounwind '+('"ebpfos.scalar-tail"="'+old_description+'" ' if old_tail else '')+('memory(none)' if pure else '')+' }\n'
 caller=header+'define i64 @root('+root_params+') {\n'+'\n'.join(lines)+'\n}\ndeclare !dbg !14 !ebpfos.source.value-abi !13 i64 @provider('+old_parameters+') #0\ndeclare i64 @produce(i64)\n'+attributes+meta
 parameters=[types[i]+' %a'+str(i) for i in new_regs]+['ptr nocapture readonly %scalar_tail'];body=[];values={}
 for index in new_regs:
  if index<2:body+=[' %bits'+str(index)+' = ptrtoint ptr %a'+str(index)+' to i64'];values[index]='%bits'+str(index)
  elif width==32:body+=[' %bits'+str(index)+' = zext i32 %a'+str(index)+' to i64'];values[index]='%bits'+str(index)
  else:values[index]='%a'+str(index)
 for slot,index in enumerate(new_tail):
  body+=[' %slot'+str(slot)+' = getelementptr inbounds ['+str(len(new_tail))+' x i64], ptr %scalar_tail, i32 0, i32 '+str(slot),' %bits'+str(index)+' = load i64, ptr %slot'+str(slot)+', align 8'];values[index]='%bits'+str(index)
 chosen=next(i for i in new_regs if i<2)
 if not pure:body+=[' %loaded = load i64, ptr %a'+str(chosen)+', align 8',' %changed = add i64 %loaded, 1',' store i64 %changed, ptr %a'+str(chosen)+', align 8'];value='%loaded'
 else:value='0'
 for index in range(count):body+=[' %sum'+str(index)+' = add i64 '+value+', '+values[index]];value='%sum'+str(index)
 body+=[' ret i64 '+value]
 # Retain the same representation types emitted by scalar_arg_packets.
 retained='\n!1000 = !DIBasicType(name: "__ebpfos_address_bits", size: 64, encoding: DW_ATE_unsigned)\n'
 members=[]
 for slot,index in enumerate(new_tail):
  node=1010+slot;members.append('!'+str(node));base_type='!1000' if index<2 else ('!6' if width==32 else '!5')
  retained+='!'+str(node)+' = !DIDerivedType(tag: DW_TAG_member, name: "slot'+str(slot)+'", scope: !1, file: !1, baseType: '+base_type+', size: '+str(64 if index<2 else width)+', offset: '+str(slot*64)+')\n'
 retained+='!1001 = !DICompositeType(tag: DW_TAG_structure_type, name: "__ebpfos_scalar_tail_'+str(len(new_tail))+'", file: !1, size: '+str(len(new_tail)*64)+', elements: !1002)\n!1002 = !{'+', '.join(members)+'}\n!1003 = !DIDerivedType(tag: DW_TAG_pointer_type, baseType: !1001, size: 64)\n!1004 = !DILocalVariable(name: "scalar_tail", scope: !15, file: !1, type: !1003)\n!1005 = !{!1004}\n'
 meta=meta.replace('spFlags: DISPFlagDefinition, unit: !0)','spFlags: DISPFlagDefinition, unit: !0, retainedNodes: !1005)')+retained
 provider=header+'define i64 @provider('+', '.join(parameters)+') #1 !dbg !15 !ebpfos.source.value-abi !13 {\n'+'\n'.join(body)+'\n}\nattributes #1 = { "ebpfos.scalar-tail"="'+new_description+'"'+(' memory(argmem: read)' if pure else '')+' }\n'+meta
 return caller,provider,chosen

def main():
 p=argparse.ArgumentParser();p.add_argument('--linker',type=Path,required=True);p.add_argument('--previous-linker',type=Path,required=True);p.add_argument('--previous-supports-layouts',action='store_true');p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);checks=[];pairs=0
 with tempfile.TemporaryDirectory(prefix='packet-layout-imports-') as temporary:
  w=Path(temporary)
  def run(argv):
   r=subprocess.run(list(map(str,argv)),capture_output=True,text=True);assert not r.returncode,(argv,r.stdout,r.stderr);return r
  def link(name,caller,provider,accept,tool=None,compiled=True,lifetimes=True):
   d=w/name;d.mkdir()
   for label,text in [('caller',caller),('provider',provider)]:
    (d/(label+'.ll')).write_text(text);run(['llvm-as-18',d/(label+'.ll'),'-o',d/(label+'.bc')])
   symbol='zz_provider' if '@zz_provider' in provider else 'provider';(d/'members').write_text(symbol+'\nroot\n');(d/'units.tsv').write_text('function\tunit\n'+symbol+'\t'+str(d/'provider.bc')+'\nroot\t'+str(d/'caller.bc')+'\n')
   argv=[(tool or a.linker).resolve(),'--units',d/'units.tsv','--members',d/'members','--entry','root','--out',d/'linked.bc','--graph',d/'graph.tsv']
   if compiled:argv+=['--compiled-units']
   r=subprocess.run(list(map(str,argv)),capture_output=True,text=True);assert (r.returncode==0)==accept,(name,r.stdout,r.stderr);checks.append(dict(case=name,accepted=not r.returncode,diagnostic=(r.stdout+r.stderr).strip()))
   if accept:
    run(['opt-18','-passes=verify',d/'linked.bc','-disable-output']);run(['llvm-diff-18',d/'provider.bc',d/'linked.bc',symbol])
    text=run(['llvm-dis-18',d/'linked.bc','-o','-']).stdout
    root=text.split('define i64 @root(',1)[1].split('\n}',1)[0]
    assert 'inttoptr' not in root
    if lifetimes:assert '@llvm.lifetime.start' in root and '@llvm.lifetime.end' in root
    artifacts=a.out/name;artifacts.mkdir(exist_ok=True)
    for artifact in ['caller.ll','provider.ll']:(artifacts/artifact).write_bytes((d/artifact).read_bytes())
   return d
  cases=[(None,[0,2]),([1],[0,2]),([0,2],[1]),([0,1],[0,2]),([0],[1,2])]
  for count in range(3,6):
   for width in [32,64]:
    for index,(old,new) in enumerate(cases):
     caller,provider,chosen=sources(count,old,new,width);name=f'{count}-{width}-{index}'
     link(name+'-previous',caller,provider,a.previous_supports_layouts,a.previous_linker);d=link(name,caller,provider,True)
     ctype='unsigned int' if width==32 else 'unsigned long';params=', '.join(['unsigned long *','unsigned long *']+[ctype]*(count-2));args=', '.join(['&first','&second']+['('+ctype+')(raw+'+str(i)+')' for i in range(2,count)])
     total=' + '.join(['old'+str(chosen),'(unsigned long)&first','(unsigned long)&second']+['('+ctype+')(raw+'+str(i)+')' for i in range(2,count)])
     harness='''extern unsigned long root(PARAMS); static unsigned calls; unsigned long produce(unsigned long value) { ++calls; return value; }
int main(void) { for(unsigned long i=0;i<257;++i) { unsigned long raw=i*18446744073709551557UL,old0=i*37UL,old1=i*59UL,first=old0,second=old1; calls=0; unsigned long result=root(ARGS); if(result!=(TOTAL) || first!=old0+FIRST || second!=old1+SECOND || calls!=1) return 1; } return 0; }
'''.replace('PARAMS',params).replace('ARGS',args).replace('TOTAL',total).replace('FIRST',str(int(chosen==0))).replace('SECOND',str(int(chosen==1)))
     (d/'oracle.c').write_text(harness);(a.out/name/'oracle.c').write_text(harness)
     run(['clang-18','-O2','-Wno-override-module',d/'linked.bc',d/'oracle.c','-o',d/'native']);run([d/'native']);pairs+=257
  # A source record parameter can promote into several physical slots. Its
  # original C prototype remains mandatory, but does not index those slots.
  caller,provider,chosen=sources(4,[0,2],[1,2,3],64)
  def promoted(text,transport=True):
   text=text.replace('!13 = !{!11}','!13 = !{!1100}')
   text+='\n!1100 = !DISubroutineType(types: !1101)\n!1101 = !{!5, !10, !5, !5}\n!1102 = !{!11}\n'
   if transport:text=text.replace('!ebpfos.source.value-abi !13','!ebpfos.source.value-abi !13 !ebpfos.source.transport-abi !1102')
   return text
  pc,pp=promoted(caller),promoted(provider)
  link('promoted-slot-count-previous',pc,pp,False,a.previous_linker)
  d=link('promoted-slot-count',pc,pp,True)
  harness='''extern unsigned long root(unsigned long *,unsigned long *,unsigned long,unsigned long);
static unsigned calls;unsigned long produce(unsigned long x){++calls;return x;}
int main(void){for(unsigned long i=0;i<257;++i){unsigned long first=i*37,second=i*59,raw=i*18446744073709551557UL;
unsigned long old=second;calls=0;unsigned long result=root(&first,&second,raw+2,raw+3);
if(result!=old+(unsigned long)&first+(unsigned long)&second+(raw+2)+(raw+3)||second!=old+1||first!=i*37||calls!=1)return 1;}return 0;}
'''
  (d/'oracle.c').write_text(harness);(a.out/'promoted-slot-count'/'oracle.c').write_text(harness)
  run(['clang-18','-O2','-Wno-override-module',d/'linked.bc',d/'oracle.c','-o',d/'native']);run([d/'native']);pairs+=257
  link('promoted-no-transport',promoted(caller,False),promoted(provider,False),False)
  link('promoted-one-sided-transport',promoted(caller,False),pp,False)
  link('promoted-wrong-slot-count',pc,pp.replace('!1102 = !{!11}','!1102 = !{!1100}'),False)
  link('promoted-logical-type-conflict',pc,pp.replace('!13 = !{!1100}','!13 = !{!11}'),False)
  qualified=pp.replace('!1102 = !{!11}','!1102 = !{!1110}')+'\n!1110 = !DISubroutineType(types: !1111)\n!1111 = !{!5, !1113, !10, !5, !5}\n!1112 = !DIDerivedType(tag: DW_TAG_const_type, baseType: !7)\n!1113 = !DIDerivedType(tag: DW_TAG_pointer_type, baseType: !1112, size: 64)\n'
  link('promoted-same-width-pointee-conflict',pc,qualified,False)
  link('promoted-arbitrary-pointer-bits',pc.replace('store i64 %word1','store i64 %produced'),pp,False)
  # The same transport witness also joins a packet import to an ordinary
  # provider whose physical fields outnumber the original C parameters.
  oc,op=map(promoted,base.sources(4,[1,3],64))
  link('promoted-ordinary-previous',oc,op,False,a.previous_linker,lifetimes=False)
  d=link('promoted-ordinary',oc,op,True,lifetimes=False)
  harness='''extern unsigned long root(unsigned long *,unsigned long,unsigned long,unsigned long);
int main(void){for(unsigned long i=0;i<257;++i){unsigned long seed=i*18446744073709551557UL,old=i*37,value=old;
unsigned long result=root(&value,seed+1,seed+2,seed+3);
if(result!=old+(seed+1)+(seed+2)+(seed+3)||value!=old+1)return 1;}return 0;}
'''
  (d/'oracle.c').write_text(harness);(a.out/'promoted-ordinary'/'oracle.c').write_text(harness)
  run(['clang-18','-O2','-Wno-override-module',d/'linked.bc',d/'oracle.c','-o',d/'native']);run([d/'native']);pairs+=257
  link('promoted-ordinary-missing-transport',oc.replace(' !ebpfos.source.transport-abi !1102',''),op,False)
  link('promoted-ordinary-arbitrary-pointer-bits',oc.replace('store i64 %word0','store i64 %a1'),op,False)
  link('promoted-ordinary-conflicting-source',oc,op.replace('!13 = !{!1100}','!13 = !{!11}'),False)
  for pure in [True,False]:
   caller,provider,chosen=sources(3,None,[0,2],64,pure=pure)
   if not pure:
    original=' %result = call i64 @provider(ptr %a0, ptr %a1, i64 %produced) #0'
    assert original in caller
    caller=caller.replace(' ret i64 %result',original.replace('%result =','%extra =')+'\n %combined = add i64 %result, %extra\n ret i64 %combined')
   label='pure-packet-memory-effects' if pure else 'two-call-packet-lifetimes'
   d=link(label,caller,provider,True)
   text=run(['llvm-dis-18',d/'linked.bc','-o','-']).stdout
   if pure:
    line=next(line for line in text.splitlines() if 'call i64 @provider(' in line)
    number=re.search(r'#(\d+)',line).group(1)
    attrs=next(line for line in text.splitlines() if line.startswith('attributes #'+number+' ='))
    assert 'memory(argmem: read)' in attrs,attrs
   expression='(unsigned long)&first+(unsigned long)&second+raw'
   expected=expression if pure else '2*(old0+'+expression+')+1'
   harness='extern unsigned long root(unsigned long *,unsigned long *,unsigned long); static unsigned calls; unsigned long produce(unsigned long x) { ++calls;return x; }\nint main(void) { for(unsigned long i=0;i<257;++i) { unsigned long raw=i*18446744073709551557UL,old0=i*37UL,old1=i*59UL,first=old0,second=old1;calls=0; unsigned long result=root(&first,&second,raw);if(result!=('+expected+') || first!=old0+'+str(0 if pure else 2)+' || second!=old1 || calls!=1)return 1;}return 0;}\n'
   (d/'oracle.c').write_text(harness);(a.out/label/'oracle.c').write_text(harness)
   run(['clang-18','-O2','-Wno-override-module',d/'linked.bc',d/'oracle.c','-o',d/'native']);run([d/'native']);pairs+=257
  caller,provider,_=sources(3,None,[0,2],64)
  def pointer_return(text):
   text=text.replace('define i64 @','define ptr @').replace('declare !dbg !14 !ebpfos.source.value-abi !13 i64 @','declare !dbg !14 !ebpfos.source.value-abi !13 ptr @').replace('call i64 @provider','call ptr @provider').replace('ret i64 %result','ret ptr %result').replace('ret i64 %sum2','ret ptr %a0').replace('!12 = !{!5,','!12 = !{!10,')
   return text
  link('indexed-allocation-contract',pointer_return(caller).replace('attributes #0 = { nounwind','attributes #0 = { nounwind allocsize(2)'),pointer_return(provider),False)
  caller,provider,_=sources(3,[1],[0,2],64)
  link('reverse-unit-order',caller.replace('@provider','@zz_provider'),provider.replace('@provider','@zz_provider'),True)
  for label,text in {
   'arbitrary-pointer-bits':caller.replace('store i64 %word0','store i64 %produced'),
   'pointer-arithmetic':caller.replace(' store i64 %word0',' %integer.address = add i64 %word0, 0\n store i64 %integer.address'),
   'packet-capture':caller.replace(' %result = call',' call void @capture(ptr %packet)\n %result = call')+'\ndeclare void @capture(ptr)\n',
   'volatile-store':caller.replace('store i64 %word0','store volatile i64 %word0'),
   'duplicate-store':caller.replace(' %result = call',' store i64 0, ptr %slot0\n %result = call'),
   'missing-store':caller.replace(' store i64 %word0, ptr %slot0, align 8',''),
   'address-escape':caller+'\n@escaped = global ptr @provider\n',
   'operand-bundle':caller.replace(') #0\n ret',') #0 [ "deopt"(i32 0) ]\n ret'),
   'missing-source':caller.replace(' !ebpfos.source.value-abi !13',''),
   'bad-slot':caller.replace('r1;0:i64;2:i64;','r1;0:i64;3:i64;'),
   'changed-width':caller.replace('r1;0:i64;2:i64;','r1;0:i64;2:i32;'),
   'changed-flags':caller.replace('r1;0:i64;2:i64;','r1;0:i64z;2:i64;'),
  }.items():link(label,text,provider,False)
  link('changed-source-layout',caller,provider.replace('name: "payload", file: !1, size: 64','name: "payload", file: !1, size: 128'),False)
  pure_caller,pure_provider,_=sources(3,None,[0,2],64,pure=True)
  scalar_register=pure_provider.replace('ptr %a0','i64 %a0',1).replace('%bits0 = ptrtoint ptr %a0 to i64','%bits0 = add i64 %a0, 0')
  link('address-word-in-scalar-register',pure_caller,scalar_register,False)
  link('ordinary-mode',caller,provider,False,compiled=False)
  link('pointer-word-mistaken-for-field',caller,provider.replace('name: "__ebpfos_address_bits"','name: "numeric_field"'),False)
  link('missing-pointer-word-type',caller,provider.replace(', retainedNodes: !1005',''),False)
  ordinary,provider,_=sources(3,None,[0,2],64)
  link('old-call-descriptor-conflict',ordinary.replace(') #0\n ret',') #2\n ret')+'\nattributes #2 = { nounwind "ebpfos.scalar-tail"="r0,1;2:i64;" }\n',provider,False)
  # This source index is a promoted fourth physical field, absent from the
  # retained three-argument source signature. Its order must not be guessed.
  link('unproved-promoted-slot',caller.replace('r1;0:i64;2:i64;','r1,3;0:i64;2:i64;'),provider,False)
  output=dict(controls=len(checks),host_pairs=pairs,checks=checks,kvm=False,failures=0);(a.out/'summary.json').write_text(json.dumps(output,indent=2)+'\n');print(json.dumps({k:v for k,v in output.items() if k!='checks'}))
if __name__=='__main__':main()
