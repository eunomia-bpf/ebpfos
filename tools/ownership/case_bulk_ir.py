#!/usr/bin/env python3
"""Check bulk directions, range boundaries and unrelated pointer bases."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile


def check(tool):
    plugin = Path(tool).resolve()
    # LLVM opaque pointers still retain the struct type on field GEPs. Leave
    # these GEPs in the diagnostic IR so each range has three known field spans.
    ir = '''
    source_filename = "bulk.c"
    target datalayout = "e-m:e-p:64:64-i64:64-n8:16:32:64-S128"
    %struct.bulk_state = type { i32, i32, i64 }
    %struct.padded_state = type { i8, i64 }
    declare void @llvm.memcpy.p0.p0.i64(ptr, ptr, i64, i1)
    declare void @llvm.memmove.p0.p0.i64(ptr, ptr, i64, i1)
    declare void @llvm.memset.p0.i64(ptr, i8, i64, i1)
    define void @copy(ptr %dst, ptr %src, ptr %unrelated, i64 %n) {
      %object = getelementptr %struct.bulk_state, ptr %dst, i64 0
      %d0 = getelementptr %struct.bulk_state, ptr %dst, i64 0, i32 0
      %d1 = getelementptr %struct.bulk_state, ptr %dst, i64 0, i32 1
      %d2 = getelementptr %struct.bulk_state, ptr %dst, i64 0, i32 2
      %s0 = getelementptr %struct.bulk_state, ptr %src, i64 0, i32 0
      %s1 = getelementptr %struct.bulk_state, ptr %src, i64 0, i32 1
      %s2 = getelementptr %struct.bulk_state, ptr %src, i64 0, i32 2
      call void @llvm.memcpy.p0.p0.i64(ptr %dst, ptr %src, i64 8, i1 false)
      call void @llvm.memmove.p0.p0.i64(ptr %d1, ptr %s2, i64 4, i1 false)
      %partial = getelementptr i8, ptr %d1, i64 1
      call void @llvm.memset.p0.i64(ptr %partial, i8 0, i64 1, i1 false)
      call void @llvm.memset.p0.i64(ptr %unrelated, i8 0, i64 16, i1 false)
      call void @llvm.memset.p0.i64(ptr %dst, i8 0, i64 %n, i1 false)
      call void @llvm.memset.p0.i64(ptr %dst, i8 0, i64 0, i1 false)
      call void @llvm.memset.p0.i64(ptr %dst, i8 0, i64 -1, i1 false)
      ret void
    }
    define void @initialize(ptr %dst) {
      %object = getelementptr %struct.bulk_state, ptr %dst, i64 0
      call void @llvm.memset.p0.i64(ptr %dst, i8 0, i64 16, i1 false)
      ret void
    }
    define void @initialize_second(ptr %dst) {
      %object = getelementptr %struct.bulk_state, ptr %dst, i64 1
      call void @llvm.memset.p0.i64(ptr %object, i8 0, i64 4, i1 false)
      ret void
    }
    define void @padding_only(ptr %dst) {
      %object = getelementptr %struct.padded_state, ptr %dst, i64 0
      %padding = getelementptr i8, ptr %dst, i64 1
      call void @llvm.memset.p0.i64(ptr %padding, i8 0, i64 4, i1 false)
      ret void
    }
    '''
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        source = root / 'bulk.ll'
        source.write_text(ir)
        subprocess.run(['opt', f'-load-pass-plugin={plugin}', '-passes=default<O0>',
                        '-disable-output', str(source)], check=True,
                       env=dict(os.environ, E2_WHOLE_IR='1', E2_OWNERSHIP_DIR=directory))
        rows = [line.split('\t') for line in next(root.glob('*.tsv')).read_text().splitlines()
                if '\tbulk_access\t' in line]
        initialized = {(r[5], r[6]) for r in rows if r[3] == 'initialize'}
        assert initialized == {('@bit0', 'W'), ('@bit32', 'W'), ('@bit64', 'W')}, initialized
        assert not any(r[3] == 'padding_only' for r in rows), rows
        second = [(r[5], r[10], r[12]) for r in rows if r[3] == 'initialize_second']
        assert second == [('@bit0', '16', '16')], second
        rows = [r for r in rows if r[3] == 'copy']
        assert len(rows) == 7, rows
        memcpy = {(r[5], r[6], r[12], r[13]) for r in rows if r[9] == 'memcpy'}
        assert memcpy == {('@bit0', 'W', '0', '4'), ('@bit32', 'W', '4', '4'),
                          ('@bit0', 'R', '0', '4'), ('@bit32', 'R', '4', '4')}, memcpy
        move = {(r[5], r[6], r[10], r[11]) for r in rows if r[9] == 'memmove'}
        assert move == {('@bit32', 'W', '4', '4'), ('@bit64', 'R', '8', '4')}, move
        fill = [(r[5], r[6], r[10], r[11]) for r in rows if r[9] == 'memset']
        assert fill == [('@bit32', 'W', '5', '1')], fill
    print('Bulk IR: exact bases, copy directions, partial fields and bounded lengths OK')
