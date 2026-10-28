#!/usr/bin/env python3
"""Pointer reloads establish an exact field only across exact, unmodified slots."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile


def check(tool):
    plugin = Path(tool).resolve()
    ir = '''
    source_filename = "forward.c"
    target datalayout = "e-m:e-p:64:64-i64:64-n8:16:32:64-S128"
    %struct.forward_state = type { i32, i32 }
    define void @exact(ptr %object, ptr %slot) {
      %field = getelementptr %struct.forward_state, ptr %object, i64 0, i32 1
      store ptr %field, ptr %slot
      %loaded = load ptr, ptr %slot
      store i32 7, ptr %loaded
      ret void
    }
    define void @may_alias(ptr %object, ptr %slot, ptr %other) {
      %field = getelementptr %struct.forward_state, ptr %object, i64 0, i32 1
      store ptr %field, ptr %slot
      %loaded = load ptr, ptr %other
      store i32 7, ptr %loaded
      ret void
    }
    define void @atomic_clobber(ptr %object, ptr %slot, ptr %replacement) {
      %field = getelementptr %struct.forward_state, ptr %object, i64 0, i32 1
      store ptr %field, ptr %slot
      %changed = cmpxchg ptr %slot, ptr %field, ptr %replacement seq_cst seq_cst
      %loaded = load ptr, ptr %slot
      store i32 7, ptr %loaded
      ret void
    }
    define void @chain(ptr %object, ptr %slot, ptr %second) {
      %field = getelementptr %struct.forward_state, ptr %object, i64 0, i32 1
      store ptr %field, ptr %slot
      %first = load ptr, ptr %slot
      store ptr %first, ptr %second
      %loaded = load ptr, ptr %second
      store i32 7, ptr %loaded
      ret void
    }
    '''
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        source = root / 'forward.ll'
        source.write_text(ir)
        subprocess.run(['opt', f'-load-pass-plugin={plugin}', '-passes=default<O0>',
                        '-disable-output', str(source)], check=True,
                       env=dict(os.environ, E2_WHOLE_IR='1', E2_OWNERSHIP_DIR=directory))
        rows = [line.split('\t') for line in next(root.glob('*.tsv')).read_text().splitlines()
                if '\taccess\t' in line]
        exact_writers = {row[3] for row in rows if row[4] == 'forward_state'
                         and row[5] == '@bit32' and row[6] == 'W' and row[7] == 'exact'}
        assert exact_writers == {'exact', 'chain'}, exact_writers
    print('Pointer forwarding: exact slots and chains retained; may-alias reloads and atomic clobbers excluded')
