#!/usr/bin/env python3
"""Keep generated global bodies distinct through checked provider imports."""
import argparse,gzip,json,subprocess
from pathlib import Path
from tools.componentizer.component_link.test_packet_imports import META

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for n in ['tool','previous','audit','btf','out']:p.add_argument('--'+n,type=Path,required=True)
 a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);rows=[]
 header='target datalayout = "e-m:e-p:64:64-i64:64-i128:128-n32:64-S128"\ntarget triple = "bpf"\n'
 def source(caller,mode='legacy',count=1,escape=False):
  add=17 if caller else 23
  role=' "ebpfos.unit.local"'+('="already-owned"'if mode=='scoped'else'')if mode in ['marked','scoped']else''
  meta=META.replace('TYPES','!5, !10, !5')
  if mode not in ['marked','scoped','ordinary']:
   meta=meta.replace('producer: "packet-control"','producer: "CPU storage calls"').replace('filename: "packet.c"','filename: "cpu-native-calls.c"')
  if mode=='wrong-file':meta=meta.replace('filename: "cpu-native-calls.c"','filename: "linux.c"')
  if mode=='wrong-producer':meta=meta.replace('producer: "CPU storage calls"','producer: "clang"')
  helper='''define i64 @implementation(ptr %p'''+', i64 %unused'*(count-1)+''') #1 !dbg !16 {
 %old = load i64, ptr %p, align 8, !dbg !19
 %adjusted = add i64 %old, '''+str(add)+''', !dbg !19
 ret i64 %adjusted, !dbg !19
}
attributes #1 = { noinline'''+role+''' }
'''
  if caller:
   root='''define i64 @root(ptr %p, i64 %x) {
 %before = call i64 @implementation(ptr %p'''+', i64 0'*(count-1)+''')
 %value = call fastcc i64 @provider(ptr %p, i64 %x)
 %result = add i64 %before, %value
 ret i64 %result
}
declare !dbg !14 !ebpfos.source.value-abi !13 fastcc i64 @provider(ptr, i64)
'''
  else:
   root='''define i64 @provider(ptr %p, i64 %x) !dbg !15 !ebpfos.source.value-abi !13 {
 %old = call i64 @implementation(ptr %p'''+', i64 0'*(count-1)+'''), !dbg !20
 %changed = add i64 %old, %x, !dbg !20
 store i64 %changed, ptr %p, align 8, !dbg !20
 %result = xor i64 %changed, %x, !dbg !20
 ret i64 %result, !dbg !20
}
'''
  metadata='''
!16 = distinct !DISubprogram(name: "implementation", scope: !1, file: !1, line: 1, type: !17, spFlags: DISPFlagDefinition, unit: !0)
!17 = !DISubroutineType(types: !18)
!18 = !{!5, !10'''+', !5'*(count-1)+'''}
!19 = !DILocation(line: 1, scope: !16)
!20 = !DILocation(line: 1, scope: !15)
'''
  return header+root+helper+meta+metadata+('\n@'+('caller'if caller else'provider')+'_address = global ptr @implementation\n'if escape else'')
 def run(label,cmd,ok=True):
  cmd=list(map(str,cmd));r=subprocess.run(cmd,capture_output=True,text=True);(a.out/(label+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=cmd,rc=r.returncode)).encode()+b'\n'+r.stdout.encode()+r.stderr.encode()));assert(r.returncode==0)==ok,(cmd,r.stdout,r.stderr);return r
 def check(label,mode='legacy',count=1,provider_count=1,previous=False,accepted=True,audit=True,escapes=(False,False)):
  d=a.out/label;d.mkdir(exist_ok=True)
  for name,caller,n,escape in [('caller',True,count,escapes[0]),('provider',False,provider_count,escapes[1])]:
   (d/(name+'.ll')).write_text(source(caller,mode,n,escape));run(label+'-'+name,['llvm-as-18',d/(name+'.ll'),'-o',d/(name+'.bc')])
  r=run(label+'-join',[(a.previous if previous else a.tool).resolve(),'--link',d/'caller.bc',d/'joined.bc',d/'provider.bc'],accepted)
  if accepted:
   run(label+'-verify',['opt-18','-passes=verify',d/'joined.bc','-disable-output']);run(label+'-audit',[a.audit.resolve(),d/'joined.bc',a.btf.resolve()],audit)
   text=run(label+'-text',['llvm-dis-18',d/'joined.bc','-o','-']).stdout
   definitions=[x for x in text.splitlines()if x.startswith('define ')and '@implementation'in x]
   assert len(definitions)==(1 if previous or mode in ['ordinary','wrong-file','wrong-producer']else 2),(label,definitions)
   assert all('internal 'not in x and 'private 'not in x for x in definitions)
  else:assert 'ambiguous compiler implementation identity'in r.stderr
  rows.append(dict(case=label,accepted=accepted,call_audit=audit if accepted else'',global_implementations=len(definitions)if accepted else''));return d
 old=check('previous-body-alias',previous=True)
 legacy=check('retained-storage-body')
 marked=check('marked-implementation',mode='marked')
 check('already-scoped-implementation',mode='scoped')
 check('different-physical-arity',count=2)
 check('previous-physical-arity',count=2,previous=True,audit=False)
 check('ordinary-functions',mode='ordinary')
 check('different-debug-file',mode='wrong-file')
 check('different-debug-producer',mode='wrong-producer')
 escaped=check('one-escaping-address',escapes=(True,False))
 check('two-escaping-addresses',escapes=(True,True),accepted=False,audit=False)
 oracle='''extern unsigned long root(unsigned long *,unsigned long);
int main(void){for(unsigned long i=0;i<4097;++i){unsigned long original=i*18446744073709551557UL,value=original,x=i*170000003UL,changed=original+23+x;
 if(root(&value,x)!=original+17+(changed^x)||value!=changed)return 1;}return 0;}
'''
 for label,d in [('old',old),('legacy',legacy),('marked',marked),('escaped',escaped)]:
  (d/'oracle.c').write_text(oracle);run(label+'-native-build',['clang-18','-Wno-override-module',d/'joined.bc',d/'oracle.c','-o',d/'native']);run(label+'-native-pairs',[d/'native'],label!='old')
  run(label+'-bpf',['llc-18','-mtriple=bpf','-mcpu=v4','-filetype=obj',d/'joined.bc','-o',d/'program.o'])
 (a.out/'summary.json').write_text(json.dumps(dict(controls=rows,host_return_and_memory_pairs=12291,previous_alias_mismatch_observed=True),indent=2));print(json.dumps(dict(controls=len(rows),host_pairs=12291)))
