"""Source sections survive extraction, BPF emission and JIT collection."""
import subprocess

from tests.toolchain import build


FAMILIES = ('.init.text', '.exit.text', '.ref.text', '.noinstr.text', '.custom.text')






def prepare_fixture(folder):
    source = folder/'source.c'
    source.write_text('\n'.join(
        f'__attribute__((section("{family}"), noinline)) long body_{index}(long x) {{return x+{index+1};}}'
        for index, family in enumerate(FAMILIES)))
    native, bitcode = folder/'native.o', folder/'source.bc'
    subprocess.run(['clang-18', '-O2', '-g', '-ffunction-sections', '-c', source, '-o', native], check=True)
    subprocess.run(['clang-18', '-target', 'bpf', '-O2', '-g', '-emit-llvm', '-c',
                    source, '-o', bitcode], check=True)
    units = folder/'units'
    units.mkdir()
    subprocess.run([build('whole_kernel/split.cpp'), '--input='+str(bitcode), '--out='+str(units)], check=True)
    entries = []
    for path in sorted(units.glob('*.bc')):
        text = subprocess.check_output(['llvm-dis-18', path, '-o', '-'], text=True)
        name = next(f'body_{i}' for i in range(len(FAMILIES)) if f'define dso_local i64 @body_{i}(' in text)
        load, obj = path.with_suffix('.load.bc'), path.with_suffix('.o')
        subprocess.run([build('../aot/census_unit.cpp'), path, name, load], check=True)
        subprocess.run(['llc-18', '-mtriple=bpf', '-mcpu=v3', '-stack-size-section',
                        '-filetype=obj', load, '-o', obj], check=True)
        entries.append(dict(object=str(obj), program='__wk_load_test', target=name, tier='auto'))
    return native, entries
