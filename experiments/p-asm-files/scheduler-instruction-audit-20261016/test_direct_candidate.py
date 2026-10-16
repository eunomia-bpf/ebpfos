#!/usr/bin/env python3
"""Direct native calls retain arguments, results, effects and boundary metadata."""
import argparse
import ctypes
import json
from pathlib import Path
import random
import subprocess


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    work = args.out.resolve()
    work.mkdir(parents=True, exist_ok=True)
    root = Path(__file__).resolve().parents[3]
    source = r'''
#include "experiments/p-asm-files/scheduler-instruction-audit-20261016/direct_candidate.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/Verifier.h"
int main(int argc,char **argv) {
 if(argc!=3)return 2;llvm::LLVMContext c;llvm::SMDiagnostic e;
 auto m=llvm::parseIRFile(argv[1],e,c);if(!m)return 3;
 auto n=ebpfos::native_set::inlineNativeForwarders(*m);llvm::outs()<<n<<'\n';
 if(llvm::verifyModule(*m,&llvm::errs()))return 4;
 std::error_code error;llvm::raw_fd_ostream out(argv[2],error);if(error)return 5;
 llvm::WriteBitcodeToFile(*m,out);
}
'''
    (work/'driver.cpp').write_text(source)
    commands = []

    def run(argv):
        argv = list(map(str, argv))
        result = subprocess.run(argv, capture_output=True, text=True)
        commands.append(dict(argv=argv, rc=result.returncode, stdout=result.stdout, stderr=result.stderr))
        (work/'commands.json').write_text(json.dumps(commands, indent=2)+'\n')
        assert result.returncode == 0, result.stderr
        return result.stdout

    flags = subprocess.check_output(['llvm-config-18', '--cxxflags', '--ldflags',
                                    '--libs', 'all', '--system-libs'], text=True).split()
    run(['clang++-18', '-O1', *flags, '-std=c++17', '-I'+str(root),
         work/'driver.cpp', '-o', work/'direct'])
    ir = '''target triple = "x86_64-pc-linux-gnu"
@effects = global i64 0
@address = global ptr @matching
!0 = !{!"native", !"native", i32 1, i32 2}
!1 = !{!"other", !"other", i32 1, i32 2}
declare !ebpfos.native.entry !0 i64 @native(ptr, i64) section ".ksyms"
declare i64 @unregistered(ptr, i64)
'''
    kinds = ['matching', 'extra_effect', 'changed_argument', 'changed_result', 'missing_metadata',
             'different_metadata', 'not_native', 'two_calls']
    for name in kinds:
        target = 'unregistered' if name == 'not_native' else 'native'
        metadata = '' if name == 'missing_metadata' else ', !ebpfos.native.entry !1' if name == 'different_metadata' else ', !ebpfos.native.entry !0'
        extra = '  store volatile i64 %x, ptr @effects\n' if name == 'extra_effect' else ''
        arg = '9' if name == 'changed_argument' else '%x'
        extra_call = f'  %unused = call i64 @native(ptr %p, i64 %x){metadata}\n' if name == 'two_calls' else ''
        value = '0' if name == 'changed_result' else '%r'
        ir += f'''define i64 @{name}(ptr %p, i64 %x) noinline {{
{extra}{extra_call}  %r = call i64 @{target}(ptr %p, i64 {arg}){metadata}
  ret i64 {value}
}}
define i64 @caller_{name}(ptr %p, i64 %x) {{
  %r = call i64 @{name}(ptr %p, i64 %x)
  ret i64 %r
}}
'''
    (work/'input.ll').write_text(ir)
    assert run([work/'direct', work/'input.ll', work/'output.bc']).strip() == '1'
    after = run(['llvm-dis-18', work/'output.bc', '-o', '-'])
    body = after.split('define i64 @caller_matching', 1)[1].split('\n}', 1)[0]
    assert '@native(' in body and '@matching(' not in body and '!ebpfos.native.entry' in body
    assert '@address = global ptr @matching' in after
    for name in kinds[1:]:
        body = after.split('define i64 @caller_'+name, 1)[1].split('\n}', 1)[0]
        assert '@'+name+'(' in body, name
    (work/'oracle.c').write_text('''#include <stdint.h>
extern uint64_t effects;
uint64_t native(uint64_t *p,uint64_t x) { ++effects;uint64_t old=*p;*p=old+x;return old^x; }
uint64_t unregistered(uint64_t *p,uint64_t x) { return native(p,x); }
''')
    libs = []
    for source, name in [('input.ll', 'before'), ('output.bc', 'after')]:
        run(['clang-18', '-shared', '-fPIC', '-O2', work/source, work/'oracle.c', '-o', work/(name+'.so')])
        libs.append(ctypes.CDLL(str(work/(name+'.so'))))
    rng = random.Random(0x444952454354)
    inputs = [0, 1, (1 << 64)-1]+[rng.getrandbits(64) for _ in range(1024)]
    for name in kinds:
        for lib in libs:
            f = getattr(lib, 'caller_'+name)
            f.argtypes = [ctypes.POINTER(ctypes.c_uint64), ctypes.c_uint64]
            f.restype = ctypes.c_uint64
        for x in inputs:
            values = [ctypes.c_uint64(x ^ 0x123456789abcdef) for _ in libs]
            for lib in libs:
                ctypes.c_uint64.in_dll(lib, 'effects').value = 0
            assert getattr(libs[0], 'caller_'+name)(ctypes.byref(values[0]), x) == getattr(libs[1], 'caller_'+name)(ctypes.byref(values[1]), x)
            assert values[0].value == values[1].value
            assert ctypes.c_uint64.in_dll(libs[0], 'effects').value == ctypes.c_uint64.in_dll(libs[1], 'effects').value
    print(json.dumps(dict(inlined=1, exclusions=7, host_pairs=len(inputs)*len(kinds), differences=0, KVM=False)))


if __name__ == '__main__':
    main()
