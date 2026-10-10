#!/usr/bin/env python3
"""Extraction preserves a proved C DF ABI, with unknown/set-state controls."""
import argparse
import json
import re
from pathlib import Path
import subprocess
import tempfile

DEBUG = '''
!llvm.dbg.cu = !{!0}
!llvm.module.flags = !{!5}
!0 = distinct !DICompileUnit(language: DW_LANG_C11, file: !2, producer: "clang", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug)
!1 = distinct !DISubprogram(name: "leaf", scope: !2, file: !2, line: 1, type: !3, unit: !0, spFlags: DISPFlagDefinition)
!2 = !DIFile(filename: "source.c", directory: "/")
!3 = !DISubroutineType(cc: DW_CC_normal, types: !4)
!4 = !{!6}
!5 = !{i32 2, !"Debug Info Version", i32 3}
!6 = !DIBasicType(name: "long", size: 64, encoding: DW_ATE_signed)
!7 = !DILocation(line: 1, column: 1, scope: !1)
'''
SOURCE = '''target triple = "x86_64-pc-linux-gnu"
define internal fastcc i64 @leaf() !dbg !1 { ret i64 7, !dbg !7 }
define i64 @caller() {
 %x = call fastcc i64 @leaf()
 %y = call i64 asm sideeffect "addq $$1,$0", "=r,0,~{flags},~{dirflag}"(i64 %x)
 ret i64 %y
}
''' + DEBUG

def main():
    parser=argparse.ArgumentParser(__doc__)
    parser.add_argument('--units',type=Path,required=True)
    parser.add_argument('--probe',type=Path,required=True)
    args=parser.parse_args()
    cases=[('c',SOURCE,True),
           ('assembler',SOURCE.replace('DW_LANG_C11','DW_LANG_Mips_Assembler'),False),
           ('custom',SOURCE.replace('DW_CC_normal','DW_CC_BORLAND_fastcall'),False),
           ('naked',SOURCE.replace('!dbg !1 {','naked !dbg !1 {'),False),
           ('register',SOURCE.replace('!dbg !1 {','"ebpfos.asm.register-abi" !dbg !1 {'),False),
           ('no-debug',SOURCE.replace(' !dbg !1','').replace(', !dbg !7',''),False),
           ('set',SOURCE.replace(' %x = call',' call void asm sideeffect "std", "~{dirflag}"()\n %x = call'),False),
           ('clear-after-set',SOURCE.replace(' %x = call',' call void asm sideeffect "std; cld", "~{dirflag}"()\n %x = call'),True)]
    with tempfile.TemporaryDirectory(prefix='p-source-df-') as directory:
        work=Path(directory)
        for name,source,expected in cases:
            path=work/(name+'.ll');path.write_text(source)
            out=work/name
            subprocess.run([args.units.resolve(),'--input',path,'--out',out,'--select=1'],check=True,capture_output=True)
            unit=out/'1.bc'
            subprocess.run(['opt-18','-passes=verify','-disable-output',unit],check=True)
            rows=json.loads(subprocess.check_output([args.probe.resolve(),unit],text=True))
            assert rows[-1]['function']=='caller' and rows[-1]['clear']==expected,(name,rows)
            ir=subprocess.check_output(['llvm-dis-18',unit,'-o','-'],text=True)
            assert ('"ebpfos.asm.c-direction-abi"' in ir)==(name in ('c','set','clear-after-set')),(name,ir)
            assert re.search(r'^declare\b[^\n]*\bfastcc i64 @leaf\(\)',ir,re.M)
    print('PASS 8 extracted source ABI/DF controls; no KVM execution')

if __name__=='__main__':main()
