#!/usr/bin/env python3
"""Object selection does not change a constant member's layout offset."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile


def check(tool):
    plugin = Path(tool).resolve()
    ir = '''
    source_filename = "object_array.c"
    target datalayout = "e-m:e-p:64:64-i64:64-n8:16:32:64-S128"
    %struct.array_state = type { i32, i32, [2 x i32] }
    define void @second(ptr %objects) {
      %p = getelementptr %struct.array_state, ptr %objects, i64 2, i32 1
      store i32 1, ptr %p
      ret void
    }
    define void @previous(ptr %objects) {
      %p = getelementptr %struct.array_state, ptr %objects, i64 -1, i32 1
      store i32 1, ptr %p
      ret void
    }
    define void @dynamic_object(ptr %objects, i64 %index) {
      %p = getelementptr %struct.array_state, ptr %objects, i64 %index, i32 1
      store i32 1, ptr %p
      ret void
    }
    define void @dynamic_first(ptr %objects, i64 %index) {
      %p = getelementptr %struct.array_state, ptr %objects, i64 %index, i32 0
      store i32 1, ptr %p
      ret void
    }
    define void @nested_constant(ptr %objects, i64 %index) {
      %p = getelementptr %struct.array_state, ptr %objects, i64 %index, i32 2, i64 1
      store i32 1, ptr %p
      ret void
    }
    define void @dynamic_member(ptr %objects, i64 %index, i64 %element) {
      %p = getelementptr %struct.array_state, ptr %objects, i64 %index, i32 2, i64 %element
      store i32 1, ptr %p
      ret void
    }
    define void @repeated_index(ptr %objects, i64 %index) {
      %p = getelementptr %struct.array_state, ptr %objects, i64 %index, i32 2, i64 %index
      store i32 1, ptr %p
      ret void
    }
    define void @object_address(ptr %objects) {
      %p = getelementptr %struct.array_state, ptr %objects, i64 2
      store i32 1, ptr %p
      ret void
    }
    '''
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        source = root / 'array.ll'
        source.write_text(ir)
        subprocess.run(['opt', f'-load-pass-plugin={plugin}', '-passes=default<O0>',
                        '-disable-output', str(source)], check=True,
                       env=dict(os.environ, E2_WHOLE_IR='1', E2_OWNERSHIP_DIR=directory))
        rows = [line.split('\t') for line in next(root.glob('*.tsv')).read_text().splitlines()
                if '\taccess\t' in line]
        exact = {row[3]: row[5] for row in rows if row[7] == 'exact'}
        assert exact == {'second': '@bit32', 'previous': '@bit32',
                         'dynamic_object': '@bit32', 'dynamic_first': '@bit0',
                         'nested_constant': '@bit96',
                         'object_address': '@bit256'}, exact
        assert not any(r[3] in ('dynamic_member', 'repeated_index') for r in rows), rows
    print('Object-array members: constant/dynamic object selection normalized; dynamic inner indices excluded')
