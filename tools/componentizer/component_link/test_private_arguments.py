#!/usr/bin/env python3
"""Check closed-helper compaction, protected interfaces and native state pairs."""
import argparse,gzip,json,subprocess
from pathlib import Path

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--tool',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();o=a.out.resolve();o.mkdir(parents=True,exist_ok=True)
 def run(label,args):
  cmd=list(map(str,args));x=subprocess.run(cmd,capture_output=True);(o/(label+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=cmd,rc=x.returncode)).encode()+b'\n'+x.stdout+x.stderr));x.check_returncode();return x.stdout
 ir='''target triple = "x86_64-unknown-linux-gnu"
 define linkonce_odr i64 @helper(ptr %p,i64 %a,i64 %b,i64 %c,i64 %d) !dbg !4 {
  %x=load i64,ptr %p
  %y=add i64 %x,7
  store i64 %y,ptr %p
  ret i64 %y
 }
 define i64 @root(ptr %p) !dbg !9 {
  %x=call i64 @helper(ptr %p,i64 10,i64 20,i64 30,i64 40), !dbg !14
  ret i64 %x
 }
 !llvm.dbg.cu=!{!0}
 !llvm.module.flags=!{!11,!12}
 !0=distinct !DICompileUnit(language: DW_LANG_C99,file: !1,producer: "control",isOptimized: true,runtimeVersion: 0,emissionKind: FullDebug)
 !1=!DIFile(filename: "control.c",directory: "/")
 !2=!DIBasicType(name: "long",size: 64,encoding: DW_ATE_signed)
 !3=!DIDerivedType(tag: DW_TAG_pointer_type,baseType: !2,size: 64)
 !4=distinct !DISubprogram(name: "helper",scope: !1,file: !1,line: 1,type: !5,scopeLine: 1,spFlags: DISPFlagDefinition,unit: !0)
 !5=!DISubroutineType(types: !6)
 !6=!{!2,!3,!2,!2,!2,!2}
 !7=!DISubroutineType(types: !8)
 !8=!{!2,!3}
 !9=distinct !DISubprogram(name: "root",scope: !1,file: !1,line: 2,type: !7,scopeLine: 2,spFlags: DISPFlagDefinition,unit: !0)
 !11=!{i32 2,!"Dwarf Version",i32 4}
 !12=!{i32 2,!"Debug Info Version",i32 3}
 !13=!{!5}
 !14=!DILocation(line: 2,column: 1,scope: !9)
 '''
 controls=[]
 def check(label,text,members='root\n',changed=False):
  source=o/(label+'.ll');source.write_text(text);entry=o/(label+'.members');entry.write_text(members);out=o/(label+'.bc');report=o/(label+'.json')
  run(label+'-transform',[a.tool.resolve(),source,entry,out,report]);r=json.loads(report.read_bytes());assert bool(r)==changed,(label,r)
  run(label+'-verify',['opt-18','-passes=verify',out,'-disable-output']);controls.append(dict(control=label,compacted=bool(r)))
  return source,out
 before,after=check('private',ir,changed=True)
 check('selected',ir,'root\nhelper\n')
 check('strong',ir.replace('linkonce_odr ','',1))
 check('source-contract',ir.replace('!dbg !4 {','!dbg !4 !ebpfos.source.value-abi !13 {',1))
 check('address-taken',ir+'\n@escape=global ptr @helper\n')
 check('pointer-tail',ir.replace('i64 %d)','ptr %d)').replace('i64 40)','ptr null)').replace('!6=!{!2,!3,!2,!2,!2,!2}','!6=!{!2,!3,!2,!2,!2,!3}'))
 check('used-tail',ir.replace('%y=add i64 %x,7','%y=add i64 %x,%d'))
 # Both a writer and a reader retain their original memory effects and result.
 driver=o/'driver.c';driver.write_text('#include <stdio.h>\nextern long root(long*);int main(void){for(long i=-2048;i<=2048;i++){long x=i;long r=root(&x);printf("%ld,%ld,%ld\\n",i,r,x);}return 0;}\n')
 for label,unit in [('before',before),('after',after)]:
  run(label+'-build',['clang-18','-O2',unit,driver,'-o',o/label]);run(label+'-pairs',[o/label])
 assert run('oracle',[o/'before'])==run('compiled',[o/'after'])
 # The same transformation must not duplicate work when rerun.
 entry=o/'private.members';run('idempotent',[a.tool.resolve(),after,entry,o/'twice.bc',o/'twice.json']);assert json.loads((o/'twice.json').read_bytes())==[]
 controls.append(dict(control='idempotent',compacted=False));summary=dict(controls=controls,host_state_pairs=4097,return_and_state_match=True,kvm=False)
 (o/'summary.json.gz').write_bytes(gzip.compress(json.dumps(summary).encode()));print(json.dumps(summary))
if __name__=='__main__':main()
