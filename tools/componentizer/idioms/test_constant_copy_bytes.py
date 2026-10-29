#!/usr/bin/env python3
"""Known bytes and complete pointer values retain their representations and identity."""
import argparse
import ctypes
import json
from pathlib import Path
import subprocess

HEADER = '''target datalayout = "e-m:e-p:64:64-i64:64-i128:128-n32:64-S128"
target triple = "bpf"
@object = global i64 91
@mixed = internal constant <{ptr, i16, [3 x i8], i32}> <{ptr @object, i16 4660, [3 x i8] c"abc", i32 305419896}>
@padded = internal constant {i8,i32} {i8 19,i32 29}
@zero = internal constant {i8,i32} zeroinitializer
@mutable = internal global [8 x i8] c"abcdefgh"
@weak = weak constant [8 x i8] c"abcdefgh"
@late = internal externally_initialized constant [8 x i8] c"abcdefgh"
@tls = internal thread_local constant [8 x i8] c"abcdefgh"
@device = internal addrspace(1) constant [8 x i8] c"abcdefgh"
@undefined = internal constant [8 x i8] undef
@poisoned = internal constant [8 x i8] poison
@partial_poison = internal constant <{i8,i8}> <{i8 19,i8 poison}>
@odd = internal constant i13 701
@large = internal constant [1025 x i8] zeroinitializer
declare void @llvm.memcpy.p0.p0.i64(ptr,ptr,i64,i1 immarg)
declare void @llvm.memcpy.p0.p1.i64(ptr,ptr addrspace(1),i64,i1 immarg)
declare void @llvm.memmove.p0.p0.i64(ptr,ptr,i64,i1 immarg)
'''


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--plugin', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)

    def run(label, command):
        result = subprocess.run(list(map(str, command)), capture_output=True, text=True)
        (args.out / (label + '.json')).write_text(json.dumps(dict(
            argv=list(map(str, command)), rc=result.returncode,
            stdout=result.stdout, stderr=result.stderr), indent=2))
        result.check_returncode()
        return result.stdout

    # Destination prefix/suffix retain their caller values. Source bytes are
    # chosen across mixed fields, partial integer reads and packed boundaries.
    positives = {
        'record': ('mixed', 8, 9, bytes.fromhex('341261626378563412')),
        'integer_slice': ('mixed', 14, 2, bytes.fromhex('5634')),
        'cross_fields': ('mixed', 9, 6, bytes.fromhex('126162637856')),
        'zero_field': ('zero', 4, 4, bytes(4)),
        'initialized_prefix': ('partial_poison', 0, 1, bytes([19])),
        'aligned_field': ('padded', 4, 4, bytes([29, 0, 0, 0])),
    }
    source = HEADER
    for name, (symbol, start, count, expected) in positives.items():
        source += f'''define void @{name}(ptr %output) {{
 %destination = getelementptr i8, ptr %output, i64 3
 call void @llvm.memcpy.p0.p0.i64(ptr align 1 %destination,ptr align 1 getelementptr(i8,ptr @{symbol},i64 {start}),i64 {count},i1 false)
 ret void
}}
'''
    pointer_cases={'full_pointer':8,'mixed_pointer':17}
    for name,count in pointer_cases.items():
        source+=f"""define void @{name}(ptr %output) {{
 %destination = getelementptr i8, ptr %output, i64 3
 call void @llvm.memcpy.p0.p0.i64(ptr align 1 %destination,ptr align 1 @mixed,i64 {count},i1 false)
 ret void
}}
"""
    exclusions = [
        ('padding', 'padded', 0, '8', False),
        ('zero_padding', 'zero', 0, '8', False),
        ('cross_pointer', 'mixed', 7, '2', False),
        ('undefined', 'undefined', 0, '8', False),
        ('poison', 'poisoned', 0, '8', False),
        ('partial_poison', 'partial_poison', 0, '2', False),
        ('mutable', 'mutable', 0, '8', False),
        ('weak', 'weak', 0, '8', False),
        ('late', 'late', 0, '8', False),
        ('tls', 'tls', 0, '8', False),
        ('volatile', 'mutable', 0, '8', True),
        ('volatile_constant', 'mixed', 8, '9', True),
        ('odd_width', 'odd', 0, '1', False),
        ('outside', 'mixed', 16, '2', False),
        ('negative', 'mixed', -1, '1', False),
        ('large', 'large', 0, '1025', False),
        ('dynamic', 'mixed', 8, '%count', False),
    ]
    for name, symbol, start, count, volatile in exclusions:
        source += f'''define void @keep_{name}(ptr %output,i64 %count) {{
 call void @llvm.memcpy.p0.p0.i64(ptr %output,ptr getelementptr(i8,ptr @{symbol},i64 {start}),i64 {count},i1 {str(volatile).lower()})
 ret void
}}
'''
    source += '''define void @keep_address_space(ptr %output) {
 call void @llvm.memcpy.p0.p1.i64(ptr %output,ptr addrspace(1) @device,i64 8,i1 false)
 ret void
}
define void @keep_move(ptr %output) {
 call void @llvm.memmove.p0.p0.i64(ptr %output,ptr getelementptr(i8,ptr @mixed,i64 8),i64 9,i1 false)
 ret void
}
'''
    opt = ['opt-18', '-load-pass-plugin=' + str(args.plugin.resolve()),
           '-passes=ebpfos-constant-table-loads,verify']
    (args.out / 'source.ll').write_text(source)
    run('assemble', ['llvm-as-18', args.out / 'source.ll', '-o', args.out / 'source.bc'])
    counts = json.loads(run('lower', [*opt, args.out / 'source.bc', '-o', args.out / 'fixed.bc']))
    assert counts['constant_byte_copies'] == len(positives)+len(pointer_cases), counts
    text = run('disassemble', ['llvm-dis-18', args.out / 'fixed.bc', '-o', '-'])
    for name in positives:
        body = text.split('@' + name + '(', 1)[1].split('\n}', 1)[0]
        assert 'call ' not in body and 'load ' not in body and 'store ' in body, name
    for name in pointer_cases:
        body=text.split('@'+name+'(',1)[1].split('\n}',1)[0]
        assert 'call ' not in body and 'load ' not in body and 'store ptr @object,' in body,name
    for name in [r[0] for r in exclusions] + ['address_space', 'move']:
        body = text.split('@keep_' + name + '(', 1)[1].split('\n}', 1)[0]
        assert 'call void @llvm.mem' in body and 'store ' not in body, name
    assert not any(json.loads(run('repeat', [*opt, args.out / 'fixed.bc', '-o', args.out / 'twice.bc'])).values())
    # Native target rewriting is prohibited by the pass's target check.
    (args.out / 'native.ll').write_text(source.replace('target triple = "bpf"',
                                                       'target triple = "x86_64-pc-linux-gnu"'))
    assert not run('native-lower', [*opt, args.out / 'native.ll', '-o', args.out / 'native.bc']).strip()
    # The byte assembly must follow target endianness, not the build host.
    (args.out / 'big.ll').write_text(source.replace('e-m:e-', 'E-m:e-'))
    run('big-lower', [*opt, args.out / 'big.ll', '-o', args.out / 'big.bc'])
    big = run('big-disassemble', ['llvm-dis-18', args.out / 'big.bc', '-o', '-'])
    body = big.split('@aligned_field(', 1)[1].split('\n}', 1)[0]
    assert 'store i32 29,' in body, body
    body = big.split('@record(', 1)[1].split('\n}', 1)[0]
    assert f'store i64 {int.from_bytes(bytes.fromhex("1234616263123456"), "big")},' in body, body
    assert 'store i8 120,' in body, body
    # Only positive cases are executed; the rejected fixtures remain present
    # in both libraries as compile-only controls.
    libraries = []
    for label in ['source', 'fixed']:
        run(label + '-object', ['llc-18', '-mtriple=x86_64-pc-linux-gnu',
            '-relocation-model=pic', '-filetype=obj', args.out / (label + '.bc'),
            '-o', args.out / (label + '.o')])
        run(label + '-library', ['clang-18', '-shared', args.out / (label + '.o'),
                                '-o', args.out / (label + '.so')])
        libraries.append(ctypes.CDLL(str((args.out / (label + '.so')).resolve())))
    comparisons = 0
    for seed in range(2048):
        original = bytes(((seed * 31 + i * 17) & 255) for i in range(32))
        for name, (_, _, size, payload) in positives.items():
            expected = original[:3] + payload + original[3 + size:]
            for library in libraries:
                output = ctypes.create_string_buffer(original, len(original))
                function = getattr(library, name)
                function.argtypes = [ctypes.c_void_p]
                function.restype = None
                function(output)
                assert output.raw == expected, (name, seed)
            comparisons += 1
        for name,size in pointer_cases.items():
            for library in libraries:
                object_address=ctypes.addressof(ctypes.c_uint64.in_dll(library,'object'))
                payload=object_address.to_bytes(8,'little')+positives['record'][3]
                expected=original[:3]+payload[:size]+original[3+size:]
                output=ctypes.create_string_buffer(original,len(original))
                function=getattr(library,name);function.argtypes=[ctypes.c_void_p];function.restype=None
                function(output)
                assert output.raw==expected,(name,seed)
            comparisons+=1
    summary = dict(folded_copies=len(positives)+len(pointer_cases), exclusions=len(exclusions) + 2,
                   host_state_comparisons=comparisons, idempotent=True,
                   big_endian_checked=True, native_target_unchanged=True,
                   linux_annotations_added=0, runtime_checks_added=0,
                   kvm_execution_claim=False)
    (args.out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary))
