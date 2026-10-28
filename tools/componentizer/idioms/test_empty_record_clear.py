"""Host source-layout diagnostics; execution evidence is reported separately."""

import subprocess

import tempfile

from pathlib import Path

here = Path(__file__).resolve().parent

root = here.parents[2]


def main():
    global directory, executable, flags
    with tempfile.TemporaryDirectory() as directory:
        executable = Path(directory)/'controls'
        flags = subprocess.check_output(['llvm-config-18', '--cxxflags', '--ldflags', '--libs',
            'core', 'analysis', '--system-libs'], text=True).split()
        subprocess.run(['clang++-18', '-O2', *flags, '-std=c++17',
            '-I'+str(root/'kernel/tools/lib'), '-I'+str(root/'kernel/tools/include'),
            here/'test_empty_record_clear.cpp', '-l:libbpf.so.1', '-lelf', '-lz', '-lzstd',
            '-o', executable], check=True)
        subprocess.run([executable], check=True)
