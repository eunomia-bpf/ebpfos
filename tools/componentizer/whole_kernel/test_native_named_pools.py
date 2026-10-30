"""Merged named constants retain local symbols without changing their bytes."""
import ctypes
import ctypes.util
import os
import subprocess

import pytest

from tests.toolchain import ROOT, build


@pytest.fixture
def named_pool(tmp_path):
    fixture = ROOT / 'tools/componentizer/native_set/named_alias_fixture.c'
    source = tmp_path / 'source.c'
    source.write_text(fixture.read_text() + '\nconst char *only_literal(void){return "unrelated literal";}\n')
    subprocess.run(['clang-18', '-O1', '-Xclang', '-disable-llvm-passes', '-g', '-gdwarf-5',
        '-emit-llvm', '-c', source, '-o', tmp_path / 'source.bc'], check=True)
    subprocess.run(['opt-18', '-passes=constmerge,internalize,globaldce',
        '-internalize-public-api-list=alias_step,only_literal', tmp_path / 'source.bc',
        '-o', tmp_path / 'merged.bc'], check=True)
    subprocess.run([build('native_set/test_merged_storage.cpp'), tmp_path / 'merged.bc',
        tmp_path / 'pool.bc'], check=True)
    plugin = build('whole_kernel/native_linkage_names.cpp', plugin=True)
    for initial, output in [('pool', 'prepared'), ('prepared', 'repeat')]:
        subprocess.run(['opt-18', '-load-pass-plugin=' + str(plugin),
            '-passes=wk-native-linkage-names,verify', tmp_path / (initial + '.bc'),
            '-o', tmp_path / (output + '.bc')], check=True)
    return tmp_path


def test_native_named_constant_pools(named_pool):
    tmp_path = named_pool
    subprocess.run(['llvm-diff-18', tmp_path / 'prepared.bc', tmp_path / 'repeat.bc'], check=True)
    subprocess.run(['llvm-diff-18', tmp_path / 'pool.bc', tmp_path / 'prepared.bc',
        'alias_step', 'only_literal'], check=True)
    ir = subprocess.check_output(['llvm-dis-18', tmp_path / 'prepared.bc', '-o', '-'], text=True)
    assert '@__compiler_merged_0 = internal constant' in ir
    assert 'linkageName: "__compiler_merged_0"' in ir
    literal = next(line for line in ir.splitlines()
                   if line.startswith('@') and 'c"unrelated literal\\00"' in line)
    literal_name = literal.split(' ', 1)[0][1:]
    assert ' = internal unnamed_addr constant' in literal
    for version in ['pool', 'prepared']:
        subprocess.run(['clang-18', '-c', tmp_path / (version + '.bc'),
            '-o', tmp_path / (version + '.o')], check=True)
        for section in ['.text', '.rodata']:
            subprocess.run(['llvm-objcopy-18', '--dump-section=' + section + '=' +
                str(tmp_path / (version + section)), tmp_path / (version + '.o'), '/dev/null'], check=True)
    for section in ['.text', '.rodata']:
        assert (tmp_path / ('pool' + section)).read_bytes() == (tmp_path / ('prepared' + section)).read_bytes()
    before = subprocess.check_output(['llvm-nm-18', '--defined-only', tmp_path / 'pool.o'], text=True)
    after = subprocess.check_output(['llvm-nm-18', '--defined-only', tmp_path / 'prepared.o'], text=True)
    assert '__compiler_merged_0' not in before
    assert ' r __compiler_merged_0' in after
    assert f' r {literal_name}' not in before
    assert f' r {literal_name}' in after


@pytest.mark.parametrize('features', ['var', 'var,global_var'])
def test_named_pool_native_btf(named_pool, features):
    encoder = os.environ.get('WK_NATIVE_PAHOLE')
    if not encoder:
        pytest.skip('set WK_NATIVE_PAHOLE to the native encoder under test')
    image, btf = named_pool / 'image', named_pool / 'image.btf'
    subprocess.run(['clang-18', '-nostdlib', '-no-pie', '-Wl,-e,alias_step',
        named_pool / 'prepared.bc', '-o', image], check=True)
    subprocess.run([encoder, '-j1', '--btf_features=' + features,
        '--btf_encode_detached=' + str(btf), image], check=True)
    lib = ctypes.CDLL(ctypes.util.find_library('bpf'))
    lib.btf__parse.argtypes = [ctypes.c_char_p, ctypes.c_void_p]
    lib.btf__parse.restype = ctypes.c_void_p
    lib.libbpf_get_error.argtypes = [ctypes.c_void_p]
    lib.libbpf_get_error.restype = ctypes.c_long
    lib.btf__find_by_name_kind.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_uint]
    lib.btf__find_by_name_kind.restype = ctypes.c_int
    lib.btf__free.argtypes = [ctypes.c_void_p]
    native = lib.btf__parse(os.fsencode(btf), None)
    assert native and not lib.libbpf_get_error(native)
    try:
        pool = lib.btf__find_by_name_kind(native, b'__compiler_merged_0', 14)
        assert (pool > 0) == ('global_var' in features)
        assert lib.btf__find_by_name_kind(native, b'states', 14) < 0
    finally:
        lib.btf__free(native)


def test_external_variable_specification(tmp_path):
    encoder = os.environ.get('WK_NATIVE_PAHOLE')
    if not encoder:
        pytest.skip('set WK_NATIVE_PAHOLE to the native encoder under test')
    source = tmp_path / 'external.cpp'
    source.write_text('struct holder {static unsigned long word asm("word");};'
        'unsigned long holder::word=17;')
    obj, btf = tmp_path / 'external.o', tmp_path / 'external.btf'
    subprocess.run(['clang++-18', '-O1', '-g', '-c', source, '-o', obj], check=True)
    subprocess.run([encoder, '-j1', '--btf_features=var,global_var',
        '--btf_encode_detached=' + str(btf), obj], check=True)
    reader = build('native_set/test_static_storage_vars.cpp')
    names = subprocess.check_output([reader, btf], text=True)
    assert any(line.split('\t')[0] == 'word' for line in names.splitlines())
