"""A repaired backend must replace stale emission while retaining its IR."""
import csv
import gzip
import json
from pathlib import Path
import struct
import subprocess

import pytest

from tools.aot.census import prepare
from tools.aot.elf import ELF


def immediate(path):
    image = ELF(path, machine=247)
    _, _, section, offset, size = next(f for f in image.functions() if f[1] == 'sample')
    code = image.sections[section].data[offset:offset+size]
    return next(value for op, regs, _, value in struct.iter_unpack('<BBhi', code)
                if op in (0xb4, 0xb7) and regs & 15 == 0)


@pytest.fixture
def inputs(tmp_path):
    census, previous = tmp_path/'records', tmp_path/'previous'
    (census/'rows').mkdir(parents=True)
    (previous/'7').mkdir(parents=True)
    (census/'rows/7.json.gz').write_bytes(gzip.compress(json.dumps(
        dict(id=7, function='sample', compiled=True)).encode()))
    (previous/'preparation.csv').write_text('id,function,status\n7,sample,prepared\n')
    source = tmp_path/'source.c'
    def write(value):
        source.write_text('__attribute__((noinline)) long sample(void) { return '+str(value)+'; }\n'
            '__attribute__((section("component/sample"))) long __wk_load_test(void *ctx) '
            '{ return sample(); }\n')
    write(1)
    subprocess.run(['clang-18', '-target', 'bpf', '-O2', '-g', '-fstack-size-section',
                    '-c', source, '-o', previous/'7/program.o'], check=True)
    write(42)
    subprocess.run(['clang-18', '-target', 'bpf', '-O2', '-g', '-emit-llvm',
                    '-c', source, '-o', previous/'7/load.bc'], check=True)
    (previous/'7/source.bc').write_bytes((previous/'7/load.bc').read_bytes())
    native = tmp_path/'native.o'
    subprocess.run(['clang-18', '-O2', '-ffunction-sections', '-c', source, '-o', native], check=True)
    return census, previous, native


@pytest.mark.parametrize('refresh_symbols', [False, True])
def test_reemit_uses_retained_ir_even_when_packaging_is_unchanged(tmp_path, inputs, refresh_symbols):
    census, previous, native = inputs
    compiler = tmp_path/'unchanged-packager'
    compiler.write_text('#!/bin/sh\nexit 3\n')
    compiler.chmod(0o755)
    retained = tmp_path/'retained'
    prepare(census, native, retained, compiler, 'llc-18', jobs=1, reuse_prepared=previous)
    assert immediate(retained/'7/program.o') == 1
    output = tmp_path/'reemit'
    prepare(census, native, output, compiler, 'llc-18', jobs=1,
            reuse_prepared=previous, refresh_symbols=refresh_symbols, reemit_codegen=True)
    assert immediate(output/'7/program.o') == 42
    assert immediate(previous/'7/program.o') == 1
    assert (output/'7/load.bc').resolve() == (previous/'7/load.bc').resolve()
    assert not (output/'7/program.o').is_symlink()


def test_backend_failure_does_not_reuse_old_success(tmp_path, inputs):
    census, previous, native = inputs
    backend = tmp_path/'rejecting-backend'
    backend.write_text('#!/bin/sh\nexit 8\n')
    backend.chmod(0o755)
    output = tmp_path/'rejected'
    prepare(census, native, output, 'unused-packager', backend, jobs=1,
            reuse_prepared=previous, reemit_codegen=True)
    assert json.loads((output/'entries.json').read_text()) == []
    assert (output/'export/image.tsv').read_text() == ''
    row = next(csv.DictReader((output/'preparation.csv').open()))
    assert row['status'] == 'codegen_failed' and row['error'] == '8'
    assert not (output/'7/program.o').exists()


def test_boot_reemit_owns_outputs_and_survives_producer_retirement(tmp_path):
    import shutil
    from tools.aot.reemit import reemit
    prepared, output = tmp_path/'producer', tmp_path/'recompiled'
    unit = prepared/'17'
    unit.mkdir(parents=True)
    ir = 'define i32 @boot() { ret i32 7 }\n'
    (unit/'load.bc').write_text(ir)
    (unit/'source.bc').write_text(ir)
    (unit/'program.o').write_bytes(b'original producer object')
    entries = [dict(target='boot', object=str(unit/'program.o'), program='boot', tier='auto'),
               dict(target='resident', object='unused', program='resident', tier='auto')]
    (prepared/'entries.json').write_text(json.dumps(entries))
    source, native = tmp_path/'native.c', tmp_path/'native.o'
    source.write_text('__attribute__((section(".init.text"))) int boot(void) { return 7; } '
                      'int resident(void) { return 3; }')
    subprocess.run(['clang-18', '-c', str(source), '-o', str(native)], check=True)
    results = reemit(prepared, native, {}, '/usr/bin/llc-18', output, jobs=1)
    assert len(results) == 1 and results[0][0]['rc'] == 0
    assert (unit/'program.o').read_bytes() == b'original producer object'
    assert [f[1] for f in ELF(output/'17/program.o', machine=247).functions()] == ['boot']
    # A stale retained backend input must not survive a second emission.
    (output/'17/compiled.o').write_bytes(b'stale backend bytes')
    reemit(prepared, native, {}, '/usr/bin/llc-18', output, jobs=1)
    assert not (output/'17/compiled.o').exists()
    shutil.rmtree(prepared)
    assert (output/'17/load.bc').read_text() == ir


def test_cross_filesystem_pin_retains_a_runnable_tool_after_producer_retirement(tmp_path, monkeypatch):
    import errno
    import os
    import shutil
    import sys
    from tools.aot import reemit
    producer = tmp_path/'producer'
    producer.mkdir()
    tool = producer/'tool'
    tool.write_text('#!/bin/sh\nprintf "retained tool runs\\n"\n')
    tool.chmod(0o755)
    output = tmp_path/'retained-tool'
    def cross_device(*args):
        raise OSError(errno.EXDEV, 'different filesystems')
    with monkeypatch.context() as patch:
        patch.setattr(reemit.os, 'link', cross_device)
        reemit.pin(tool, output)
    shutil.rmtree(producer)
    assert subprocess.check_output([output]) == b'retained tool runs\n'
    # Publishing a rebuilt backend must retain the old tool's inode/bytes,
    # including ordinary hardlinked profiles still used by another run.
    frozen = tmp_path/'frozen-tool'
    reemit.pin(output, frozen)
    build, commands = tmp_path/'build', tmp_path/'commands'
    build.mkdir()
    commands.mkdir()
    (build/'bpf-codegen').write_text('#!/bin/sh\nprintf "rebuilt backend runs\\n"\n')
    (build/'bpf-codegen').chmod(0o755)
    cmake = commands/'cmake'
    cmake.write_text('#!/bin/sh\nexit 0\n')
    cmake.chmod(0o755)
    root = Path(__file__).resolve().parents[2]
    subprocess.run([sys.executable, root/'tools/compiler.py', 'whole-kernel',
                    'build-native-backend', output, 'auto', build, '1'], check=True,
                   env={**os.environ, 'PATH': str(commands)+os.pathsep+os.environ['PATH']})
    assert subprocess.check_output([output]) == b'rebuilt backend runs\n'
    assert subprocess.check_output([frozen]) == b'retained tool runs\n'
