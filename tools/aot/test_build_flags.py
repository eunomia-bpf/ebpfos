"""Native capture uses the current producer; relinking reuses its compiler flags."""
from tools.aot.build import compiler_flags


def test_external_pass_also_runs_current_entry_producer(tmp_path):
    external, current = tmp_path/'external.so', tmp_path/'lto-sections.so'
    flags = compiler_flags(tmp_path, external, current, False)
    assert '-fpass-plugin='+str(external) in flags
    assert '-fpass-plugin='+str(current) in flags
    assert compiler_flags(tmp_path, external, current, True) == flags


def test_old_relink_keeps_native_capture_flags(tmp_path):
    external, current = tmp_path/'external.so', tmp_path/'lto-sections.so'
    current.touch()
    assert compiler_flags(tmp_path, external, current, True) == \
        '-ffunction-sections -fpass-plugin='+str(external)
    assert not (tmp_path/'native-kcflags.txt').exists()
