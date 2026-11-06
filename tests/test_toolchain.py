"""Exercise shared helper reuse across source edits with real compiler output."""
import gzip
import os
import re
import shutil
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
    build = toolchain._build

    def retain_local(name, work, target):
        retained = tmp_path / 'artifacts' / target.relative_to('/workspaces/store/toolchain')
        retained.parent.mkdir(parents=True, exist_ok=True)
        return build(name, work, retained)

    monkeypatch.setattr(toolchain, '_build', retain_local)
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
tool(helper-offset-part.o OPT 0 OBJECT NO_LLVM NO_BPF DEFINES OFFSET=2 SOURCES tools/helper.cpp)
add_executable(helper $<TARGET_OBJECTS:helper-part.o-object>)
add_executable(helper-offset $<TARGET_OBJECTS:helper-offset-part.o-object>)
add_dependencies(helper helper-part.o)
add_dependencies(helper-offset helper-offset-part.o)
file(WRITE "${CMAKE_BINARY_DIR}/sdk.json" "{}")
""".replace("@TOOL_FACTORY@", str(Path(toolchain.__file__).with_name("tool.cmake"))))
    return source, nested


def test_nested_header_content_keys_preserve_prior_helpers(monkeypatch, tmp_path):
    source, header = helper_source(monkeypatch, tmp_path)
    tracked, exported = tmp_path / 'tracked', tmp_path / 'exported'
    # Git orders can.h before can/bcm.h using the complete relative path.
    for name in ('tools/can.h', 'tools/can/bcm.h'):
        path = tracked / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('int identity;\n')
    subprocess.run(['git', 'init', '-q', str(tracked)], check=True, capture_output=True)
    subprocess.run(['git', '-C', str(tracked), 'add', 'tools'], check=True)
    shutil.copytree(tracked / 'tools', exported / 'tools')
    assert toolchain.key(source_root=tracked) == toolchain.key(source_root=exported)
    assert toolchain.main(['--target', 'helper', '--target', 'helper-part.o']) == 0
    original = toolchain.path('helper')
    original_object = toolchain.path('helper-part.o')
    assert subprocess.run([original]).returncode == 3
    assert toolchain.path('helper') == original
    assert toolchain.path('helper-part.o') == original_object
    from tools.eval.whole_image import run as compiler
    with monkeypatch.context() as context:
        calls = []
        context.setattr(toolchain, 'path', lambda name, **options: original)
        def failed_build(command, log, environment, *, timeout):
            calls.append(command)
            assert timeout is None
            return 1, 'actual first build failure'
        context.setattr(compiler, 'invoke', failed_build)
        with pytest.raises(RuntimeError, match='actual first build failure'):
            compiler.build_all(tmp_path/'outputs', tmp_path/'logs', 2)
        assert len(calls) == 1
    # Equal sizes and restored nanosecond timestamps defeated the old cache.
    stamp = header.stat()
    header.write_text('#define VALUE 7\n')
    os.utime(header, ns=(stamp.st_atime_ns, stamp.st_mtime_ns))
    changed = toolchain.path('helper')
    assert toolchain.path('helper-part.o') != original_object
    assert changed != original
    assert subprocess.run([changed]).returncode == 7
    assert subprocess.run([original]).returncode == 3
    configured = toolchain.path('helper-offset')
    assert configured != changed
    assert subprocess.run([configured]).returncode == 9
    header.write_text('#define VALUE 3\n')
    assert toolchain.path('helper') == original


def test_edits_after_preprocessing_cannot_change_captured_helper(monkeypatch, tmp_path):
    source, header = helper_source(monkeypatch, tmp_path)
    run = subprocess.run
    edited = False

    def edit_before_compile(command, **options):
        nonlocal edited
        if not edited and '--build' in command:
            header.write_text('#define VALUE 7\n')
            edited = True
        return run(command, **options)

    monkeypatch.setattr(subprocess, 'run', edit_before_compile)
    captured = toolchain.path('helper')
    assert edited
    assert run([captured]).returncode == 3
    changed = toolchain.path('helper')
    assert changed != captured
    assert run([changed]).returncode == 7
    assert run([captured]).returncode == 3


@pytest.mark.guest
def test_content_keyed_helpers_execute_independently_in_kvm(request, monkeypatch, tmp_path):
    from tools.kvm_guest import guest

    image = request.config.getoption('--kernel-image')
    output = request.config.getoption('--guest-results')
    assert image and output
    source, header = helper_source(monkeypatch, tmp_path)
    assert toolchain.main(['--target', 'helper', '--target', 'helper-part.o']) == 0
    original = toolchain.path('helper')
    header.write_text('#define VALUE 7\n')
    changed = toolchain.path('helper')
    assert changed != original
    files = {'original': original, 'changed': changed}
    for binary in [original, changed]:
        libraries = subprocess.check_output(['ldd', binary], text=True)
        for name in re.findall(r'/[^\s()]+', libraries):
            files[name.lstrip('/')] = Path(name)
    guest(tmp_path / 'guest', output, image, files,
          '/original\necho $? > /output/original.rc\n'
          '/changed\necho $? > /output/changed.rc\n'
          '/original\necho $? > /output/original-again.rc\n',
          'helpers', memory_mib=1024, timeout_seconds=180,
          retire_staging=True, require_tsc=False)
    for name, expected in [('original', b'3'), ('changed', b'7'), ('original-again', b'3')]:
        assert gzip.decompress((output / 'helpers' / (name + '.rc.gz')).read_bytes()).strip() == expected

