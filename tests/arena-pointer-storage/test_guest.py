"""Run the upstream arena storage probe with a prepared BPF instruction file."""
import argparse
from pathlib import Path
import shutil
import subprocess

import pytest

from tools.kvm_guest import run_test as run


@pytest.mark.guest
def test_arena_storage(request, tmp_path, guest_arguments):
    parser = argparse.ArgumentParser()
    parser.add_argument('--operation', type=Path, required=True)
    parser.add_argument('--out', type=Path)
    parser.add_argument('--probe-source', type=Path, default=Path(__file__).parent / 'probe.c')
    parser.add_argument('--expected-marker', default='ARENA_POINTER_STORAGE_EXECUTION_PASS')
    args = parser.parse_args(guest_arguments)
    root = Path(__file__).resolve().parents[2]
    headers = tmp_path / 'include/linux'
    headers.mkdir(parents=True)
    shutil.copy2(root / 'kernel/include/uapi/linux/bpf.h', headers / 'bpf.h')
    binary = tmp_path / 'probe'
    subprocess.run(['cc', '-Os', '-nostdlib', '-static', '-Wall', '-Wextra', '-Werror',
                    '-include', str(root / 'kernel/tools/include/nolibc/nolibc.h'),
                    '-I' + str(headers.parent), str(args.probe_source),
                    '-lgcc', '-o', str(binary)], check=True, capture_output=True)
    text = run(request, tmp_path, {'probe': binary, 'operation.bin': args.operation},
               '/bin/probe /bin/operation.bin')
    assert args.expected_marker in text
