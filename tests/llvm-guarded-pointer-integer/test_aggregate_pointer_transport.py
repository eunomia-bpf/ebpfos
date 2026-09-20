#!/usr/bin/env python3
"""What a 16-byte struct-path copy does, and does not, do to pointer words.

The verifier rejects the coherent 65ff request at instruction 717:

    102146: r1 = *(u64 *)(r8 +8)    ; R1=arena
    102148: r1 = *(u64 *)(r8 +0)    ; R1=0
    102149: *(u64 *)(r10 -16) = r1  ; fp-16=0
    ...
    717: r7 = *(u64 *)(r6 +8)       ; R6 invalid mem access 'scalar'

One word of a `struct path` arrives as a pointer and the other as a scalar
zero, and the first dereference of the scalar is refused.

It is tempting to blame the copy, so this pins what the copy actually is.
In the source the mount word is never written by a scalar store: `path_init`
and the `path_lookupat` out-parameter both write the whole aggregate with a
single `llvm.memcpy` of 16 bytes between 8-aligned objects. That lowers to
two u64 load/store pairs, +8 first and then +0 -- the exact shape and order
seen at 102146-102149 -- and each store types its destination with whatever
the matching load produced.

So the copy transports the source's typing rather than destroying it. A
pointer word arrives as a pointer when the slot it came from held one, and
as a scalar when it did not. Whatever failed to give `nd->path.mnt` a
pointer type did so before this copy; the copy only carried the result.
"""
from pathlib import Path
import re
import subprocess
import tempfile
import unittest

PRELUDE = 'target datalayout = "e-m:e-p270:32:32-i64:64-n8:16:32:64-S128"\n'

AGGREGATE = r'''
%struct.path = type { ptr, ptr }
define void @copy_out(ptr %dst, ptr %src) {
  tail call void @llvm.memcpy.p0.p0.i64(ptr align 8 %dst, ptr align 8 %src,
                                        i64 16, i1 false)
  ret void
}
declare void @llvm.memcpy.p0.p0.i64(ptr noalias nocapture writeonly,
                                    ptr noalias nocapture readonly, i64,
                                    i1 immarg)
'''


def disassemble(body: str, symbol: str) -> list[str]:
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        source = root / 'module.ll'
        source.write_text(PRELUDE + body)
        obj = root / 'module.o'
        built = subprocess.run(
            ['clang-18', '-target', 'bpf', '-mcpu=v3', '-O2', '-c',
             str(source), '-o', str(obj)], capture_output=True, text=True)
        if built.returncode:
            raise AssertionError(built.stderr)
        dumped = subprocess.run(['llvm-objdump-18', '-d', str(obj)],
                                capture_output=True, text=True, check=True)
    lines = dumped.stdout.splitlines()
    for index, line in enumerate(lines):
        if line.endswith(f'<{symbol}>:'):
            body_lines = []
            for entry in lines[index + 1:]:
                if not entry.strip():
                    break
                body_lines.append(entry)
            return body_lines
    raise AssertionError(f'{symbol} not found in disassembly')


class AggregatePointerTransportTests(unittest.TestCase):
    def test_the_copy_is_two_word_moves_high_word_first(self):
        # The order matters only because it is what makes the instruction
        # pair in the verifier log identifiable as this copy.
        listing = disassemble(AGGREGATE, 'copy_out')
        moves = [line for line in listing
                 if re.search(r'r\d+ = \*\(u64 \*\)\(r\d+ \+ 0x[08]\)', line)
                 or re.search(r'\*\(u64 \*\)\(r\d+ \+ 0x[08]\) = r\d+', line)]
        self.assertEqual(len(moves), 4, '\n'.join(listing))
        offsets = [re.search(r'\+ (0x[08])\)', line).group(1)
                   for line in moves]
        self.assertEqual(offsets, ['0x8', '0x8', '0x0', '0x0'],
                         '\n'.join(listing))

    def test_the_copy_carries_no_address_space_cast(self):
        # It does not re-tag anything, so it cannot manufacture a pointer
        # that the source slot did not already have -- and equally, it does
        # not destroy one that it did.
        listing = disassemble(AGGREGATE, 'copy_out')
        self.assertNotIn('addr_space_cast', '\n'.join(listing))

    def test_a_word_written_from_a_register_is_a_separate_instruction_form(
            self):
        # This is how the dentry word gets its pointer back during the walk
        # (`*(u64 *)(r6 +8) = r7` with R7=arena at 87571). The mount word has
        # no such producer on that path, which is why the two halves of one
        # struct arrive differently typed.
        listing = disassemble(r'''
%struct.path = type { ptr, ptr }
define void @store_one(ptr %dst, ptr %dentry) {
  %slot = getelementptr inbounds %struct.path, ptr %dst, i32 0, i32 1
  store ptr %dentry, ptr %slot, align 8
  ret void
}
''', 'store_one')
        stores = [line for line in listing if '= r' in line and '*(u64' in line]
        self.assertEqual(len(stores), 1, '\n'.join(listing))
        self.assertIn('+ 0x8', stores[0])
        # No load: the value comes straight from the argument register, which
        # is exactly why its type survives.
        self.assertFalse([line for line in listing
                          if re.search(r'r\d+ = \*\(u64', line)],
                         '\n'.join(listing))


class MissingWriteVersusLostTagTests(unittest.TestCase):
    """Telling a write that never happened from a pointer tag that was lost.

    At the failure the mount word is reported as `R1=0` -- a *known* constant
    zero, not an unknown scalar. That distinction decides the diagnosis, and
    the two cases lower differently, so it can be checked rather than argued:

      * an explicit `store ptr null` becomes an immediate move and a store,
        so the verifier records the slot as exactly 0;
      * a word copied out of memory becomes a load and a store, so the slot
        inherits whatever the load produced -- and a u64 loaded out of arena
        memory is an unknown scalar, never a known zero.

    In the 65ff image the mount word's authority chain is
    `set_root` -> memcpy(nd->root, fs->root, 16) -> `nd_jump_root` ->
    memcpy(nd->path, nd->root, 16) -> `path_lookupat` -> memcpy(out,
    nd->path, 16). Every link is an aggregate copy; none writes the mount
    word from a register. `path_init` also contains one explicit
    `store ptr null` to nd->root.mnt just before calling nd_jump_root.

    So if any copy in that chain had run, the word would be an unknown
    scalar. It is a known zero, which means the explicit null is the last
    write that took effect and the chain did not run on that path. The
    defect is a missing write, not a lost tag.
    """

    NULL_STORE = r'''
define void @explicit_null(ptr %p) {
  store ptr null, ptr %p, align 8
  ret void
}
'''

    def test_an_explicit_null_lowers_to_an_immediate_the_verifier_knows(self):
        listing = disassemble(self.NULL_STORE, 'explicit_null')
        text = '\n'.join(listing)
        self.assertRegex(text, r'r\d+ = 0x0')
        self.assertRegex(text, r'\*\(u64 \*\)\(r\d+ \+ 0x0\) = r\d+')
        # No load: nothing about this store depends on memory, which is why
        # the resulting slot is a constant and not an unknown scalar.
        self.assertFalse([line for line in listing
                          if re.search(r'r\d+ = \*\(u64', line)], text)

    def test_a_copied_word_inherits_the_load_and_cannot_be_a_known_zero(self):
        listing = disassemble(AGGREGATE, 'copy_out')
        text = '\n'.join(listing)
        # Every stored word comes from a load, so the slot's value is
        # whatever memory held -- unknown for arena, never a tracked constant.
        self.assertEqual(
            len([line for line in listing
                 if re.search(r'r\d+ = \*\(u64', line)]), 2, text)
        self.assertNotRegex(text, r'r\d+ = 0x0')


if __name__ == '__main__':
    unittest.main()
