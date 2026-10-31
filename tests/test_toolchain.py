"""Exercise shared helper reuse across source edits with real compiler output."""
import gzip
import os
import re
from pathlib import Path
import subprocess

import pytest

from tests import toolchain


def helper_source(monkeypatch, tmp_path):
    archive = tmp_path / 'libbpf.a'
    subprocess.run(['ar', 'rcs', archive], check=True)
    monkeypatch.setattr(toolchain, 'libbpf', lambda: archive)
    monkeypatch.setattr(toolchain, 'WORK', tmp_path / 'cache')
    source = tmp_path / 'helper.cpp'
    header = tmp_path / 'value.h'
    nested = tmp_path / 'nested.h'
    source.write_text('#include "value.h"\n#ifndef OFFSET\n#define OFFSET 0\n#endif\nint main() { return VALUE + OFFSET; }\n')
    header.write_text('#include "nested.h"\n')
    nested.write_text('#define VALUE 3\n')
    return source, nested


def test_nested_header_content_keys_preserve_prior_helpers(monkeypatch, tmp_path):
    source, header = helper_source(monkeypatch, tmp_path)
    original = toolchain.build(str(source))
    assert subprocess.run([original]).returncode == 3
    assert toolchain.build(str(source)) == original
    # Equal sizes and restored nanosecond timestamps defeated the old cache.
    stamp = header.stat()
    header.write_text('#define VALUE 7\n')
    os.utime(header, ns=(stamp.st_atime_ns, stamp.st_mtime_ns))
    changed = toolchain.build(str(source))
    assert changed != original
    assert subprocess.run([changed]).returncode == 7
    assert subprocess.run([original]).returncode == 3
    configured = toolchain.build(str(source), defines=('OFFSET=2',))
    assert configured != changed
    assert subprocess.run([configured]).returncode == 9
    header.write_text('#define VALUE 3\n')
    assert toolchain.build(str(source)) == original


def test_edits_after_preprocessing_cannot_change_captured_helper(monkeypatch, tmp_path):
    source, header = helper_source(monkeypatch, tmp_path)
    run = subprocess.run
    edited = False

    def edit_before_compile(command, **options):
        nonlocal edited
        if not edited and any(str(arg).endswith('.ii') for arg in command) and '-E' not in command:
            header.write_text('#define VALUE 7\n')
            edited = True
        return run(command, **options)

    monkeypatch.setattr(subprocess, 'run', edit_before_compile)
    captured = toolchain.build(str(source))
    assert edited
    assert run([captured]).returncode == 3
    changed = toolchain.build(str(source))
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
    original = toolchain.build(str(source))
    header.write_text('#define VALUE 7\n')
    changed = toolchain.build(str(source))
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

