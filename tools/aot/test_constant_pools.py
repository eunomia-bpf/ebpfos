"""Constant pools retain layout, pointer relocations and real native link semantics."""
import subprocess
import json
import os
from pathlib import Path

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
    # Keep actual original data definitions separate from lowered imports.
    # The shared provider index deliberately offers a different definition;
    # the existing root-local source authority must still win.
    (unit/'source.bc').hardlink_to(unit/'lowered.bc')
    ir = subprocess.check_output(['llvm-dis-18', unit/'lowered.bc', '-o', '-'], text=True)
    declaration = '@values = external constant [4 x i64], section ".ksyms"'
    import re
    ir, replaced = re.subn(r'^@values =[^\n]*', declaration, ir, count=1, flags=re.M)
    assert replaced == 1
    lowered = unit/'lowered.ll'; lowered.write_text(ir)
    subprocess.run(['llvm-as-18', lowered, '-o', unit/'imported.bc'], check=True)
    (unit/'imported.bc').replace(unit/'lowered.bc')
    other_source = folder/'other-values.c'
    other_source.write_text('static const unsigned long values[]={99,101,103,107};\n'
        'unsigned long other_values(unsigned long n){return values[n&3];}\n')
    other_ir = folder/'other-values.bc'
    subprocess.run(['clang-18', '-target', 'bpf', '-O1', '-g', '-emit-llvm', '-c',
                    other_source, '-o', other_ir], check=True)
    providers = folder/'providers.json'
    providers.write_text(json.dumps({'values': str(other_ir)}))
    provider_bytes = providers.read_bytes()
    rows = [dict(id='7', function='root', stage='compiled')]
    if control:
        other = census/'6'
        other.mkdir()
        (other/'lowered.bc').hardlink_to(unit/'lowered.bc')
        (other/'source.bc').hardlink_to(unit/'source.bc')
        rows.insert(0, dict(id='6', function='control', stage='compiled'))
    (census/'compilation.json').write_text(json.dumps(rows))
    prepared = folder/'constant-inputs'
    compiler = os.environ.get('SECTION_CENSUS_COMPILER') or build('../aot/census_unit.cpp')
    package(census, native, prepared, compiler, '/usr/bin/llc-18', jobs=1,
            providers=providers)
    assert providers.read_bytes() == provider_bytes
    assert not list(prepared.glob('*/providers.json'))
    names = build('../aot/constant_names.cpp')
    codegen = pool_codegen()
    bind(prepared, names, {}, jobs=1, codegen=codegen)
    entries = json.loads((prepared/'entries.json').read_text())
    objects = [Path(entry['object']) for entry in entries]
    expected = {path: path.read_bytes() for path in objects}
    assert all(not (path.parent/'compiled.o').exists() for path in objects)
    # An interruption after real backend/pool emission must preserve the last
    # complete object. Retrying uses retained LLVM, never old BPF target IDs.
    from tools.aot import prepare_image_inputs
    original_pool = prepare_image_inputs.pool
    def interrupted_pool(*args, **kwargs):
        original_pool(*args, **kwargs)
        raise InterruptedError('pool emission completed before publication')
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(prepare_image_inputs, 'pool', interrupted_pool)
        with pytest.raises(InterruptedError):
            bind(prepared, names, {}, jobs=1, codegen=codegen)
    assert all(path.read_bytes() == data for path, data in expected.items())
    bind(prepared, names, {}, jobs=1, codegen=codegen)
    assert all(path.read_bytes() == data for path, data in expected.items())
    assert all(not (path.parent/'compiled.o').exists() for path in objects)
    # Pool binding is the last IR consumer. Exercise the owning rung's same
    # retirement API, then rebuild the actual downstream plans without IR.
    from tools.eval.measure import retire_build_outputs
    retired = [str(path) for parent, name in ((census, 'source.bc'),
                                             (prepared, 'load.bc'))
               for path in parent.glob('*/'+name)]
    assert retire_build_outputs(dict(build_outputs=retired), folder/'receipts') == retired
    assert all(not Path(path).exists() for path in retired)
    assert (unit/'lowered.bc').exists()
    from runtime.link.image import prepare as prepare_image
    from tools.aot.frames import frames
    from tools.aot.prepare import prepare as prepare_export
    prepare_image(entries, prepared, frame_reader=frames)
    prepare_export(prepared, prepared/'export')
    return native, prepared
