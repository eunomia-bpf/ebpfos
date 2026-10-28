#!/usr/bin/env python3
"""Recover constant byte members only from explicitly typed object addresses."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile


def check(tool):
    plugin = Path(tool).resolve()
    functions = []
    for name, selector, displacement in [('constant', '2', '8'), ('dynamic', '%index', '8'),
                                          ('previous', '-1', '8'), ('first', '0', '0'),
                                          ('padding', '0', '4'), ('interior', '0', '9'),
                                          ('one_past', '0', '24'), ('negative', '0', '-8'),
                                          ('dynamic_byte', '0', '%index')]:
        functions.append(f'''define void @{name}(ptr %objects, i64 %index) {{
      %object = getelementptr %struct.byte_state, ptr %objects, i64 {selector}
      %field = getelementptr i8, ptr %object, i64 {displacement}
      store i8 1, ptr %field
      ret void
    }}''')
    ir = '''
    source_filename = "byte_members.c"
    target datalayout = "e-m:e-p:64:64-p1:64:64-i64:64-n8:16:32:64-S128"
    %struct.byte_state = type { i8, i64, i32 }
    define i64 @cast_read(ptr %objects, i64 %index) {
      %object = getelementptr %struct.byte_state, ptr %objects, i64 %index
      %cast = addrspacecast ptr %object to ptr addrspace(1)
      %back = addrspacecast ptr addrspace(1) %cast to ptr
      %field = getelementptr i8, ptr %back, i64 8
      %value = load i64, ptr %field
      ret i64 %value
    }
    define void @forward(ptr %objects, ptr %slot) {
      %object = getelementptr %struct.byte_state, ptr %objects, i64 3
      %field = getelementptr i8, ptr %object, i64 8
      store ptr %field, ptr %slot
      %loaded = load ptr, ptr %slot
      store i64 1, ptr %loaded
      ret void
    }
    define void @opaque_base(ptr %objects) {
      %unused = getelementptr %struct.byte_state, ptr %objects, i64 0
      %field = getelementptr i8, ptr %objects, i64 8
      store i64 1, ptr %field
      ret void
    }
    define void @untyped_reload(ptr %objects, ptr %slot) {
      %object = getelementptr %struct.byte_state, ptr %objects, i64 0
      store ptr %object, ptr %slot
      %loaded = load ptr, ptr %slot
      %field = getelementptr i8, ptr %loaded, i64 8
      store i64 1, ptr %field
      ret void
    }
    ''' + '\n'.join(functions)
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        source = root / 'byte.ll'
        source.write_text(ir)
        subprocess.run(['opt', f'-load-pass-plugin={plugin}', '-passes=default<O0>',
                        '-disable-output', str(source)], check=True,
                       env=dict(os.environ, E2_WHOLE_IR='1', E2_OWNERSHIP_DIR=directory))
        rows = [line.split('\t') for line in next(root.glob('*.tsv')).read_text().splitlines()
                if '\taccess\t' in line]
        exact = {(r[3], r[5], r[6]) for r in rows if r[4] == 'byte_state' and r[7] == 'exact'}
        assert exact == {('constant', '@bit64', 'W'), ('dynamic', '@bit64', 'W'),
                         ('previous', '@bit64', 'W'), ('first', '@bit0', 'W'),
                         ('cast_read', '@bit64', 'R'), ('forward', '@bit64', 'W')}, exact
    print('Byte members: typed selectors/casts/exact reloads recovered; opaque/dynamic/nonmember offsets excluded')
