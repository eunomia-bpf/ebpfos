"""Tools build in their CMake/Ninja folder: Ninja rebuilds only what changed."""
import fcntl
from pathlib import Path
import subprocess

import pytest

from tools import toolchain


def helper_source(monkeypatch, tmp_path):
    monkeypatch.setattr(toolchain, 'ROOT', tmp_path)
    monkeypatch.setattr(toolchain, 'PROJECT', tmp_path)
    monkeypatch.setattr(toolchain, 'HOME', tmp_path / 'cache')
    tools = tmp_path / 'tools'
    tools.mkdir()
    source = tools / 'helper.cpp'
    header = tools / 'value.h'
    nested = tools / 'nested.h'
    source.write_text('#include "value.h"\n#ifndef OFFSET\n#define OFFSET 0\n#endif\nint main() { return VALUE + OFFSET; }\n')
    header.write_text('#include "nested.h"\n')
    nested.write_text('#define VALUE 3\n')
    (tmp_path / 'CMakeLists.txt').write_text("""
cmake_minimum_required(VERSION 3.20)
project(Helper LANGUAGES C CXX)
set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_EXTENSIONS OFF)
set(CMAKE_RUNTIME_OUTPUT_DIRECTORY "${CMAKE_BINARY_DIR}/bin")
foreach(name helper.cpp value.h nested.h)
  configure_file("${CMAKE_SOURCE_DIR}/tools/${name}" "${CMAKE_BINARY_DIR}/source/tools/${name}" COPYONLY)
endforeach()
set(PROJECT_ROOT "${CMAKE_SOURCE_DIR}")
set(TOOL_SOURCE "${CMAKE_BINARY_DIR}/source")
file(MAKE_DIRECTORY "${CMAKE_BINARY_DIR}/bin")
add_custom_target(uapi)
include("@TOOL_FACTORY@")
tool(helper-part.o OPT 0 OBJECT NO_LLVM NO_BPF SOURCES tools/helper.cpp)
add_executable(helper $<TARGET_OBJECTS:helper-part.o-object>)
add_dependencies(helper helper-part.o)
file(WRITE "${CMAKE_BINARY_DIR}/sdk.json" "{}")
""".replace("@TOOL_FACTORY@", str(Path(toolchain.__file__).with_name("tool.cmake"))))
    return source, nested


def test_ninja_rebuilds_only_after_a_change(monkeypatch, tmp_path):
    source, nested = helper_source(monkeypatch, tmp_path)
    built = toolchain.path('helper')
    assert subprocess.run([built]).returncode == 3
    stamp = built.stat().st_mtime_ns
    assert toolchain.path('helper') == built
    assert built.stat().st_mtime_ns == stamp
    (source.parent/'unrelated.py').write_text('unrelated = 1')
    (source.parent/'unrelated.cpp').write_text('int unrelated;')
    assert toolchain.path('helper') == built
    assert built.stat().st_mtime_ns == stamp
    nested.write_text('#define VALUE 7'+chr(10))
    assert toolchain.path('helper') == built
    assert subprocess.run([built]).returncode == 7
    published = tmp_path/'published'
    calls = []
    build_many = toolchain._build_many
    def batch(names, work):
        calls.append(list(names))
        return build_many(names, work)
    monkeypatch.setattr(toolchain, '_build_many', batch)
    assert toolchain.main(['--target', 'helper', '--target', 'helper-part.o',
                           '--output', str(published)]) == 0
    assert calls == [['helper', 'helper-part.o']]
    assert subprocess.run([published/'helper']).returncode == 7
    assert (published/'helper-part.o').is_file()
    # A partial install cannot damage the installed tool or erase evidence.
    before=(published/'helper').read_bytes()
    failed_output=published/'new-helper';failed_output.write_bytes(b'previous install')
    lock = toolchain.HOME/'llvm-bpf/build.lock'

    def failed_copy(source, target):
        # A second configuration must not replace the selected binary mid-copy.
        with lock.open('a') as contender, pytest.raises(BlockingIOError):
            fcntl.flock(contender, fcntl.LOCK_EX | fcntl.LOCK_NB)
        Path(target).write_bytes(b'partial copy')
        raise OSError('interrupted tool copy')
    with monkeypatch.context() as patch:
        patch.setattr(toolchain.shutil,'copy2',failed_copy)
        with pytest.raises(OSError,match='interrupted tool copy'):
            toolchain.install('helper', failed_output)
    with lock.open('a') as contender:
        fcntl.flock(contender, fcntl.LOCK_EX | fcntl.LOCK_NB)
    assert (published/'helper').read_bytes()==before
    assert failed_output.read_bytes()==b'previous install'
    assert any(p.read_bytes()==b'partial copy' for p in published.iterdir() if p.is_file())
    # Exercise the SAME CMake download function, using local file transport.
    download=Path(toolchain.__file__).with_name('download.cmake')
    payload=tmp_path/'download-source';payload.write_bytes(b'complete input')
    target=tmp_path/'downloaded';target.write_bytes(b'previous input')
    script=tmp_path/'download.cmake'
    script.write_text(f'include("{download}")\nebpfos_download("{(tmp_path/"missing").as_uri()}" "{target}")\n')
    failed=subprocess.run(['cmake','-P',script],capture_output=True,text=True)
    assert failed.returncode and 'retained' in failed.stderr
    assert target.read_bytes()==b'previous input'
    partial=list(tmp_path.glob('downloaded.download-*'))
    assert any(p.suffix=='.status' for p in partial)
    retained={p:p.read_bytes() for p in partial}
    script.write_text(f'include("{download}")\nebpfos_download("{payload.as_uri()}" "{target}")\n')
    subprocess.run(['cmake','-P',script],check=True)
    assert target.read_bytes()==payload.read_bytes()
    assert all(p.read_bytes()==content for p,content in retained.items())


def test_build_all_stops_at_the_first_failure(monkeypatch, tmp_path):
    from tools.eval.whole_image import run as compiler
    calls = []
    selected = []
    original_path = toolchain.path
    def locate(name, **options):
        selected.append((name, options))
        return tmp_path/name
    monkeypatch.setattr(toolchain, 'path', locate)
    monkeypatch.setenv('LLVM_BPF_SOURCE', 'foreign-backend')
    for source in (None, str(tmp_path/'selected backend')):
        arguments = ['bpf-codegen'] + (['--bpf-source', source] if source else [])
        assert toolchain.main(arguments) == 0
        assert selected[-1][0] == 'bpf-codegen'
        assert selected[-1][1]['bpf_source'] == (source or 'auto')
    _parallel_arguments(monkeypatch, tmp_path, selected, original_path)
    monkeypatch.setenv('PYTHONPATH', 'record-only-inherited-path')

    def failed_build(command, log, environment, *, timeout):
        calls.append(command)
        assert timeout is None
        assert command[command.index('--jobs')+1] == '2'
        assert environment['PYTHONPATH'] == str(compiler.ROOT) + compiler.os.pathsep + 'record-only-inherited-path'
        return 1, 'actual first build failure'

    monkeypatch.setattr(compiler, 'invoke', failed_build)
    with pytest.raises(RuntimeError, match='actual first build failure'):
        compiler.build_all(tmp_path / 'outputs', tmp_path / 'logs', 2)
    assert len(calls) == 1
    _object_publication_commands(tmp_path)


def _object_publication_commands(root):
    """Expand the production recipe with recording CMake commands, without a build."""
    recipe = Path(toolchain.__file__).with_name('targets.cmake').read_text()
    recipe = recipe.split('# Publish each object with the same incremental copy recipe.\n', 1)[1]
    recipe = recipe.split('\nfind_program(AWK', 1)[0]
    script = root/'object-publication.cmake'
    script.write_text('''set(CMAKE_BINARY_DIR /record-only-build)
set(CMAKE_COMMAND record-only-cmake)
function(add_custom_command)
  file(APPEND "${CMAKE_CURRENT_LIST_DIR}/publication.txt" "command;${ARGV}\\n")
endfunction()
function(add_custom_target)
  file(APPEND "${CMAKE_CURRENT_LIST_DIR}/publication.txt" "target;${ARGV}\\n")
endfunction()
''' + recipe)
    subprocess.run(['cmake', '-P', str(script)], check=True, capture_output=True, text=True)
    expected = []
    for source, name in (('field_authority', 'field-authority'),
                         ('field_authority_load', 'field-authority-load')):
        output = f'/record-only-build/bin/{name}.o'
        object_path = '/record-only-build/CMakeFiles/field-authority-objects.dir/source/tools/componentizer/idioms/' + source + '.c.o'
        expected.extend([
            ';'.join(['command', 'OUTPUT', output, 'COMMAND', 'record-only-cmake', '-E',
                      'copy_if_different', object_path, output, 'DEPENDS',
                      'field-authority-objects', object_path, 'VERBATIM']),
            ';'.join(['target', name+'.o', 'DEPENDS', output]),
        ])
    assert (root/'publication.txt').read_text().splitlines() == expected


def _parallel_arguments(monkeypatch, root, selected, original_path):
    from contextlib import nullcontext
    from unittest.mock import patch
    monkeypatch.setenv('CMAKE_BUILD_PARALLEL_LEVEL', '17')
    for jobs in (None, 5):
        assert toolchain.main(['bpf-codegen', *(['--jobs', str(jobs)] if jobs is not None else [])]) == 0
        assert selected[-1][1].get('jobs') == jobs
    assert toolchain._environment(5)['CMAKE_BUILD_PARALLEL_LEVEL'] == '5'
    assert toolchain._environment()['CMAKE_BUILD_PARALLEL_LEVEL'] == '17'
    for jobs, expected in ((None, '17'), (5, '5')):
        with patch.object(toolchain.subprocess, 'run') as run:
            toolchain._build('record-only', root, jobs=jobs)
            assert run.call_args.kwargs['env']['CMAKE_BUILD_PARALLEL_LEVEL'] == expected
            toolchain._build_many(['record-only', 'peer'], root, jobs=jobs)
            assert run.call_args.kwargs['env']['CMAKE_BUILD_PARALLEL_LEVEL'] == expected
            assert run.call_args.args[0] == ['cmake', '--build', str(root), '--target', 'record-only', 'peer']
        for launcher in (None, '/record-only-ccache', None):
            with patch.object(toolchain, 'CCACHE', launcher), \
                 patch.object(toolchain, 'HOME', root/'metadata-only-toolchain'), \
                 patch.object(Path, 'mkdir'), patch.object(toolchain, 'file_lock', return_value=nullcontext()), \
                 patch.object(toolchain.subprocess, 'run') as configure:
                with toolchain.configured(source_root=root/'source-path', jobs=jobs):
                    pass
            assert configure.call_args.kwargs['env']['CMAKE_BUILD_PARALLEL_LEVEL'] == expected
            arguments = configure.call_args.args[0]
            for language in ('C', 'CXX'):
                assert '-DCMAKE_'+language+'_COMPILER_LAUNCHER='+(launcher or '') in arguments
        with patch.object(toolchain, 'configured', return_value=nullcontext(root)) as configure, \
             patch.object(Path, 'read_text', return_value='{}'), \
             patch.object(toolchain, '_build', return_value=root/'record-only') as build:
            assert original_path('record-only', jobs=jobs) == root/'record-only'
        assert configure.call_args.kwargs.get('jobs') == jobs
        assert build.call_args.kwargs.get('jobs') == jobs
    with patch.object(toolchain, 'configured', return_value=nullcontext(root)) as configure, \
         patch.object(toolchain, '_build_many') as build:
        assert toolchain.main(['--target', 'record-only', '--jobs', '5']) == 0
    assert configure.call_args.kwargs['jobs'] == 5
    assert build.call_args.kwargs['jobs'] == 5
    with patch.object(toolchain, 'configured', return_value=nullcontext(root)) as configure, \
         patch.object(Path, 'read_text', return_value='{}'), \
         patch.object(toolchain, '_build', return_value=root/'record-only') as build, \
         patch.object(toolchain, '_install') as install:
        toolchain.install('record-only', root/'unused-output', jobs=5)
    assert configure.call_args.kwargs['jobs'] == build.call_args.kwargs['jobs'] == 5
    install.assert_called_once_with(root/'record-only', root/'unused-output')


def test_compiler_case_keeps_selected_helper_across_relink(monkeypatch, tmp_path):
    from contextlib import nullcontext
    from tests import toolchain as helpers
    from tests.compiler import run_case

    binary = tmp_path / 'test-whole_kernel-batch_units'
    binary.write_bytes(b'original')
    monkeypatch.setattr(helpers, 'libbpf', lambda: None)
    monkeypatch.setattr(toolchain, '_built_target', lambda name, **kw: nullcontext(tmp_path / name))

    def run(path, arguments):
        option, selected = arguments
        assert option == '--tool'
        replacement = tmp_path / 'relinked'
        replacement.write_bytes(b'next build')
        replacement.replace(binary)
        assert Path(selected).read_bytes() == b'original'

    monkeypatch.setattr(run_case, 'run', run)
    run_case.configured('tools/componentizer/whole_kernel/test_lazy_units.py')
