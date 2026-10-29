"""The component scope reader retains every member's own assumptions."""
import json
import subprocess

from tests.toolchain import build
from runtime.link.image import compile_trusted


def test_component_scope_records(tmp_path):
    source = tmp_path/'component.c'
    source.write_text('long first(long x){return x+1;} long second(long x){return x+2;}')
    ir, obj, btf = (tmp_path/name for name in ('component.bc', 'component.o', 'image.btf'))
    subprocess.run(['clang-18', '-target', 'bpf', '-g', '-O2', '-emit-llvm',
                    '-c', source, '-o', ir], check=True)
    subprocess.run(['llc-18', '-filetype=obj', ir, '-o', obj], check=True)
    subprocess.run(['llvm-objcopy-18', '--dump-section', '.BTF='+str(btf), obj], check=True)
    tool = build('scope/arguments.cpp')
    records = [json.loads(line) for line in subprocess.check_output(
        [tool, '--component-records', btf, ir], text=True).splitlines()]
    assert {r['function'] for r in records} == {'first', 'second'}
    assert all(r['scope_body_without_narrowing'] and not r['D_candidate'] for r in records)
    # An absent source-policy record stays absent; scalar body classification
    # does not manufacture a declared scope or a verifier admission.
    assert all(r['scope_record_status'] == 'absent' for r in records)


def test_load_caller_uses_native_context_slots(tmp_path):
    source = tmp_path/'slots.c'
    source.write_text('long slots(unsigned char a, unsigned short b, unsigned int c) {return a+b+c;}')
    ir = tmp_path/'slots.bc'
    subprocess.run(['clang-18', '-g', '-O2', '-emit-llvm', '-c', source, '-o', ir], check=True)
    compile_trusted([dict(ir=str(ir), function='slots', target='slots', tier='trusted')],
                    tmp_path/'load', driver=build('whole_kernel/batch_driver.cpp'), codegen='llc-18')
    text = subprocess.check_output(['llvm-dis-18', tmp_path/'load/component-0.load.bc', '-o', '-'], text=True)
    caller = text.split('define i32 @__wk_load_test_0', 1)[1].split('\n}', 1)[0]
    assert caller.count('load volatile i64') == 3
    assert 'i64 8' in caller and 'i64 16' in caller
    assert not any('load volatile i'+str(width)+',' in caller for width in (8, 16, 32))
