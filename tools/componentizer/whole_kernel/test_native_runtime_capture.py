"""Native patch loops supply permanent cells without changing their readers."""
import subprocess
from pathlib import Path
from tests.toolchain import ROOT, build


def test_native_runtime_capture(tmp_path):
    source = ROOT / 'runtime/tests/runtime_constant_fixture.c'
    initial, prepared, repeated = [tmp_path / name for name in ['source.bc', 'prepared.bc', 'repeat.bc']]
    subprocess.run(['clang-18', '-O2', '-g', '-gdwarf-5', '-DP_RUNTIME_UNIT',
                    '-I' + str(ROOT / 'kernel/arch/x86/include'), '-emit-llvm', '-c',
                    str(source), '-o', str(initial)], check=True)
    plugin = build('whole_kernel/native_linkage_names.cpp', plugin=True)
    def prepare(before, after):
        subprocess.run(['opt-18', '-load-pass-plugin=' + str(plugin),
                        '-passes=wk-native-linkage-names,verify', str(before), '-o', str(after)], check=True)
    prepare(initial, prepared)
    prepare(prepared, repeated)
    subprocess.run(['llvm-diff-18', prepared, repeated], check=True)
    subprocess.run(['llvm-diff-18', initial, prepared,
                    'p_runtime_native_word', 'p_runtime_native_shift', 'p_runtime_change_source'], check=True)
    text = subprocess.check_output(['llvm-dis-18', prepared, '-o', '-'], text=True)
    for group, width in [('ptr_p_runtime_value', 'i64'), ('shift_p_runtime_shift', 'i8')]:
        name = '__ebpfos_captured_runtime_' + group
        definition = next(line for line in text.splitlines() if line.startswith('@' + name + ' ='))
        assert 'global ' + width + ' 0' in definition and 'section ".data..ro_after_init"' in definition
        assert '!ebpfos.runtime.native' in definition and '!ebpfos.runtime.capture' in definition
        assert 'store ' + width in text and 'ptr @' + name in text
    assert text.count('getelementptr inbounds i8, ptr') >= 2
    assert '!"bound"' in text and '!"unbound"' not in text


def test_native_unknown_patch_writer_stays_mutable(tmp_path):
    from tools.componentizer.plan.test_runtime_capture import INITIALIZER
    source = tmp_path / 'source.ll'
    source.write_text('target triple = "x86_64-linux-gnu"\n' + INITIALIZER +
        INITIALIZER[INITIALIZER.index('define'):].replace('@initialize', '@other').replace(
            'ptr %cursor, i64 1', 'ptr %cursor, i64 2'))
    output = tmp_path / 'prepared.bc'
    plugin = build('whole_kernel/native_linkage_names.cpp', plugin=True)
    subprocess.run(['opt-18', '-load-pass-plugin=' + str(plugin), '-passes=wk-native-linkage-names,verify',
                    str(source), '-o', str(output)], check=True)
    text = subprocess.check_output(['llvm-dis-18', output, '-o', '-'], text=True)
    definition = next(line for line in text.splitlines() if line.startswith('@__ebpfos_captured_runtime_ptr_value ='))
    assert 'section ".data.ebpfos.runtime.capture.unbound"' in definition
    assert '!"unbound"' in text


def test_source_lowering_preserves_native_runtime_patch_loop(tmp_path):
    from tools.componentizer.plan.test_runtime_capture import INITIALIZER
    source = tmp_path/'source.ll'
    source.write_text('target triple = "x86_64-linux-gnu"\n'+INITIALIZER)
    native, lowered = tmp_path/'native.bc', tmp_path/'lowered.bc'
    plugin = build('whole_kernel/native_linkage_names.cpp', plugin=True)
    subprocess.run(['opt-18', '-load-pass-plugin='+str(plugin),
                    '-passes=wk-native-linkage-names,verify', source, '-o', native], check=True)
    plugin = build('plan/x86_ir_pass.cpp', plugin=True)
    subprocess.run(['opt-18', '-load-pass-plugin='+str(plugin),
                    '-passes=p-x86-lower,verify', native, '-o', lowered], check=True)
    # Native preparation already inserted the capture store. Lowering the
    # source must keep that store AND the original patch loop, unchanged.
    subprocess.run(['llvm-diff-18', native, lowered, 'initialize'], check=True)
    text = subprocess.check_output(['llvm-dis-18', lowered, '-o', '-'], text=True)
    assert '!"bound"' in text and '!"unbound"' not in text
