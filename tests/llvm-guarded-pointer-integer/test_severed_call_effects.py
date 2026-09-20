#!/usr/bin/env python3
"""A severed call keeps the shape of a call and drops everything it did.

The mount word at verifier instruction 717 is a known zero because the
write that should have filled it never ran. This is the producer audit for
that, and the mechanism is general rather than anything about paths.

To fit BPF's eight call frames the packer cuts the call graph into a
forest -- 570 roots out of 1375 components in the 65ff request -- and a
component promoted to a forest root is no longer called by its original
caller. The call site is replaced by a helper call to bpf_ktime_get_ns,
which sets r0 and touches no memory. Anything the real callee wrote
through a caller-supplied pointer simply does not happen, and the caller
reads back whatever was in the slot before.

For the failing path:

    path_init      calls nd_jump_root   -> severed (nd_jump_root is a root)
    nd_jump_root   calls set_root       -> severed (set_root is a root)
    set_root       memcpy(nd->root, fs->root, 16)   never runs

leaving the explicit `store ptr null` in path_init as the last write to
nd->root.mnt. path_init itself holds 27 of these stubs against 3 surviving
calls; program-wide it is 5610 stubs against 4155 real calls.

These tests pin the decoding those statements rest on, so the census can be
recomputed rather than believed, and pin that a stub is a helper call that
cannot carry a callee's memory effect.
"""
from pathlib import Path
import json
import struct
import unittest

ROOT = Path(__file__).resolve().parents[2]
BUILD = ROOT / '.build'
BPF_JMP_CALL = 0x85
BPF_PSEUDO_CALL = 1
BPF_FUNC_KTIME_GET_NS = 5


def encode(opcode: int, dst: int = 0, src: int = 0, off: int = 0,
           imm: int = 0) -> bytes:
    return struct.pack('<BBhi', opcode, (src << 4) | dst, off, imm)


def classify_calls(blob: bytes) -> dict:
    """Split a packed program's calls into real, severed, and other."""
    census = {'real': 0, 'severed': 0, 'other_helper': 0}
    for index in range(len(blob) // 8):
        opcode, regs, _, imm = struct.unpack_from('<BBhi', blob, index * 8)
        if opcode != BPF_JMP_CALL:
            continue
        source = (regs >> 4) & 0xf
        if source == BPF_PSEUDO_CALL:
            census['real'] += 1
        elif source == 0 and imm == BPF_FUNC_KTIME_GET_NS:
            census['severed'] += 1
        else:
            census['other_helper'] += 1
    return census


def built_request():
    for manifest in sorted(BUILD.glob('*/upstream-jit-request.manifest.json')):
        program = manifest.with_name('program.bpf.bin')
        if program.is_file():
            return json.loads(manifest.read_text()), program.read_bytes()
    return None, None


class SeveredCallDecodingTests(unittest.TestCase):
    def test_a_pseudo_call_and_a_helper_call_are_distinguished(self):
        blob = (encode(BPF_JMP_CALL, src=BPF_PSEUDO_CALL, imm=42) +
                encode(BPF_JMP_CALL, src=0, imm=BPF_FUNC_KTIME_GET_NS) +
                encode(0x95))
        self.assertEqual(classify_calls(blob),
                         {'real': 1, 'severed': 1, 'other_helper': 0})

    def test_another_helper_is_not_counted_as_severed(self):
        # Only the ktime_get_ns substitution marks a dropped component call;
        # a genuine helper call is not one.
        blob = encode(BPF_JMP_CALL, src=0, imm=6)
        self.assertEqual(classify_calls(blob),
                         {'real': 0, 'severed': 0, 'other_helper': 1})

    def test_a_stub_carries_no_memory_operand(self):
        # The substitution is a bare call: one instruction, no destination
        # register and no offset, so there is nowhere for a callee's write
        # through a caller pointer to be expressed.
        raw = encode(BPF_JMP_CALL, src=0, imm=BPF_FUNC_KTIME_GET_NS)
        opcode, regs, off, imm = struct.unpack_from('<BBhi', raw, 0)
        self.assertEqual((opcode, regs & 0xf, off, imm),
                         (BPF_JMP_CALL, 0, 0, BPF_FUNC_KTIME_GET_NS))


class SeveredCallCensusTests(unittest.TestCase):
    def test_the_census_is_reproducible_from_the_built_request(self):
        manifest, blob = built_request()
        if manifest is None:
            self.skipTest('no built upstream JIT request with a program')
        census = classify_calls(blob)
        self.assertEqual(sum(census.values()) > 0, True)
        # Severing is the packer's response to the frame budget, so a forest
        # with more than one root implies severed sites exist.
        roots = manifest['root'].get('upstream_call_forest_root_count', 1)
        if roots > 1:
            self.assertGreater(
                census['severed'], 0,
                'the call graph was cut into %d roots but no call site was '
                'replaced, so the cut is not visible in the program' % roots)

    def test_every_forest_root_is_a_component_of_the_program(self):
        manifest, blob = built_request()
        if manifest is None:
            self.skipTest('no built upstream JIT request with a program')
        root = manifest['root']
        layout = {entry['component_identity']
                  for entry in root.get('component_layout', [])}
        forest = set(root.get('upstream_call_forest_roots', []))
        if not forest or not layout:
            self.skipTest('request carries no forest or layout record')
        self.assertTrue(
            forest <= layout,
            'a forest root is not laid out in the program at all')
        self.assertLessEqual(len(forest), root['components'])


if __name__ == '__main__':
    unittest.main()
