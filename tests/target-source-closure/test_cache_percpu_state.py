"""Source per-CPU translations must land on disjoint initialized cache state."""
from pathlib import Path
import struct
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'tools/component-gen'))
import target_successor_runtime as runtime


class CachePerCpuTests(unittest.TestCase):
    def test_sparse_cpu_deltas_share_cache_not_objects(self):
        deltas = [0, 0x194000, 0x1c1000, 0x1ee000]
        extent = runtime.cache_percpu_extent(4096, deltas)
        self.assertEqual(extent, 0x1ef000)
        state_offset, virtual_base, object_base = 64, 0x10000000, 0x20000000
        image = bytearray(b'X' * state_offset + bytes(extent) + b'Y' * 64)
        plan = {**runtime.cache_pool_geometry(192, 256, 4), 'sheaves_offset': 128, 'sheaf_offset': 160}
        pcs = {'members': {'main': {'offset': 8}}}
        sheaf = {'members': {'cache': {'offset': 16}, 'size': {'offset': 24}, 'objects': {'offset': 32}}}
        cache_address = virtual_base + state_offset
        rows = runtime.initialize_cache_cpu_sheaves(
            image, plan, deltas, state_offset, virtual_base, cache_address, object_base, pcs, sheaf)
        objects = []
        for cpu, row in enumerate(rows):
            self.assertEqual(row['capacity'], 84)
            self.assertEqual(row['object_first'], cpu * 84)
            pcs_offset = state_offset + 128 + deltas[cpu]
            sheaf_offset = state_offset + 160 + deltas[cpu]
            self.assertEqual(struct.unpack_from('<Q', image, pcs_offset + 8)[0], row['main_sheaf'])
            self.assertEqual(row['cpu_sheaves'], virtual_base + pcs_offset)
            self.assertEqual(struct.unpack_from('<Q', image, sheaf_offset + 16)[0], cache_address)
            self.assertEqual(struct.unpack_from('<I', image, sheaf_offset + 24)[0], 84)
            # The regular-main barn/RCU union must not be initialized as prefill capacity.
            self.assertEqual(image[sheaf_offset:sheaf_offset + 16], bytes(16))
            self.assertEqual(image[pcs_offset:pcs_offset + 8], bytes(8))
            pointers = list(struct.unpack_from('<84Q', image, sheaf_offset + 32))
            self.assertEqual(pointers, [object_base + (i // 21) * 4096 + (i % 21) * 192 for i in range(cpu * 84, (cpu + 1) * 84)])
            objects.extend(pointers)
        self.assertEqual(len(set(objects)), 336)
        self.assertEqual(image[:64], b'X' * 64)
        self.assertEqual(image[-64:], b'Y' * 64)

    def test_reject_overlapping_or_invalid_cpu_bands(self):
        for deltas in ([0, 64], [0, 4096, 4096], [4096], [0, -4096], [0, 4097], [False, 4096]):
            with self.subTest(deltas=deltas), self.assertRaises(runtime.RuntimeError):
                runtime.cache_percpu_extent(4096, deltas)
        self.assertEqual(runtime.cache_percpu_extent(4096, [0]), 4096)

    def test_pool_must_partition_without_object_growth(self):
        with self.assertRaisesRegex(runtime.RuntimeError, 'divided equally'):
            runtime.initialize_cache_cpu_sheaves(bytearray(), {'capacity': 10}, [0, 4096, 8192, 12288],
                                                0, 0, 0, 0, {}, {})


if __name__ == '__main__':
    unittest.main()
