#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Generic consumer controls and one host status-transport differential.

The host callees model register/C status surfaces; they are not native Linux
entry tests, KVM execution evidence or verifier admissions.
"""
import argparse
import ctypes
import json
from pathlib import Path
import random
import subprocess


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    root = Path(__file__).resolve().parents[3]
    flags = subprocess.check_output([
        'llvm-config-18', '--cxxflags', '--ldflags', '--libs', '--system-libs'
    ], text=True).split()
    executable = out / 'controls'
    subprocess.run([
        'clang++-18', '-O1', *flags, '-std=c++17',
        '-I' + str(root / 'kernel/tools/lib'),
        '-I' + str(root / 'kernel/tools/include'),
        str(Path(__file__).with_suffix('.cpp')),
        '-l:libbpf.so.1', '-lelf', '-lz', '-o', str(executable)
    ], check=True)
    subprocess.run([executable, out / 'subject'], check=True)
    libraries = []
    for arm in ('before', 'after'):
        obj = out / ('subject-' + arm)
        subprocess.run(['clang-18', '-O2', '-fPIC', '-shared',
                        obj.with_suffix('.bc'), '-o', obj.with_suffix('.so')], check=True)
        library = ctypes.CDLL(str(obj.with_suffix('.so')))
        library.subject.argtypes = [ctypes.POINTER(ctypes.c_uint32), ctypes.c_uint32, ctypes.c_bool]
        library.subject.restype = ctypes.c_int32
        libraries.append(library)
    rng = random.Random(0x535441545553)
    for index in range(4096):
        low = (0, 0xfffffff2, 0x80000000, 0xffffffff)[index % 4] if index < 16 else rng.getrandbits(32)
        word = rng.getrandbits(32) << 32 | low
        value = rng.getrandbits(32)
        selected = bool(index % 2)
        observations = []
        for library in libraries:
            ctypes.c_uint64.in_dll(library, 'status_word').value = word
            ctypes.c_uint64.in_dll(library, 'call_count').value = 0
            destination = ctypes.c_uint32(0)
            result = library.subject(ctypes.byref(destination), value, selected)
            observations.append((result, destination.value,
                                 ctypes.c_uint64.in_dll(library, 'call_count').value))
        expected = (ctypes.c_int32(low).value if selected else 0, value, 1)
        assert observations == [expected, expected], (index, observations, expected)
    summary = dict(controls=49, host_pairs=4096, differences=0,
                   native_linux_entries_executed=0, kvm_execution=False)
    (out / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary))


if __name__ == '__main__':
    main()
