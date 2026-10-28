#!/usr/bin/env python3
"""Keep separately lowered read-helper ABIs through the checked LLVM join."""
import argparse,gzip,json,subprocess
from pathlib import Path
from tools.componentizer.component_link.test_packet_imports import META

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for name in ['tool','previous','audit','btf','out']:p.add_argument('--'+name,type=Path,required=True)
 a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);records=[]
 header='target datalayout = "e-m:e-p:64:64-i64:64-i128:128-n32:64-S128"\ntarget triple = "bpf"\n'
 def helper(count,volatile=False):
  params='ptr %p'
  params+= ''.join(', i64 %unused'+str(i)for i in range(1,count))
  return '''define linkonce_odr i64 @reader('''+params+''') #1 !dbg !16 {
 %value = load '''+('volatile 'if volatile else'')+'''i64, ptr %p, align 8, !dbg !19
 ret i64 %value, !dbg !19
}
attributes #1 = { noinline "ebpfos.checked.read" }
'''+META.replace('TYPES','!5, !10, !5')+'''
!16 = distinct !DISubprogram(name: "reader", scope: !1, file: !1, line: 1, type: !17, spFlags: DISPFlagDefinition, unit: !0)
!17 = !DISubroutineType(types: !18)
!18 = !{!5, !10'''+', !5'*(count-1)+'''}
!19 = !DILocation(line: 1, scope: !16)
!20 = !DILocation(line: 1, scope: !15)
'''
 def caller(count=5,volatile=False):
  return header+'''define i64 @root(ptr %p, i64 %x) {
 %before = call i64 @reader(ptr %p'''+', i64 0'*(count-1)+''')
 %value = call fastcc i64 @provider(ptr %p, i64 %x)
 %result = add i64 %before, %value
 ret i64 %result
}
declare !dbg !14 !ebpfos.source.value-abi !13 fastcc i64 @provider(ptr, i64)
'''+helper(count,volatile)
 def provider(count=1,volatile=False):
  return header+'''define i64 @provider(ptr %p, i64 %x) !dbg !15 !ebpfos.source.value-abi !13 {
 %old = call i64 @reader(ptr %p'''+', i64 0'*(count-1)+'''), !dbg !20
 %changed = add i64 %old, %x, !dbg !20
 store i64 %changed, ptr %p, align 8, !dbg !20
 %result = xor i64 %changed, %x, !dbg !20
 ret i64 %result, !dbg !20
}
'''+helper(count,volatile)
 def run(label,cmd,accepted=True):
  cmd=list(map(str,cmd));r=subprocess.run(cmd,capture_output=True,text=True);(a.out/(label+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=cmd,rc=r.returncode)).encode()+b'\n'+r.stdout.encode()+r.stderr.encode()));assert(r.returncode==0)==accepted,(cmd,r.stdout,r.stderr);return r
 def check(label,source,body,join=True,accepted=True,audit=True):
  d=a.out/label;d.mkdir(exist_ok=True)
  for name,text in [('caller',source),('provider',body)]:
   (d/(name+'.ll')).write_text(text);run(label+'-'+name,['llvm-as-18',d/(name+'.ll'),'-o',d/(name+'.bc')])
  tool=a.tool if join else a.previous
  run(label+'-import',[tool.resolve(),*(['--link']if join else[]),d/'caller.bc',d/'joined.bc',d/'provider.bc'],accepted)
  if accepted:
   if not join:run(label+'-link',['llvm-link-18','--only-needed',d/'joined.bc',d/'provider.bc','-o',d/'linked.bc'])
   else:(d/'linked.bc').write_bytes((d/'joined.bc').read_bytes())
   run(label+'-verify',['opt-18','-passes=verify',d/'linked.bc','-disable-output'])
   r=run(label+'-audit',[a.audit.resolve(),d/'linked.bc',a.btf.resolve()],audit);failures=json.loads(r.stdout)['dependency_failures']
   assert (not failures)==audit,failures
   if not audit:assert any(x['reason']=='compiled_call_abi'for x in failures)
  records.append(dict(case=label,accepted=accepted,call_audit=audit if accepted else''));return d
 check('previous-merge',caller(),provider(),join=False,audit=False)
 d=check('different-arity',caller(),provider())
 check('reverse-arity',caller(1),provider(5))
 v=check('volatile',caller(5,True),provider(1,True))
 check('equal-arity',caller(1),provider(1))
 check('unmarked',caller().replace(' "ebpfos.checked.read"',''),provider().replace(' "ebpfos.checked.read"',''),audit=False)
 check('strong',caller().replace('linkonce_odr ',''),provider().replace('linkonce_odr ',''),audit=False)
 check('source-mismatch',caller(),provider().replace('name: "value"','name: "different"'),accepted=False,audit=False)
 check('escaped-export',caller()+'\n@exported = global ptr @provider\n',provider(),accepted=False,audit=False)
 # An already malformed call is still malformed after symbol scoping.
 check('bad-existing-call',caller().replace('ptr %p, i64 0, i64 0, i64 0, i64 0)','ptr %p)'),provider(),audit=False)
 oracle='''extern unsigned long root(unsigned long *,unsigned long);
int main(void){for(unsigned long i=0;i<4097;++i){
 unsigned long original=i*18446744073709551557UL,value=original,x=i*170000003UL,changed=original+x;
 if(root(&value,x)!=original+(changed^x)||value!=changed)return 1;
}return 0;}
'''
 for label,d in [('ordinary',d),('volatile',v)]:
  (d/'oracle.c').write_text(oracle);run(label+'-native-build',['clang-18','-Wno-override-module',d/'linked.bc',d/'oracle.c','-o',d/'native']);run(label+'-native-pairs',[d/'native']);run(label+'-bpf',['llc-18','-mtriple=bpf','-mcpu=v4','-filetype=obj',d/'linked.bc','-o',d/'program.o'])
 text=run('volatile-ir',['llvm-dis-18',v/'linked.bc','-o','-']).stdout;assert text.count('load volatile i64')==2
 (a.out/'summary.json').write_text(json.dumps(dict(controls=records,host_return_and_memory_pairs=8194,volatile_loads_preserved=2),indent=2));print(json.dumps(dict(controls=len(records),host_return_and_memory_pairs=8194)))
