"""Compare the shared constant/dynamic overlap lowering with native memmove."""
import gzip
import os
from pathlib import Path
import shlex
import subprocess

import pytest

from tests.toolchain import ROOT
from tools.aot.elf import ELF
from tools.aot.frames import frames
from tools.kvm_guest import guest


@pytest.mark.guest
def test_memory_move(request, tmp_path):
    compiler = os.environ.get('WK_NATIVE_SEQUENCE_CODEGEN')
    plugin = os.environ.get('MEMORY_MOVE_PLUGIN')
    build = os.environ.get('MEMORY_MOVE_KERNEL_BUILD')
    if not all((compiler, plugin, build)):
        pytest.skip('set compiler, memory-loop plugin and prepared kernel build')
    build = Path(build)
    image = request.config.getoption('--kernel-image')
    output = request.config.getoption('--guest-results')
    assert image and output
    output.mkdir(parents=True, exist_ok=True)
    fixture = ROOT/'runtime/tests/fixtures'
    flags = shlex.split(subprocess.check_output(['llvm-config-18', '--cxxflags',
        '--ldflags', '--libs', 'core', 'irreader', 'bitwriter', '--system-libs'], text=True))
    adapter = tmp_path/'retarget'
    subprocess.run(['clang++-18', *flags, '-std=c++17', '-O0',
                    fixture/'inlineasm_retarget.cpp', '-o', adapter], check=True)
    source, lowered, loops = (tmp_path/name for name in ('source.bc', 'lowered.bc', 'loops.bc'))
    subprocess.run(['clang-18', '-x', 'c', '-O2', '-fno-stack-protector',
        '-fno-asynchronous-unwind-tables', '-emit-llvm', '-c',
        fixture/'memory_move.h', '-o', source], check=True)
    subprocess.run([adapter, source, lowered], check=True)
    subprocess.run(['opt-18', '-load-pass-plugin='+plugin,
        '-passes=ebpfos-memory-loops,default<O2>,verify', lowered, '-o', loops], check=True)
    obj = tmp_path/'memory.bpf.o'
    subprocess.run([compiler, '-stack-size-section', loops, '-o', obj], check=True)
    elf = ELF(obj, machine=247)
    functions = list(elf.functions())
    assert len(functions) == 1 and functions[0][1] == 'memory_move_case'
    _, name, section, start, size = functions[0]
    code = tmp_path/'instructions'
    code.write_bytes(elf.sections[section].data[start:start+size])
    frame = frames(obj)[name]
    module = tmp_path/'memory_move_control.c'
    module.symlink_to(ROOT/'runtime/tests/memory_move_control.c')
    (tmp_path/'Makefile').write_text('obj-m += memory_move_control.o\n'
        f'ccflags-y += -I{ROOT/"runtime/tests"}\n')
    subprocess.run(['make', '-C', build, 'LLVM=-18', 'M='+str(tmp_path),
        'KBUILD_EXTRA_SYMBOLS='+str(build/'vmlinux.symvers'), 'modules'], check=True)
    driver = tmp_path/'check'
    subprocess.run(['cc', '-O2', '-static', '-I'+str(ROOT/'kernel/tools/lib'),
        '-I'+str(ROOT/'kernel/tools/include/uapi'), ROOT/'runtime/tests/memory_move_check.c',
        build/'asmjit-libbpf/libbpf.a', '-lelf', '-lz', '-lzstd', '-o', driver], check=True)
    memory = subprocess.check_output(['free', '-g'], text=True)
    (output/'memory.txt').write_text(memory)
    assert int(memory.splitlines()[1].split()[-1]) >= 6
    launch = ('insmod /control.ko > /output/module.stdout 2> /output/module.stderr\n'
        'echo $? > /output/module.rc\n'
        f'/check /instructions {frame} > /output/check.stdout 2> /output/check.stderr\n'
        'echo $? > /output/check.rc\n'
        'rmmod memory_move_control > /output/unload.stdout 2> /output/unload.stderr\n'
        'echo $? > /output/unload.rc\n')
    guest(tmp_path/'guest', output, image.resolve(),
        {'check':driver, 'instructions':code, 'control.ko':tmp_path/'memory_move_control.ko'},
        launch, 'run', memory_mib=2048, timeout_seconds=180, retire_staging=True,
        kernel_args='noapic')
    for name in ('module.rc', 'check.rc', 'unload.rc', 'launch.rc'):
        assert gzip.decompress((output/'run'/(name+'.gz')).read_bytes()).strip() == b'0'
