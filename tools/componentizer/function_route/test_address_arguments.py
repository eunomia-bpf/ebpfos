#!/usr/bin/env python3
"""Check address transport and reject dereferences, escapes and reconstituted pointers."""
import ctypes
import json
from pathlib import Path
import random
import subprocess
import tempfile

from entry import build_entry


IR = '''target triple = "x86_64-unknown-linux-gnu"
define i64 @query(ptr %p, i64 %size) {
 %address = ptrtoint ptr %p to i64
 %end = add i64 %address, %size
 %a = lshr i64 %address, 47
 %b = lshr i64 %end, 47
 %result = xor i64 %a, %b
 ret i64 %result
}
define i64 @offset(ptr %p, i64 %size) {
 %end = getelementptr i8, ptr %p, i64 %size
 %bits = ptrtoint ptr %end to i64
 ret i64 %bits
}
define i1 @null_test(ptr %p) {
 %null = icmp eq ptr %p, null
 ret i1 %null
}
define i64 @dereference(ptr %p) {
 %v = load i64, ptr %p
 ret i64 %v
}
define i64 @reconstitute(ptr %p) {
 %bits = ptrtoint ptr %p to i64
 %next = add i64 %bits, 8
 %q = inttoptr i64 %next to ptr
 %v = load i64, ptr %q
 ret i64 %v
}
define ptr @escape(ptr %p) {
 ret ptr %p
}
declare void @unknown(ptr)
define void @call_escape(ptr %p) {
 call void @unknown(ptr %p)
 ret void
}
define void @store_bits(ptr %p, ptr %out) {
 %bits = ptrtoint ptr %p to i64
 store i64 %bits, ptr %out
 ret void
}
'''


def main():
    with tempfile.TemporaryDirectory(prefix='r-address-') as temp:
        work = Path(temp)
        plugin = work / 'address.so'
        flags = subprocess.check_output(
            ['llvm-config', '--cxxflags', '--ldflags', '--libs', 'core', 'passes'],
            text=True).split()
        subprocess.run(['clang++', '-shared', '-fPIC',
                        str(Path(__file__).with_name('address_arguments.cpp')),
                        '-o', str(plugin), *flags, '-Wl,-z,defs'], check=True)
        source = work / 'source.ll'
        source.write_text(IR)
        report = json.loads(subprocess.check_output(
            ['opt', '-load-pass-plugin=' + str(plugin),
             '-passes=ebpfos-route-address-arguments', '-disable-output', str(source)],
            text=True))
        assert report == {'query': [0], 'offset': [0], 'null_test': [0]}, report
        # Link the generated transport to the same unmodified source. Compare
        # direct native calls with the frame entry over arbitrary address bits.
        query = IR[:IR.index('define i64 @offset')]
        source.write_text(query)
        wrapper = work / 'entry.ll'
        wrapper.write_text(build_entry(query, 'query', 'u64', ['void *', 'u64'],
                                       address_args={0}))
        merged = work / 'merged.bc'
        subprocess.run(['llvm-link', str(source), str(wrapper), '-o', str(merged)], check=True)
        subprocess.run(['opt', '-passes=internalize,globaldce,verify',
                        '-internalize-public-api-list=query,ebpfos_function_entry',
                        str(merged), '-o', str(merged)], check=True)
        subprocess.run(['llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj',
                        str(merged), '-o', str(work / 'query.o')], check=True)
        native = work / 'native.o'
        subprocess.run(['llc', '-mtriple=x86_64-unknown-linux-gnu',
                        '-relocation-model=pic', '-filetype=obj', str(merged),
                        '-o', str(native)], check=True)
        sink = work / 'sink.c'
        sink.write_text('unsigned long result; void ebpfos_function_output('
                        'unsigned long token, unsigned long value) { result=value; }\n')
        library = work / 'native.so'
        subprocess.run(['clang', '-shared', '-fPIC', str(native), str(sink),
                        '-o', str(library)], check=True)
        native = ctypes.CDLL(str(library))
        native.query.argtypes = [ctypes.c_void_p, ctypes.c_uint64]
        native.query.restype = ctypes.c_uint64
        native.ebpfos_function_entry.argtypes = [ctypes.POINTER(ctypes.c_uint64)]
        result = ctypes.c_uint64.in_dll(native, 'result')
        randoms = random.Random(0)
        values = [0, 1, (1 << 47) - 1, 1 << 47, 1 << 63, (1 << 64) - 1]
        pairs = [(a, b) for a in values for b in values]
        pairs += [(randoms.getrandbits(64), randoms.getrandbits(64)) for _ in range(2048)]
        for address, size in pairs:
            frame = (ctypes.c_uint64 * 12)(address, size)
            assert native.ebpfos_function_entry(frame) == 0
            assert result.value == native.query(address, size)
        print(f'PASS: address analysis and {len(pairs)} native frame differentials; BPF emitted')


if __name__ == '__main__':
    main()
