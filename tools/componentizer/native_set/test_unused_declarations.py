#!/usr/bin/env python3
"""Check metadata-only versus live native callbacks in a retained source unit.

Usage: test_unused_declarations.py TYPES_SO UNIT_BC NATIVE_SET VMLINUX CALLBACK
This host diagnostic does not claim kernel execution or callback equivalence.
"""
import os
from pathlib import Path
import subprocess
import sys
import tempfile


def main():
    plugin, source, catalog, image, callback = sys.argv[1:]
    environment = dict(os.environ, EBPFOS_NATIVE_SET=str(Path(catalog).resolve()),
                       EBPFOS_TYPE_BTF=str(Path(image).resolve()))
    original = subprocess.check_output(['llvm-dis-18', source, '-o', '-'], text=True)
    assert '@' + callback + '(' in original
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        live = root / 'live.ll'
        live.write_text(original + '\n@__test_live_native_callback = global ptr @' + callback + '\n')
        for name, unit, expected in [('metadata_only', source, True), ('live_address', live, False)]:
            result = subprocess.run(['opt-18', '-load-pass-plugin=' + str(Path(plugin).resolve()),
                                     '-passes=ebpfos-native-set,verify', str(unit),
                                     '-o', str(root / (name + '.bc'))],
                                    env=environment, capture_output=True)
            if (result.returncode == 0) != expected:
                sys.stderr.buffer.write(result.stderr)
                raise AssertionError(name)
            if not expected:
                assert b'source ABI differs from matching-image FUNC_PROTO' in result.stderr
            print(f'{name},expected_accept={int(expected)},pass=1')


if __name__ == '__main__':
    main()
