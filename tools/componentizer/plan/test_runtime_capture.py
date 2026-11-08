#!/usr/bin/env python3
"""Boot capture and MC consumer contracts; host diagnostics only."""
import argparse
from pathlib import Path
import subprocess
import json

INITIALIZER = r'''
@value = global i64 7
@__start_runtime_ptr_value = external global [0 x i32]
@__stop_runtime_ptr_value = external global [0 x i32]
define void @initialize(i64 %value) section ".init.text" {
entry:
 %nonempty = icmp ult ptr @__start_runtime_ptr_value, @__stop_runtime_ptr_value
 br i1 %nonempty, label %patch, label %done
patch:
 %cursor = phi ptr [ @__start_runtime_ptr_value, %entry ], [ %next, %patch ]
 %offset = load i32, ptr %cursor
 %wide = sext i32 %offset to i64
 %where = getelementptr i8, ptr %cursor, i64 %wide
 store i64 %value, ptr %where
 %next = getelementptr i32, ptr %cursor, i64 1
 %more = icmp ult ptr %next, @__stop_runtime_ptr_value
 br i1 %more, label %patch, label %done
done:
 ret void
}
'''
SHIFT = r'''
@value = global i32 7
@__start_runtime_shift_value = external global [0 x i32]
@__stop_runtime_shift_value = external global [0 x i32]
define void @initialize(i32 %value) section ".init.text" {
entry:
 %nonempty = icmp ult ptr @__start_runtime_shift_value, @__stop_runtime_shift_value
 br i1 %nonempty, label %prepare, label %done
prepare:
 %byte = trunc i32 %value to i8
 br label %patch
patch:
 %cursor = phi ptr [ @__start_runtime_shift_value, %prepare ], [ %next, %patch ]
 %offset = load i32, ptr %cursor
 %wide = sext i32 %offset to i64
 %where = getelementptr i8, ptr %cursor, i64 %wide
 store i8 %byte, ptr %where
 %next = getelementptr i32, ptr %cursor, i64 1
 %more = icmp ult ptr %next, @__stop_runtime_shift_value
 br i1 %more, label %patch, label %done
done:
 ret void
}
'''
READER = r'''
define i64 @reader() memory(none) {
 %r = call i64 asm "movabsq $$19,$0\0A1:\0A.pushsection runtime_ptr_value,\22a\22\0A.long 1b-8-.\0A.popsection\0Aaddq $$5,$0", "=r,~{flags}"()
 ret i64 %r
}
define i64 @outer() memory(none) {
 %r = call i64 @reader() memory(none)
 ret i64 %r
}
'''

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plugin',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args();args.out.mkdir(parents=True,exist_ok=True)
    base='target triple = "x86_64-pc-linux-gnu"\n'+INITIALIZER+READER
    cases={'captured':(base,True),
           'missing_initializer':('target triple = "x86_64-pc-linux-gnu"\n@value=global i64 7\n'+READER,False),
           'not_boot':(base.replace('.init.text','.text'),False),
           'wrong_stride':(base.replace('ptr %cursor, i64 1','ptr %cursor, i64 2'),False),
           'wrong_sign':(base.replace('sext i32 %offset','zext i32 %offset'),False),
           'wrong_destination':(base.replace('ptr %where','ptr @value'),False),
           'wrong_width':(base.replace('store i64 %value, ptr %where','store i32 7, ptr %where'),False),
           'signed_bounds':(base.replace('icmp ult','icmp slt'),False),
           'late_effect':(base.replace(' %next = getelementptr',' store i64 99, ptr @value\n %next = getelementptr'),False),
           'wrong_patch_field':(base.replace('1b-8-.','1b-7-.'),False),
           'wrong_group_kind':(base.replace('runtime_ptr_value,\\22a','runtime_shift_value,\\22a'),False),
           'conflicting_placeholders':(base+READER.split('define i64 @outer')[0]
               .replace('@reader','@second').replace('$$19','$$20'),False),
           'two_initializers':(base+INITIALIZER[INITIALIZER.index('define'):].replace('@initialize','@initialize2'),True),
           'unconverted_second_writer':(base+INITIALIZER[INITIALIZER.index('define'):]
               .replace('@initialize','@initialize2').replace('ptr %cursor, i64 1','ptr %cursor, i64 2'),False),
           'typed_pointer':(base.replace('@value = global i64 7','@value = global ptr null'),True),
           'prepared_width':('target triple = "x86_64-pc-linux-gnu"\n'+SHIFT,True)}
    rows=[]
    for name,(source,expected) in cases.items():
        inp=args.out/(name+'.ll');out=args.out/(name+'.out.ll');inp.write_text(source)
        r=subprocess.run(['opt-18','-load-pass-plugin='+str(args.plugin.resolve()),
            '-passes=p-x86-lower,default<O2>,verify','-S',str(inp),'-o',str(out)],capture_output=True)
        (args.out/(name+'.log')).write_bytes(r.stdout+r.stderr)
        assert r.returncode==0,(name,r.stderr.decode())
        text=out.read_text();actual=' asm ' not in text
        assert actual==expected,(name,text)
        if expected:
            if name=='prepared_width':
                # An AOT image leaves the group without sites: the write
                # must not depend on the test for remaining sites.
                assert 'store i8' in text and '@__ebpfos_captured_runtime_shift_value' in text
                assert 'icmp ult ptr @__start_runtime_shift_value' not in text
                rows.append(dict(control=name,lowered=actual,expected=expected))
                continue
            if name=='typed_pointer':
                assert 'load ptr, ptr @__ebpfos_captured_runtime_ptr_value' in text
                assert 'store ptr ' in text
            else:
                assert 'load i64, ptr @__ebpfos_captured_runtime_ptr_value' in text
                assert 'store i64 %value, ptr @__ebpfos_captured_runtime_ptr_value' in text
            assert 'memory(none)' not in text
            assert 'getelementptr i8, ptr %cursor' not in text
        rows.append(dict(control=name,lowered=actual,expected=expected))
    (args.out/'rows.json').write_text(json.dumps(rows,indent=2)+'\n')
    print('PASS',len(rows),'boot capture and MC refusal controls')
