"""Detached Native storage keeps symbol relocations until actual loading."""
import json
import os
import subprocess

from runtime.link.components import Components
from runtime.link.image_source import compile_components
from tests.toolchain import build


def test_native_storage_image(tmp_path):
    source = tmp_path / 'source.c'
    source.write_text('static unsigned long target=7;\n'
                      'unsigned long read_native(void){return *(volatile unsigned long *)&target;}\n'
                      'int main(void){return read_native();}\n')

    def run(argv, **kwargs):
        return subprocess.run(list(map(str, argv)), capture_output=True,
                              check=True, **kwargs)

    native, types, image, ir = (tmp_path / name for name in
                              ['native', 'native.btf', 'image', 'source.bc'])
    run(['clang-18', '-O1', '-g', '-gdwarf-5', '-no-pie', source, '-o', native])
    run([build('native_set/test_runtime_capture_storage.cpp'), native, 'static', types])
    run(['llvm-objcopy-18', '--add-section=.BTF=' + str(types), native, image])
    run(['clang-18', '-O1', '-g', '-emit-llvm', '-c', source, '-o', ir])
    catalog = Components(dict(components=[dict(id='function:read_native',
        members=['read_native'], entry_points=['read_native'], replaceable=True)]))
    options = dict(extractor=build('whole_kernel/trusted_component.cpp'),
        lowering=['opt-18', '-load-pass-plugin=' + str(build('plan/x86_ir_pass.cpp', plugin=True)),
                  '-passes=p-x86-lower,verify', '{input}', '-o', '{output}'],
        storage=['opt-18', '-load-pass-plugin=' + str(build(
            'native_set/kernel_global_storage_pass.cpp', plugin=True)),
            '-passes=ebpfos-native-kernel-globals,verify', '{input}', '-o', '{output}'],
        driver=build('whole_kernel/batch_driver.cpp'),
        packager=build('component_link/native_component.cpp'), codegen='llc-18',
        environment={'EBPFOS_TYPE_BTF': str(types), 'EBPFOS_NATIVE_IMAGE': ''})
    entries, refused = compile_components(catalog, ir, tmp_path / 'detached', **options)
    assert not refused and len(entries) == 1
    bindings = json.loads((tmp_path / 'detached/component-0/storage.log').read_text())
    assert any(row.get('symbol') == 'target' and row['status'] == 'ambiguous static allocation'
               for row in bindings['bindings'])
    assert any(row.get('symbol') == 'target' and row['status'] == 'native symbol relocation'
               for row in bindings['bindings'])
    # The compiler emits the unresolved Native reference. It must not replace
    # that allocation with a private object or predict the loader's verdict.
    symbols = run(['llvm-readelf-18', '-s', entries[0]['object']]).stdout.decode()
    target = [line.split() for line in symbols.splitlines() if line.split()[-1:] == ['target']]
    assert len(target) == 1 and target[0][-2] == 'UND'
    entries, refused = compile_components(catalog, ir, tmp_path / 'complete',
                                         native_image=image, **options)
    assert not refused and len(entries) == 1
    bindings = json.loads((tmp_path / 'complete/component-0/storage.log').read_text())
    assert any(row.get('symbol') == 'target' and row['status'] == 'typed kernel symbol'
               for row in bindings['bindings'])
    assert entries[0]['tier'] == 'auto'  # The real load decides its tier.
    # A wrong source type must not acquire the matched typed binding.
    # Keep the source type and unresolved relocation for the actual loader.
    plugin = build('native_set/kernel_global_storage_pass.cpp', plugin=True)
    text = run(['llvm-dis-18', ir, '-o', '-']).stdout.decode()
    mismatch = tmp_path / 'mismatch.ll'
    mismatch.write_text(text.replace('@target = internal global i64',
                                     '@target = internal global i32'))
    result = subprocess.run(['opt-18', '-load-pass-plugin=' + str(plugin),
        '-passes=ebpfos-native-kernel-globals,verify', str(mismatch), '-o',
        str(tmp_path / 'mismatch.bc')], capture_output=True,
        env={**os.environ, 'EBPFOS_TYPE_BTF': str(types), 'EBPFOS_NATIVE_IMAGE': str(image)})
    assert result.returncode == 0 and b'physical layout mismatch' in result.stdout
    bindings = json.loads(result.stdout)
    assert any(row.get('symbol') == 'target' and row['status'] == 'native symbol relocation'
               for row in bindings['bindings'])
    assert not any(row.get('symbol') == 'target' and row['status'] == 'typed kernel symbol'
                   for row in bindings['bindings'])
    lowered = run(['llvm-dis-18', tmp_path / 'mismatch.bc', '-o', '-']).stdout.decode()
    assert '@target = external global i32, section ".ksyms"' in lowered
