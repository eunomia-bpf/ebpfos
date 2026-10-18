#!/usr/bin/env python3
"""Mutable record fields keep their exact loads, including modular row addresses."""
import argparse
import ctypes
import json
from pathlib import Path
import subprocess


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--plugin', required=True, type=Path)
    parser.add_argument('--out', required=True, type=Path)
    a = parser.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    commands = []

    def run(label, argv):
        r = subprocess.run(list(map(str, argv)), capture_output=True, text=True)
        (a.out / (label + '.log')).write_text(r.stdout + r.stderr)
        commands.append(dict(label=label, argv=list(map(str, argv)), returncode=r.returncode))
        (a.out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
        assert r.returncode == 0, (label, r.stderr)
        return r.stdout

    ir = '''target datalayout = "e-m:e-p:64:64-i64:64-n32:64-S128"
target triple = "bpf"
%padded = type { i8, i16, i32, i64 }
%three = type { i64, i64, i64 }
@padded = internal global [4 x %padded] zeroinitializer
@three = internal global [3 x %three] zeroinitializer
@matrix = internal global [3 x [3 x i64]] zeroinitializer
'''
    for field, bits in enumerate((8, 16, 32, 64)):
        ir += f'''define i64 @read_{bits}(i64 %index) {{
  %p = getelementptr [4 x %padded], ptr @padded, i64 0, i64 %index, i32 {field}
  %v = load i{bits}, ptr %p
  %r = zext i{bits} %v to i64
  ret i64 %r
}}
'''.replace('%r = zext i64 %v to i64', '%r = add i64 %v, 0')
    ir += '''define i64 @narrow24(i32 %index) {
  %i = zext i32 %index to i64
  %p = getelementptr [3 x %three], ptr @three, i64 0, i64 %i, i32 1
  %v = load i64, ptr %p
  ret i64 %v
}
define i64 @wide24(i64 %index) {
  %p = getelementptr [3 x %three], ptr @three, i64 0, i64 %index, i32 0
  %v = load i64, ptr %p
  ret i64 %v
}
define i64 @signed24(i32 %index) {
  %i = sext i32 %index to i64
  %p = getelementptr [3 x %three], ptr @three, i64 0, i64 %i, i32 1
  %v = load i64, ptr %p
  ret i64 %v
}
define i64 @overflow24(i64 %index) {
  %i = and i64 %index, 9223372036854775807
  %p = getelementptr [3 x %three], ptr @three, i64 0, i64 %i, i32 1
  %v = load i64, ptr %p
  ret i64 %v
}
define i64 @dynamic_member(i64 %index, i64 %member) {
  %p = getelementptr [3 x [3 x i64]], ptr @matrix, i64 0, i64 %index, i64 %member
  %v = load i64, ptr %p
  ret i64 %v
}
define i64 @cross_row_constant(i64 %index) {
  %p = getelementptr [3 x [3 x i64]], ptr @matrix, i64 0, i64 %index, i64 3
  %v = load i64, ptr %p
  ret i64 %v
}
define i64 @bounded(i64 %index) {
  %i = and i64 %index, 3
  %p = getelementptr [4 x %padded], ptr @padded, i64 0, i64 %i, i32 3
  %v = load i64, ptr %p
  ret i64 %v
}
define i64 @guarded24(i64 %index) {
  %valid = icmp ult i64 %index, 3
  br i1 %valid, label %read, label %outside
read:
  %p = getelementptr [3 x %three], ptr @three, i64 0, i64 %index, i32 1
  %v = load i64, ptr %p
  ret i64 %v
outside:
  ret i64 99
}
define i64 @signed_upper_only(i64 %index) {
  %valid = icmp slt i64 %index, 3
  br i1 %valid, label %read, label %outside
read:
  %p = getelementptr [3 x %three], ptr @three, i64 0, i64 %index, i32 1
  %v = load i64, ptr %p
  ret i64 %v
outside:
  ret i64 99
}
define i64 @guard_after_read(i64 %index) {
  %p = getelementptr [3 x %three], ptr @three, i64 0, i64 %index, i32 1
  %v = load i64, ptr %p
  %valid = icmp ult i64 %index, 3
  %r = select i1 %valid, i64 %v, i64 99
  ret i64 %r
}
'''
    for name, operation, scalar in [('volatile','load volatile','i64'),('atomic','load atomic','i64'),('partial','load','i32')]:
        suffix = ' monotonic, align 8' if name == 'atomic' else ''
        ir += f'''define {scalar} @{name}(i64 %index) {{
  %p = getelementptr [4 x %padded], ptr @padded, i64 0, i64 %index, i32 3
  %v = {operation} {scalar}, ptr %p{suffix}
  ret {scalar} %v
}}
'''
    ir += 'define void @update(i64 %seed) {\n'
    for i in range(4):
        for field, bits in enumerate((8,16,32,64)):
            name = f'v{i}_{field}'
            ir += f'  %{name} = add i64 %seed, {i*1009+field*123}\n'
            value = '%' + name
            if bits < 64:
                ir += f'  %n{i}_{field} = trunc i64 %{name} to i{bits}\n'
                value = f'%n{i}_{field}'
            ir += f'  store i{bits} {value}, ptr getelementptr ([4 x %padded], ptr @padded, i64 0, i64 {i}, i32 {field})\n'
    for i in range(3):
        for field in range(3):
            ir += f'  %t{i}_{field} = add i64 %seed, {i*17+field*101}\n'
            ir += f'  store i64 %t{i}_{field}, ptr getelementptr ([3 x %three], ptr @three, i64 0, i64 {i}, i32 {field})\n'
    ir += '  ret void\n}\n'
    (a.out / 'source.ll').write_text(ir)
    run('assemble',['llvm-as-18',a.out/'source.ll','-o',a.out/'source.bc'])
    opt=['opt-18','-load-pass-plugin',a.plugin.resolve(),'-passes=ebpfos-constant-table-loads,verify']
    stats=json.loads(run('lower',[*opt,a.out/'source.bc','-o',a.out/'fixed.bc']))
    assert stats['finite_global_reads']==7 and stats['functions']==7,stats
    after=run('fixed-ir',['llvm-dis-18',a.out/'fixed.bc','-o','-'])
    for name in ['wide24','signed24','overflow24','dynamic_member','cross_row_constant','signed_upper_only','guard_after_read','volatile','atomic','partial']:
        body=after.split('@'+name+'(',1)[1].split('\n}',1)[0]
        assert body.count('load ')==1 and 'switch ' not in body,name
    for name, cells in [('bounded', 4), ('guarded24', 3)]:
        body=after.split('@'+name+'(',1)[1].split('\n}',1)[0]
        assert body.count('load ')==cells and 'switch ' in body,name
    repeat=json.loads(run('repeat',[*opt,a.out/'fixed.bc','-o',a.out/'twice.bc']))
    assert not any(repeat.values())
    twice=run('twice-ir',['llvm-dis-18',a.out/'twice.bc','-o','-'])
    assert after.splitlines()[1:]==twice.splitlines()[1:]
    run('native-input',['opt-18','-mtriple=x86_64-pc-linux-gnu',a.out/'source.bc','-o',a.out/'native.bc'])
    run('native-lower',[*opt,a.out/'native.bc','-o',a.out/'native-fixed.bc'])
    native=run('native-ir',['llvm-dis-18',a.out/'native.bc','-o','-'])
    native_fixed=run('native-fixed-ir',['llvm-dis-18',a.out/'native-fixed.bc','-o','-'])
    assert native.splitlines()[1:]==native_fixed.splitlines()[1:]
    for label in ['source','fixed']:
        run(label+'-object',['llc-18','-mtriple=x86_64-pc-linux-gnu','-relocation-model=pic','-filetype=obj',a.out/(label+'.bc'),'-o',a.out/(label+'.o')])
        run(label+'-library',['clang-18','-shared',a.out/(label+'.o'),'-o',a.out/(label+'.so')])
    libs=[ctypes.CDLL(str((a.out/(label+'.so')).resolve())) for label in ['source','fixed']]
    for lib in libs:
        lib.update.argtypes=[ctypes.c_uint64]
        for bits in [8,16,32,64]:
            fn=getattr(lib,'read_'+str(bits));fn.argtypes,fn.restype=[ctypes.c_uint64],ctypes.c_uint64
        lib.narrow24.argtypes,lib.narrow24.restype=[ctypes.c_uint32],ctypes.c_uint64
        lib.wide24.argtypes,lib.wide24.restype=[ctypes.c_uint64],ctypes.c_uint64
        for name in ['bounded','guarded24']:
            fn=getattr(lib,name);fn.argtypes,fn.restype=[ctypes.c_uint64],ctypes.c_uint64
    cases=0;mask=(1<<64)-1
    for seed in [0,1,mask]+[((i*0x9e3779b97f4a7c15)^0xabcdef0123456789)&mask for i in range(97)]:
        for lib in libs:lib.update(seed)
        for field,bits in enumerate([8,16,32,64]):
            for base in [0,1<<60,(-(1<<60))&mask]:
                for i in range(4):
                    expected=(seed+i*1009+field*123)&((1<<bits)-1)
                    assert getattr(libs[0],'read_'+str(bits))(base+i)==getattr(libs[1],'read_'+str(bits))(base+i)==expected
                    cases+=1
        for i in range(3):
            assert libs[0].narrow24(i)==libs[1].narrow24(i)==(seed+i*17+101)&mask
            cases+=1
        # Defined non-inbounds address: a huge row index wraps to field 1,
        # not to field 0 of any row. An unconditional row clamp is incorrect.
        index=((1<<64)+8)//24
        assert libs[0].wide24(index)==libs[1].wide24(index)==(seed+101)&mask
        cases+=1
        for i in [0,1,2,3,4,7,1<<63,mask]:
            expected=(seed+i*17+101)&mask if i<3 else 99
            assert libs[0].guarded24(i)==libs[1].guarded24(i)==expected
            expected=(seed+(i&3)*1009+3*123)&mask
            assert libs[0].bounded(i)==libs[1].bounded(i)==expected
            cases+=2
    summary=dict(host_paired_cases=cases,differences=0,mutable_updates=100,field_widths=[8,16,32,64],nonpower_wrap_other_field_cases=100,guarded_and_bounded_cases=1600,exclusions=10)
    (a.out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary))


if __name__=='__main__':main()
