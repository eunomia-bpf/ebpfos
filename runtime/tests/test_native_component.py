"""Real LLVM/libbpf controls for source receipt to component object packaging."""
import json
import os
from pathlib import Path
import subprocess

import pytest

from runtime.link.component_version import ComponentVersion, build_library

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture(scope='module')
def packager(tmp_path_factory):
    work = tmp_path_factory.mktemp('native-component')
    tool = work/'packager'
    kernel = Path(os.environ.get('RT_COMPONENT_SDK', str(ROOT/'kernel')))
    subprocess.run(['python3', ROOT/'tools/compiler.py', 'component-link',
                    'build-native-component', tool], env=dict(os.environ, KERNEL_SRC=str(kernel)), check=True)
    library = build_library(work/'library', kernel_source=kernel)
    return tool, library


def package(packager, tmp_path, entries):
    tool, library = packager
    component = dict(id='operations:example_ops', members=['first', 'second'],
                     entry_points=['first', 'second'],
                     operations_tables=[dict(symbol='example_ops', path='')],
                     bindings=[dict(table='example_ops', slot='0', function='first'),
                               dict(table='example_ops', slot='1', function='second')])
    (tmp_path/'component.json').write_text(json.dumps(component))
    (tmp_path/'versions.json').write_text(json.dumps(dict(module='source_version', versions=[dict(entries=entries)])))
    result = subprocess.run([tool, tmp_path/'component.json', tmp_path/'versions.json', tmp_path/'version.bc'], capture_output=True)
    return component, library, result


def test_compiler_receipt_becomes_complete_native_object_and_map(packager, tmp_path):
    component, library, result = package(packager, tmp_path, [dict(source=n, target='renamed_'+n) for n in ['second', 'first']])
    assert result.returncode == 0, result.stderr
    subprocess.run(['llc-18', '-march=bpf', '-mcpu=v3', '-filetype=obj', tmp_path/'version.bc', '-o', tmp_path/'version.o'], check=True)
    with ComponentVersion(component, tmp_path/'version.o', library=library) as version:
        assert version.programs() == [dict(member='first', fd=-1), dict(member='second', fd=-1)]
        assert version.tables() == [dict(name='example_ops', fd=-1)]


def test_partial_compiler_receipt_cannot_make_a_component(packager, tmp_path):
    _, _, result = package(packager, tmp_path, [dict(source='first', target='renamed_first')])
    assert result.returncode != 0
    assert b'incomplete native component member set' in result.stderr
    assert not (tmp_path/'version.bc').exists()


def test_native_internal_members_do_not_get_descriptor_programs(packager, tmp_path):
    tool, library = packager
    component, _, result = package(packager, tmp_path, [dict(source=n, target='renamed_'+n) for n in ['second', 'first']])
    component['entry_points'] = ['first']
    component['operations_tables'] = []
    component['bindings'] = []
    (tmp_path/'component.json').write_text(json.dumps(component))
    subprocess.run([tool, tmp_path/'component.json', tmp_path/'versions.json', tmp_path/'version.bc'], check=True)
    subprocess.run(['llc-18', '-march=bpf', '-mcpu=v3', '-filetype=obj', tmp_path/'version.bc', '-o', tmp_path/'version.o'], check=True)
    with ComponentVersion(component, tmp_path/'version.o', library=library) as version:
        assert version.programs() == [dict(member='first', fd=-1)]
        assert version.verification()['native_members'] == 2
        assert version.verification()['static_members'] == 0


def test_private_lowering_helper_closure_stays_in_object(packager, tmp_path):
    tool, _ = packager
    component = dict(id='function:entry', members=['entry'], entry_points=['entry'])
    (tmp_path/'component.json').write_text(json.dumps(component))
    source = tmp_path/'input.ll'
    source.write_text('''target triple = "bpf"
define i64 @entry(i64 %x) section "component/entry" {
 %result = call i64 @lowered_helper(i64 %x)
 ret i64 %result
}
define private i64 @lowered_helper(i64 %x) noinline {
 %result = call i64 @lowered_leaf(i64 %x)
 ret i64 %result
}
define private i64 @lowered_leaf(i64 %x) noinline {
 %result = add i64 %x, 17
 ret i64 %result
}
define internal i64 @unrelated_private(i64 %x) { ret i64 %x }
define i64 @other_component(i64 %x) { ret i64 %x }
''')
    output = tmp_path/'output.bc'
    subprocess.run([tool, '--ir', tmp_path/'component.json', source, output], check=True)
    text = subprocess.check_output(['llvm-dis-18', output, '-o', '-'], text=True)
    assert 'define internal i64 @lowered_helper(' in text
    assert 'define internal i64 @lowered_leaf(' in text
    assert '!DISubprogram(name: \"lowered_helper\"' in text
    assert '!DISubprogram(name: \"lowered_leaf\"' in text
    assert 'define internal i64 @unrelated_private(' not in text
    assert 'define i64 @other_component(' not in text
    obj = tmp_path/'output.o'
    subprocess.run(['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', output, '-o', obj], check=True)
    symbols = subprocess.check_output(['llvm-nm-18', '--undefined-only', obj], text=True)
    assert 'lowered_helper' not in symbols and 'lowered_leaf' not in symbols
    defined = subprocess.check_output(['llvm-nm-18', '--defined-only', obj], text=True)
    assert 'lowered_helper' in defined and 'lowered_leaf' in defined
