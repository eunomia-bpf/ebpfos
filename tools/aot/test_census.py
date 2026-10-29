"""AOT packaging keeps boot bodies and their native call operands intact."""
import subprocess
import json

from tests.toolchain import build
from tools.aot.frames import frames


def test_boot_body_and_native_call_survive_packaging(tmp_path):
    source = tmp_path/'boot.c'
    source.write_text('''
extern long callee(long, long, long, long, long, long);
__attribute__((section(".init.text"), noinline))
long boot(long a, long b, long c, long d, long e, long f) {
    return callee(a + 1, b + 2, c + 3, d + 4, e + 5, f + 6);
}
''')
    before, after = tmp_path/'before.bc', tmp_path/'after.bc'
    subprocess.run(['clang-18', '-target', 'bpf', '-O2', '-g', '-emit-llvm', '-c',
                    source, '-o', before], check=True)
    subprocess.run([build('../aot/census_unit.cpp'), before, 'boot', after], check=True)
    text = subprocess.check_output(['llvm-dis-18', after, '-o', '-'], text=True)
    assert 'section ".ksyms"' in text
    assert 'section "component/boot"' in text
    for name, path in [('before', before), ('after', after)]:
        subprocess.run(['llvm-extract-18', '--func=boot', path, '-o',
                        tmp_path/(name+'.root.bc')], check=True)
    subprocess.run(['llvm-diff-18', tmp_path/'before.root.bc',
                    tmp_path/'after.root.bc'], check=True)


def test_compiler_frame_records_match_llvm_reader(tmp_path):
    source = tmp_path/'frames.c'
    source.write_text('''
__attribute__((noinline)) long helper(long x) {
    volatile char local[96]; local[3] = x; return local[3];
}
long entry(long x) {
    volatile char local[32]; local[5] = x; return helper(local[5]);
}
''')
    obj = tmp_path/'frames.o'
    subprocess.run(['clang-18', '-target', 'bpf', '-O2', '-g', '-fstack-size-section',
                    '-c', source, '-o', obj], check=True)
    records = json.loads(subprocess.check_output(
        ['llvm-readelf-18', '--elf-output-style=JSON', '--stack-sizes', obj]))[0]['StackSizes']
    expected = {name: row['Entry']['Size'] for row in records for name in row['Entry']['Functions']}
    assert frames(obj) == expected
