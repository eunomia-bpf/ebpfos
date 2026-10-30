"""Native capture uses the current producer; relinking reuses its compiler flags."""
from tools.aot import build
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


def test_native_build_accepts_its_resolved_config_in_place(tmp_path, monkeypatch):
    work, inputs = tmp_path/'build', tmp_path/'inputs'
    work.mkdir()
    config = work/'.config'
    config.write_text('CONFIG_LTO_CLANG_FULL=y\n')
    (work/'arch/x86/boot').mkdir(parents=True)
    (work/'arch/x86/boot/bzImage').write_bytes(b'boot image')
    (work/'vmlinux').write_bytes(b'native ELF')
    monkeypatch.setattr(build, 'compile_pass', lambda *args: None)
    monkeypatch.setattr(build, 'wait_for_guest_memory', lambda: None)
    monkeypatch.setattr(build.subprocess, 'run', lambda *args, **kwargs: None)
    result = build.build(tmp_path/'source', work, inputs, config, native_only=True)
    assert result == {'native_image': str(inputs/'native.bzImage')}
    assert (inputs/'kernel.config').read_bytes() == config.read_bytes()
    assert (inputs/'native.bzImage').read_bytes() == b'boot image'
