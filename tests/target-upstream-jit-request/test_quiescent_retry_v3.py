"""Regression against unchanged Clang19 BPFv3 console_unlock bytes.

Source: selfhost-successor-load-image-compiler-kvm-v72b/successor-code.bin,
load-symbol console_unlock, arena offset556616, extent744.
SHA256 b44bbe5ff9ad633cd6f25b101912a946c9eccdb4fb36bc942e1690528092957c.
"""
import struct
import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'tools/component-gen'))
import target_upstream_jit_request as request

BODY = bytes.fromhex("""
bfa100000000000007010000ecffffff851000004affffff71a1eeff000000001601480000000000b401000000000000
1802000058df0200000000000000000071260000000000005406000001000000b40900000000000005000a0000000000
56074f0000000000b4010000000000001802000058df0200000000000000000073120000000000001803000054df0200
0000000000000000b40400000100000073430000000000000409000001000000b4080000000000007312000000000000
bfa200000000000007020000f0ffffffbfa300000000000007030000ffffffffbc610000000000008510000080000000
bc0700000000000071a1ffff0000000056010e00000000001801000054df020000000000000000007381000000000000
85100000ffffffffbf0800000000000085100000ffffffff85100000ffffffff18010000701501000000000000000000
85100000ffffffff85100000ffffffff5708000000020000150801000000000085100000ffffffffb401000001000000
26090100fe000000b401000000000000a4070000ffffffff4c1700000000000054070000010000005607260000000000
180100000000000000000000000000008510000022b8070079a2f0ff00000000bf01000000000000b703000000000000
85100000ffffffff16001e000000000085100000ffffffff56001c000000000085100000ffffffffbf08000000000000
85100000ffffffff85100000ffffffff1801000070150100000000000000000085100000ffffffffbc07000000000000
85100000ffffffff57080000000200001508c1ff0000000085100000ffffffff0500bfff000000001801000054df0200
0000000000000000b402000000000000732100000000000085100000ffffffffbf0600000000000085100000ffffffff
85100000ffffffff1801000070150100000000000000000085100000ffffffff85100000ffffffff5706000000020000
150601000000000085100000ffffffff9500000000000000
""")


class QuiescentRetryV3Tests(unittest.TestCase):
    def changed(self, index, *, opcode=None, offset=None, immediate=None):
        body = bytearray(BODY)
        op, regs, off, imm = struct.unpack_from('<BBhi', body, index * 8)
        struct.pack_into('<BBhi', body, index * 8, op if opcode is None else opcode,
                         regs, off if offset is None else offset,
                         imm if immediate is None else immediate)
        return bytes(body)

    def test_real_v3_boolean_gate(self):
        result = request.bpf_quiescent_retry_chunk(BODY, 256)
        self.assertIsNotNone(result)
        self.assertEqual(result['retry_gate_form'], 'materialized-boolean-exit')
        self.assertEqual(result['retry_gate_instruction'], 48)
        self.assertEqual(result['backedge_instructions'], [74, 76])
        self.assertEqual(result['counter_increment_instruction'], 21)
        self.assertEqual(result['counter_initialization_instruction'], 10)
        self.assertEqual(result['canonical_component_bpf_sha256'],
                         'sha256:b44bbe5ff9ad633cd6f25b101912a946c9eccdb4fb36bc942e1690528092957c')

    def test_wrong_budget_rejected(self):
        self.assertIsNone(request.bpf_quiescent_retry_chunk(BODY, 257))

    def test_overflowing_i32_budget_rejected(self):
        self.assertIsNone(request.bpf_quiescent_retry_chunk(BODY, 1 << 32))

    def test_wrong_increment_rejected(self):
        self.assertIsNone(request.bpf_quiescent_retry_chunk(self.changed(21, immediate=2), 256))

    def test_mixed_gate_counter_width_rejected(self):
        self.assertIsNone(request.bpf_quiescent_retry_chunk(self.changed(21, opcode=0x07), 256))

    def test_boolean_width_mismatch_rejected(self):
        self.assertIsNone(request.bpf_quiescent_retry_chunk(self.changed(51, opcode=0x4f), 256))

    def test_counter_reset_inside_loop_rejected(self):
        self.assertIsNone(request.bpf_quiescent_retry_chunk(self.changed(21, opcode=0xb4), 256))

    def test_divergent_backedge_rejected(self):
        self.assertIsNone(request.bpf_quiescent_retry_chunk(self.changed(76, offset=-64), 256))


if __name__ == '__main__':
    unittest.main()
