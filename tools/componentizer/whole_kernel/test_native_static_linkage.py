"""Inlining keeps a static object's actual linkage in ordinary debug data."""
import subprocess

from tests.toolchain import build


def test_native_static_linkage(tmp_path):
    source = tmp_path / 'source.c'
    source.write_text('static inline const unsigned char *table(void){'
        'static const unsigned char bytes[4]={1,3,7,9};return bytes;}\n'
        'unsigned long read_table(unsigned long x){return table()[x&3];}\n')
    subprocess.run(['clang-18', '-O2', '-g', '-gdwarf-5', '-emit-llvm', '-c', source,
        '-o', tmp_path / 'source.bc'], check=True)
    plugin = build('whole_kernel/native_linkage_names.cpp', plugin=True)
    for initial, output in [('source', 'prepared'), ('prepared', 'repeat')]:
        subprocess.run(['opt-18', '-load-pass-plugin=' + str(plugin),
            '-passes=wk-native-linkage-names,verify', tmp_path / (initial + '.bc'),
            '-o', tmp_path / (output + '.bc')], check=True)
    subprocess.run(['llvm-diff-18', tmp_path / 'prepared.bc', tmp_path / 'repeat.bc'], check=True)
    subprocess.run(['llvm-diff-18', tmp_path / 'source.bc', tmp_path / 'prepared.bc', 'read_table'], check=True)
    for version in ['source', 'prepared']:
        subprocess.run(['clang-18', '-c', tmp_path / (version + '.bc'), '-o', tmp_path / (version + '.o')], check=True)
        for section in ['.text', '.rodata.cst4']:
            subprocess.run(['llvm-objcopy-18', '--dump-section=' + section + '=' +
                str(tmp_path / (version + section)), tmp_path / (version + '.o'), '/dev/null'], check=True)
    for section in ['.text', '.rodata.cst4']:
        assert (tmp_path / ('source' + section)).read_bytes() == (tmp_path / ('prepared' + section)).read_bytes()
    debug = subprocess.check_output(['llvm-dwarfdump-18', '--name=bytes', tmp_path / 'prepared.o'], text=True)
    assert 'DW_AT_linkage_name\t("table.bytes")' in debug
