"""Check real SLUB object geometry and frozen folio accounting conventions."""
from pathlib import Path
import struct
import sys
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'tools/component-gen'))
import target_successor_runtime as runtime


class SlabGeometryTests(unittest.TestCase):
    def test_freelist_round_trip_preserves_constructed_payload(self):
        for size in (8, 17, 192, 576, 4096, 8192):
            plan = runtime.cache_pool_geometry(size, 32, 4, constructor=True)
            self.assertGreaterEqual(plan['freepointer_offset'], size)
            self.assertLessEqual(plan['freepointer_offset'] + 8, plan['object_stride'])
            image = bytearray(plan['object_arena_bytes'])
            payload = bytes((i % 251 for i in range(size)))
            previous = 0
            for index in range(plan['capacity']):
                offset = runtime.cache_object_offset(plan, index)
                self.assertLessEqual(offset % plan['folio_bytes'] + plan['object_stride'], plan['folio_bytes'])
                image[offset:offset + size] = payload
                struct.pack_into('<Q', image, offset + plan['freepointer_offset'], previous)
                previous = index + 1
            for index in reversed(range(plan['capacity'])):
                offset = runtime.cache_object_offset(plan, index)
                self.assertEqual(image[offset:offset + size], payload)
                self.assertEqual(struct.unpack_from('<Q', image, offset + plan['freepointer_offset'])[0], index)

    def test_page_local_objects_and_full_cpu_partition(self):
        for size in (96, 192, 272, 528, 2048, 4096, 8192):
            plan = runtime.cache_pool_geometry(size, runtime.cache_capacity(size), 4)
            self.assertGreaterEqual(plan['capacity'], plan['requested_capacity'])
            self.assertEqual(plan['capacity'] % 4, 0)
            offsets = [runtime.cache_object_offset(plan, i) for i in range(plan['capacity'])]
            self.assertEqual(len(set(offsets)), plan['capacity'])
            for offset in offsets:
                self.assertLessEqual(offset % plan['folio_bytes'] + size, plan['folio_bytes'])
                self.assertEqual(offset % plan['folio_bytes'] % plan['object_stride'], 0)
            self.assertEqual(plan['capacity'], plan['folio_count'] * plan['objects_per_folio'])

    def test_compound_head_resolution_and_full_slab_counters(self):
        layouts = {'flags': 0, 'compound_info': 8, 'mapping': 24,
                   'slab_cache': 8, 'counters': 40, '__page_type': 48, '__page_refcount': 52,
                   '_flags_1': 64, '_large_mapcount': 80, '_entire_mapcount': 88,
                   '_deferred_list': 144}
        for size in (192, 8192, 16384):
            for mask in (False, True):
                plan = {**runtime.cache_pool_geometry(size, 32, 4), 'object_arena_offset': 0}
                image = bytearray(plan['folio_count'] * (64 << plan['folio_order']))
                runtime.initialize_slab_folios(image, plan, 0, 0x100000, 0x200000, layouts, mask, 0xdead000000000400)
                for folio in range(plan['folio_count']):
                    head = folio * (64 << plan['folio_order'])
                    self.assertEqual(struct.unpack_from('<Q', image, head + 8)[0], 0x200000)
                    self.assertEqual(struct.unpack_from('<Q', image, head + 40)[0], plan['objects_per_folio'] * 0x10001)
                    self.assertEqual(struct.unpack_from('<I', image, head + 52)[0], 0)
                    for tail in range(1, 1 << plan['folio_order']):
                        address = 0x100000 + head + tail * 64
                        info = struct.unpack_from('<Q', image, head + tail * 64 + 8)[0]
                        self.assertEqual(address & info if mask else info - 1, 0x100000 + head)
                    if plan['folio_order']:
                        self.assertEqual(struct.unpack_from('<Q', image, head + 64)[0], plan['folio_order'])
                        self.assertEqual(struct.unpack_from('<I', image, head + 80)[0], 0xffffffff)


if __name__ == '__main__':
    unittest.main()
