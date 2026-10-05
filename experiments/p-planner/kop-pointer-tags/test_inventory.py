#!/usr/bin/env python3
"""Check that pointer casts and aligned storage do not invent pointee alignment."""
import csv
import io
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[3]
IR = '''target datalayout = "e-m:e-p:64:64-i64:64-n8:16:32:64-S128"
define ptr @aligned_ssa(ptr align 8 %p) {
  %word = ptrtoint ptr %p to i64
  %clear = and i64 %word, -8
  %result = inttoptr i64 %clear to ptr
  ret ptr %result
}
define ptr @encoded_storage(ptr %slot) {
  %word = load i64, ptr %slot, align 8
  %clear = and i64 %word, -8
  %result = inttoptr i64 %clear to ptr
  ret ptr %result
}
define i64 @tagged_pointer_field(ptr %slot) {
  %pointer = load ptr, ptr %slot, align 8
  %word = ptrtoint ptr %pointer to i64
  %tag = and i64 %word, 3
  ret i64 %tag
}
define i64 @pointer_hash(ptr %p) {
  %word = ptrtoint ptr %p to i64
  %hash = mul i64 %word, -7046029254386353131
  ret i64 %hash
}
'''


def main():
    with tempfile.TemporaryDirectory(prefix='pointer-tag-inventory-') as directory:
        work = Path(directory)
        flags = subprocess.check_output(
            ['llvm-config', '--cxxflags', '--ldflags', '--libs', 'core',
             'irreader', 'analysis', 'transformutils'], text=True).split()
        tool = work / 'inventory'
        subprocess.run(['clang++', str(ROOT / 'tools/componentizer/plan/pointer_tag_inventory.cpp'),
                        '-o', str(tool), *flags, '-Wl,-z,defs'], check=True)
        (work / 'roots').write_text('aligned_ssa\nencoded_storage\ntagged_pointer_field\npointer_hash\n')
        (work / 'source.ll').write_text(IR)
        output = subprocess.check_output([str(tool), str(work / 'source.ll'),
                                          str(work / 'roots')], text=True)
        rows = {r['function']: r for r in csv.DictReader(io.StringIO(output), delimiter='\t')}
        assert rows['aligned_ssa']['known_alignment'] == '8'
        assert rows['aligned_ssa']['origin'] == 'pointer_ssa'
        assert rows['encoded_storage']['known_alignment'] == '1'
        assert rows['encoded_storage']['origin'] == 'word_from_memory'
        assert rows['tagged_pointer_field']['known_alignment'] == '1'
        assert 'pointer_hash' not in rows
    print('PASS: SSA alignment is distinguished from aligned encoded storage and pointer hashing')


if __name__ == '__main__':
    main()
