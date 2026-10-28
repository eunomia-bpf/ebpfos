#!/usr/bin/env python3
"""Checked C imports retain caller extensions and BPF callee normalization."""
import argparse,gzip,json,re,subprocess
from pathlib import Path
from tools.componentizer.component_link.test_packet_imports import META

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for n in ['tool','previous','out']:p.add_argument('--'+n,type=Path,required=True)
 a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);rows=[];pairs=0
 header='target datalayout = "e-m:e-p:64:64-i64:64-i128:128-n32:64-S128"\ntarget triple = "bpf"\n'
 def source(width=8,extension='zeroext'):
  ty='i'+str(width);meta=META.replace('TYPES','!5, !10, !6').replace('name: "unsigned int", size: 32','name: "value", size: '+str(width))
  if extension=='signext':meta=meta.replace('name: "value", size: '+str(width)+', encoding: DW_ATE_unsigned','name: "value", size: '+str(width)+', encoding: DW_ATE_signed')
  caller=header+'''define i64 @root(ptr %p, i64 %raw) {
 %x = trunc i64 %raw to '''+ty+'''
 %result = call fastcc i64 @provider(ptr %p, '''+ty+' '+extension+''' %x)
 ret i64 %result
}
declare !dbg !14 !ebpfos.source.value-abi !13 fastcc i64 @provider(ptr, '''+ty+' '+extension+''')
'''+meta
  body=header+'''define i64 @provider(ptr %p, '''+ty+''' %x) !dbg !15 !ebpfos.source.value-abi !13 {
 %wide = '''+('zext'if extension=='zeroext'else'sext')+' '+ty+''' %x to i64
 %old = load i64, ptr %p, align 8
 %value = add i64 %wide, %old
 store i64 %value, ptr %p, align 8
 %result = xor i64 %value, 117
 ret i64 %result
}
'''+meta
  return caller,body
 def run(label,cmd,accepted=True):
  cmd=list(map(str,cmd));p=subprocess.run(cmd,capture_output=True,text=True);(a.out/(label+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=cmd,rc=p.returncode)).encode()+b'\n'+p.stdout.encode()+p.stderr.encode()));assert(p.returncode==0)==accepted,(label,p.stdout,p.stderr);return p
 def check(label,caller,provider,accepted,previous=False,unbound=False):
  d=a.out/label;d.mkdir(exist_ok=True)
  for name,text in [('caller',caller),('provider',provider)]:
   (d/(name+'.ll')).write_text(text);run(label+'-'+name,['llvm-as-18',d/(name+'.ll'),'-o',d/(name+'.bc')])
  result=run(label+'-join',[(a.previous if previous else a.tool).resolve(),'--link',d/'caller.bc',d/'joined.bc',d/'provider.bc'],accepted or unbound)
  if accepted:
   run(label+'-verify',['opt-18','-passes=verify',d/'joined.bc','-disable-output']);run(label+'-provider-body',['llvm-diff-18',d/'provider.bc',d/'joined.bc','provider']);text=run(label+'-ir',['llvm-dis-18',d/'joined.bc','-o','-']).stdout
   assert 'call fastcc'not in text and'compiled_c_import provider'in result.stdout
   call=next(x for x in text.splitlines()if 'call i64 @provider('in x);original=next(x.strip()for x in caller.splitlines()if 'call fastcc i64 @provider('in x);assert call.strip()==original.replace('call fastcc','call')
   definition=next(x for x in text.splitlines()if x.startswith('define ')and '@provider('in x);assert 'zeroext'not in definition and'signext'not in definition
   assert len([x for x in text.splitlines()if x.startswith('define ')])==2
   run(label+'-bpf',['llc-18','-mtriple=bpf','-mcpu=v4','-filetype=obj',d/'joined.bc','-o',d/'program.o'])
  if unbound:
   text=run(label+'-unbound-ir',['llvm-dis-18',d/'joined.bc','-o','-']).stdout;assert 'compiled_c_import'not in result.stdout and'declare'in text and'call fastcc i64 @provider'in text
  rows.append(dict(case=label,accepted=accepted,passed=True));return d
 for width in [1,8,16,32,63]:
  for extension in ['zeroext','signext']:
   label=extension+'-'+str(width);caller,provider=source(width,extension);check('previous-'+label,caller,provider,False,True);d=check(label,caller,provider,True)
   oracle='''extern unsigned long root(unsigned long *,unsigned long);
int main(void){for(unsigned long i=0;i<1025;++i){unsigned long raw=i*18446744073709551557UL;
 unsigned long value=raw^81985529216486895UL,old=value;
 unsigned long low=raw&((1UL<<WIDTH)-1);
 unsigned long wide=SIGNED&&(low&(1UL<<(WIDTH-1)))?low|~((1UL<<WIDTH)-1):low;
 if(root(&value,raw)!=((old+wide)^117UL)||value!=old+wide)return 1;}return 0;}
'''
   (d/'oracle.c').write_text(oracle);run(label+'-native-build',['clang-18','-Wno-override-module',d/'joined.bc',d/'oracle.c','-DWIDTH='+str(width),'-DSIGNED='+str(int(extension=='signext')),'-o',d/'native']);run(label+'-native-pairs',[d/'native']);pairs+=1025
 caller,provider=source()
 negatives=[('new-provider-promise',caller.replace('i8 zeroext','i8'),provider.replace('(ptr %p, i8 %x)','(ptr %p, i8 zeroext %x)')),
 ('opposite-extension',caller,provider.replace('(ptr %p, i8 %x)','(ptr %p, i8 signext %x)')),
 ('result-extension',caller.replace('fastcc i64 @provider','fastcc zeroext i64 @provider'),provider),
 ('native-caller',caller.replace('target triple = "bpf"','target triple = "x86_64-pc-linux-gnu"'),provider.replace('target triple = "bpf"','target triple = "x86_64-pc-linux-gnu"')),
 ('native-provider',caller,provider.replace('!dbg !15','section ".ksyms" !dbg !15')),
 ('local-provider',caller,provider.replace('define i64 @provider','define internal i64 @provider')),
 ('source-field',caller,provider.replace('name: "value", scope: !7','name: "different", scope: !7')),
 ('source-missing',caller.replace(' !ebpfos.source.value-abi !13',''),provider),
 ('source-convention',caller.replace('!DISubroutineType(types:','!DISubroutineType(cc: DW_CC_nocall, types:'),provider),
 ('address-escape',caller+'\n@escape = global ptr @provider\n',provider),
 ('musttail',caller.replace('define i64 @root(ptr %p, i64 %raw)','define fastcc i64 @root(ptr %p, i8 %x)').replace(' %x = trunc i64 %raw to i8\n','').replace('call fastcc','musttail call fastcc'),provider),
 ('operand-bundle',caller.replace('i8 zeroext %x)','i8 zeroext %x) [ "deopt"(i32 0) ]'),provider),
 ('callsite-extension',caller.replace('i8 zeroext %x)','i8 %x)'),provider),
 ('inreg',caller,provider.replace('(ptr %p, i8 %x)','(ptr %p, i8 inreg %x)')),
 ('byval-type',caller.replace('@provider(ptr','@provider(ptr byval(i32)'),provider.replace('@provider(ptr %p','@provider(ptr byval(i64) %p'))]
 for name,c,b in negatives:check(name,c,b,False,unbound=name=='local-provider')
 c,b=source(63);c=c.replace('i63','i64').replace('%x = trunc i64 %raw to i64','%x = add i64 %raw, 0');b=b.replace('i63','i64').replace('%wide = zext i64 %x to i64','%wide = add i64 %x, 0');check('full-width',c.replace('size: 63','size: 64'),b.replace('size: 63','size: 64'),False)
 (a.out/'summary.json').write_text(json.dumps(dict(controls=rows,host_return_and_memory_pairs=pairs,new_timing_samples=0),indent=2));print(json.dumps(dict(controls=len(rows),host_pairs=pairs)))
