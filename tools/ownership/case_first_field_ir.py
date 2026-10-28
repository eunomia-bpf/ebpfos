#!/usr/bin/env python3
"""Exact field paths survive casts but never collapse to whole-object bases."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile


def check(tool):
    plugin = Path(tool).resolve()
    ir = '''
    source_filename = "first_field.c"
    target datalayout = "e-m:e-p:64:64-p1:64:64-i64:64-n8:16:32:64-S128"
    %struct.state = type { i32, i32 }
    %struct.outer = type { i32, %struct.state }
    define i32 @direct(ptr %object) {
      %field = getelementptr %struct.state, ptr %object, i64 0, i32 0
      store i32 7, ptr %field
      %read = load i32, ptr %field
      ret i32 %read
    }
    define void @cast_forward(ptr %object, ptr %slot) {
      %field = getelementptr %struct.state, ptr %object, i64 0, i32 0
      %cast = addrspacecast ptr %field to ptr addrspace(1)
      %back = addrspacecast ptr addrspace(1) %cast to ptr
      store ptr %back, ptr %slot
      %loaded = load ptr, ptr %slot
      store i32 7, ptr %loaded
      ret void
    }
    define void @atomic(ptr %object) {
      %field = getelementptr %struct.state, ptr %object, i64 0, i32 0
      %old = atomicrmw add ptr %field, i32 1 seq_cst
      ret void
    }
    define void @base_only(ptr %object) {
      %unused = getelementptr %struct.state, ptr %object, i64 0, i32 0
      store i32 7, ptr %object
      ret void
    }
    define void @base_forward(ptr %object, ptr %slot) {
      %unused = getelementptr %struct.state, ptr %object, i64 0, i32 0
      store ptr %object, ptr %slot
      %loaded = load ptr, ptr %slot
      store i32 7, ptr %loaded
      ret void
    }
    define void @nested(ptr %object) {
      %child = getelementptr %struct.outer, ptr %object, i64 0, i32 1
      %field = getelementptr %struct.state, ptr %child, i64 0, i32 0
      store i32 7, ptr %field
      ret void
    }
    '''
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        source = root / 'first.ll'
        source.write_text(ir)
        subprocess.run(['opt', f'-load-pass-plugin={plugin}', '-passes=default<O0>',
                        '-disable-output', str(source)], check=True,
                       env=dict(os.environ, E2_WHOLE_IR='1', E2_OWNERSHIP_DIR=directory))
        rows = [line.split('\t') for line in next(root.glob('*.tsv')).read_text().splitlines()]
        accesses = {(r[3], r[4], r[5], r[6], r[7]) for r in rows if r[1] == 'access'}
        assert accesses == {('direct', 'state', '@bit0', 'R', 'exact'),
                            ('direct', 'state', '@bit0', 'W', 'exact'),
                            ('cast_forward', 'state', '@bit0', 'W', 'exact'),
                            ('atomic', 'state', '@bit0', 'RW', 'exact'),
                            ('nested', 'state', '@bit0', 'W', 'exact')}, accesses
        escapes = {(r[3], r[4], r[5]) for r in rows if r[1] == 'escape'}
        assert escapes == {('cast_forward', 'state', '@bit0')}, escapes
    print('First fields: direct/atomic/cast/forward paths retained; base and outer attribution excluded')
