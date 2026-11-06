"""Tools build in their CMake/Ninja folder: Ninja rebuilds only what changed."""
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


def test_key_ignores_checkout_location(monkeypatch, tmp_path):
    helper_source(monkeypatch, tmp_path)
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


def test_ninja_rebuilds_only_after_a_change(monkeypatch, tmp_path):
    _, nested = helper_source(monkeypatch, tmp_path)
    built = toolchain.path('helper')
    assert subprocess.run([built]).returncode == 3
    stamp = built.stat().st_mtime_ns
    assert toolchain.path('helper') == built
    assert built.stat().st_mtime_ns == stamp
    nested.write_text('#define VALUE 7\n')
    assert toolchain.path('helper') == built
    assert subprocess.run([built]).returncode == 7


def test_build_all_stops_at_the_first_failure(monkeypatch, tmp_path):
    from tools.eval.whole_image import run as compiler
    calls = []
    monkeypatch.setattr(toolchain, 'path', lambda name, **options: tmp_path / name)

    def failed_build(command, log, environment, *, timeout):
        calls.append(command)
        assert timeout is None
        return 1, 'actual first build failure'

    monkeypatch.setattr(compiler, 'invoke', failed_build)
    with pytest.raises(RuntimeError, match='actual first build failure'):
        compiler.build_all(tmp_path / 'outputs', tmp_path / 'logs', 2)
    assert len(calls) == 1
