"""Build and exercise the ELF loader with real compiler output on the host."""
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]


def run(*command):
    return subprocess.run(list(map(str, command)), check=True, capture_output=True,
                          text=True).stdout


def test_elf_program_set(tmp_path):
    binary = tmp_path / 'program-set'
    run('cc', '-std=c11', '-Wall', '-Wextra', '-Werror', '-I' + str(ROOT / 'cmd'),
        ROOT / 'tests/elf-program-set/test.c', '-o', binary)
    run(binary)


def test_component_closure_entrypoints(tmp_path):
    source = ROOT / 'tests/component-closure-entrypoints'
    objects = []
    for name in ('clokvm', 'caller-dispatch'):
        obj = tmp_path / (name + '.bpf.o')
        run('clang-18', '-target', 'bpf', '-D__TARGET_ARCH_x86', '-O2', '-g',
            '-Wall', '-Wextra', '-Werror', '-c', source / (name + '.bpf.c'),
            '-o', obj)
        objects.append(obj)
    symbols = run('readelf', '-sW', objects[0])
    functions = [line.split()[-1] for line in symbols.splitlines()
                 if ' FUNC ' in line and ' UND ' not in line]
    assert {'entry_one', 'entry_two', 'base', 'nested'} <= set(functions)
    binary = tmp_path / 'closure'
    run('cc', '-O1', '-std=c11', '-Wall', '-Wextra', '-Werror',
        '-D__EXPORTED_HEADERS__', '-I' + str(ROOT / 'cmd'),
        source / 'test-closure.c', '-o', binary)
    assert 'COMPONENT_CLOSURE_ENTRYPOINTS_HOST_PASS' in run(binary, *objects)
