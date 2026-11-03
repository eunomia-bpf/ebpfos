"""Constant pools retain layout, pointer relocations and real native link semantics."""
import subprocess
import json
import os

import pytest

from tests.toolchain import build


def pool_codegen():
    compiler = os.environ.get('WK_NATIVE_SEQUENCE_CODEGEN')
    if not compiler:
        pytest.skip('set WK_NATIVE_SEQUENCE_CODEGEN to the shared LLVM BPF backend')
    return compiler











def prepare_source_constant_pool(folder, *, control=False):
    import json
    from tools.aot.census import prepare as package
    from tools.aot.prepare_image_inputs import prepare as bind
    source = folder/'constant.c'
    source.write_text('static const unsigned long values[]={5,17,31,63};\n'
        '__attribute__((noinline)) unsigned long root(unsigned long n) {'
        'return values[n&3]^(n*13); }\n'+
        ('unsigned long control(unsigned long n){return n+1;}\n' if control else ''))
    native = folder/'native.o'
    subprocess.run(['clang-18', '-O2', '-g', '-ffunction-sections', '-c', source,
                    '-o', native], check=True)
    census = folder/'census'
    unit = census/'7'
    unit.mkdir(parents=True)
    subprocess.run(['clang-18', '-target', 'bpf', '-O1', '-g', '-emit-llvm', '-c',
                    source, '-o', unit/'lowered.bc'], check=True)
    rows = [dict(id='7', function='root', stage='compiled')]
    if control:
        other = census/'6'
        other.mkdir()
        (other/'lowered.bc').hardlink_to(unit/'lowered.bc')
        rows.insert(0, dict(id='6', function='control', stage='compiled'))
    (census/'compilation.json').write_text(json.dumps(rows))
    prepared = folder/'constant-inputs'
    package(census, native, prepared, build('../aot/census_unit.cpp'), '/usr/bin/llc-18', jobs=1)
    bind(prepared, build('../aot/constant_names.cpp'), {}, jobs=1, codegen=pool_codegen())
    return native, prepared
