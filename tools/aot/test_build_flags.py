"""Native capture uses the current producer; relinking reuses its compiler flags."""
from tools.aot import build
from tools.aot.build import compiler_flags
import subprocess
import pytest
from tools.aot.elf import ELF


def test_external_pass_also_runs_current_entry_producer(tmp_path):
    external, current = tmp_path/'external.so', tmp_path/'lto-sections.so'
    flags = compiler_flags(tmp_path, external, current, False)
    assert '-fpass-plugin='+str(external) in flags
    assert '-fpass-plugin='+str(current) in flags
    assert '-Xclang '+str(tmp_path/'source-declarations.so') in flags
    assert '-Xclang abi-types' in flags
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


@pytest.mark.parametrize('other_config', [False, True])
def test_retained_native_link_does_not_rebuild_its_unused_archives(tmp_path, monkeypatch, other_config):
    source, work, inputs = (tmp_path/name for name in ('source', 'build', 'inputs'))
    for path in (source, work, inputs):
        path.mkdir()
    (work/'.config').write_text('CONFIG_LTO_CLANG_FULL=y\n')
    config = work/'.config'
    if other_config:
        config = inputs/'kernel.config'
        config.write_bytes((work/'.config').read_bytes())
        (work/'.config').write_text('CONFIG_LTO_CLANG_FULL=y\nCONFIG_NET=y\n')
    (work/'linker.lds').write_text('cached native linker layout\n')
    code = tmp_path/'native.c'
    code.write_text('long original(long x) { return x+7; }\n')
    subprocess.run(['clang-18', '-ffunction-sections', '-c', code,
                    '-o', inputs/'native.o'], check=True)
    # These native archives belong to another saved producer. Rebuilding any
    # of them is an error: the retained native.o supplies the final link.
    (work/'.vmlinux.o.cmd').write_text('savedcmd_vmlinux.o := ld -r -o vmlinux.o '
        '--whole-archive vmlinux.a --no-whole-archive '+str(work/'support.a')+' direct.o\n')
    # Kbuild makes the boot image depend on vmlinux. Independent recipes for
    # both goals would copy to vmlinux concurrently under the real -j build.
    (source/'Makefile').write_text('''
# Like Kbuild, re-exec once to establish --no-print-directory. GNU Make
# deliberately does not inherit -o into that recursive invocation.
ifeq ($(filter --no-print-directory,$(MAKEFLAGS)),)
.PHONY: recursive
$(MAKECMDGOALS): recursive ;
recursive:
	$(MAKE) --no-print-directory -f '''+str(source/'Makefile')+''' $(MAKECMDGOALS)
else
.PHONY: outputmakefile olddefconfig FORCE bzImage vmlinux .
olddefconfig:
	@test "$(shell cat $(O)/.config)" = CONFIG_LTO_CLANG_FULL=y
outputmakefile:
	@echo 'include '''+str(source/'Makefile')+''' ' > "$(O)/Makefile"
.: FORCE
	@echo 'unused native frontend visited' >&2
	@false
linker.lds: .
vmlinux.a support.a direct.o: FORCE
	@echo 'unused native archive rebuilt' >&2
	@false
vmlinux.o: vmlinux.a support.a direct.o
	$(LD) -r -o vmlinux.o vmlinux.a support.a direct.o
vmlinux: vmlinux.o linker.lds
	@cp vmlinux.o "$(O)/vmlinux"
bzImage: vmlinux
	@mkdir -p "$(O)/arch/x86/boot"
	@echo boot > "$(O)/arch/x86/boot/bzImage"
endif
''')
    monkeypatch.setattr(build, 'wait_for_guest_memory', lambda: None)
    build.build(source, work, inputs, config, link_only=True)
    assert (inputs/'kernel.config').read_text() == 'CONFIG_LTO_CLANG_FULL=y\n'
    assert {name for _, name, _, _, _ in ELF(inputs/'aot.vmlinux').functions()} == {'original'}
