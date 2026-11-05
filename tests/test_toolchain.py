"""Exercise shared helper reuse across source edits with real compiler output."""
import gzip
import os
import re
from pathlib import Path
import subprocess

import pytest

from tools import toolchain


def helper_source(monkeypatch, tmp_path):
    monkeypatch.setattr(toolchain, 'ROOT', tmp_path)
    monkeypatch.setattr(toolchain, 'PROJECT', tmp_path)
    monkeypatch.setattr(toolchain, 'HOME', tmp_path / 'cache')
    source = tmp_path / 'helper.cpp'
    header = tmp_path / 'value.h'
    nested = tmp_path / 'nested.h'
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
  configure_file("${CMAKE_SOURCE_DIR}/${name}" "${CMAKE_BINARY_DIR}/source/${name}" COPYONLY)
endforeach()
set(PROJECT_ROOT "${CMAKE_SOURCE_DIR}")
set(TOOL_SOURCE "${CMAKE_BINARY_DIR}/source")
file(MAKE_DIRECTORY "${CMAKE_BINARY_DIR}/bin")
add_custom_target(uapi)
include("@TOOL_FACTORY@")
tool(helper-part.o OPT 0 OBJECT NO_LLVM NO_BPF SOURCES helper.cpp)
tool(helper-offset-part.o OPT 0 OBJECT NO_LLVM NO_BPF DEFINES OFFSET=2 SOURCES helper.cpp)
add_executable(helper $<TARGET_OBJECTS:helper-part.o-object>)
add_executable(helper-offset $<TARGET_OBJECTS:helper-offset-part.o-object>)
add_dependencies(helper helper-part.o)
add_dependencies(helper-offset helper-offset-part.o)
file(WRITE "${CMAKE_BINARY_DIR}/sdk.json" "{}")
""".replace("@TOOL_FACTORY@", str(Path(toolchain.__file__).with_name("tool.cmake"))))
    return source, nested


def test_nested_header_content_keys_preserve_prior_helpers(monkeypatch, tmp_path):
    source, header = helper_source(monkeypatch, tmp_path)
    original = toolchain.path('helper')
    original_object = toolchain.path('helper-part.o')
    assert subprocess.run([original]).returncode == 3
    assert toolchain.path('helper') == original
    assert toolchain.path('helper-part.o') == original_object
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
          'helpers', memory_mib=2048, timeout_seconds=180,
          retire_staging=True, require_tsc=False)
    for name, expected in [('original', b'3'), ('changed', b'7'), ('original-again', b'3')]:
        assert gzip.decompress((output / 'helpers' / (name + '.rc.gz')).read_bytes()).strip() == expected

