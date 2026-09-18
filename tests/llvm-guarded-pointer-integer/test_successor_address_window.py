"""Pin which address representation the successor's page machinery accepts.

The `__pa()` blocker has been treated as a verifier typing problem: the
canonical BPF copies a `PTR_TO_MAP_VALUE` into a register that is then used in
integer arithmetic, and the upstream verifier refuses. That framing produced a
sequence of experiments that substituted a scalar at the conversion, and one of
them -- the frozen symbol VA -- was recorded as confirmed by field data.

These tests derive the answer from the frozen image instead. `phys_base`,
`page_offset_base` and `vmemmap_base` together with the placement of
`successor-allocator-vmemmap` pin exactly one window of addresses that the
successor's own `virt_to_head_page` can resolve. Neither the BPF map_value
pointer nor the frozen symbol VA is in it, so no substitution at the
conversion can be correct: the representation itself is what is missing.
"""
from pathlib import Path
import json
import struct
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools/component-gen'))
import successor_address_window as window  # noqa: E402

RUNTIME_VIRTUAL_BASE = 0xFFFFFFFF90000000
EBPFOS_ARENA_BASE = 1 << 44
EBPFOS_ARENA_SLOT_STRIDE = 1 << 25
ARENA_USER_BASE = EBPFOS_ARENA_BASE + EBPFOS_ARENA_SLOT_STRIDE
RUNTIME_DIR = ROOT / '.build/selfhost-successor-layout-runtime-pr20260910'


def synthetic(page_offset_base=0xFFFF888000000000, phys_base=0,
              first_pfn=0x2B10, pages=2048, array_offset=0x1310000,
              arena_pages=None, vmemmap_skew=0):
    """A minimal image whose three bases and page array are consistent."""
    arena_pages = pages if arena_pages is None else arena_pages
    array_bytes = pages * window.STRUCT_PAGE_BYTES
    vmemmap_base = (RUNTIME_VIRTUAL_BASE + array_offset -
                    first_pfn * window.STRUCT_PAGE_BYTES + vmemmap_skew)
    symbols, image = [], bytearray(array_offset + array_bytes)
    for index, (name, value) in enumerate((
            ('phys_base', phys_base),
            ('page_offset_base', page_offset_base),
            ('vmemmap_base', vmemmap_base))):
        offset = index * 8
        struct.pack_into('<Q', image, offset, value & ((1 << 64) - 1))
        symbols.append({'name': name, 'virtual_offset': offset, 'bytes': 8})
    segments = [
        {'name': window.VMEMMAP_SEGMENT, 'virtual_offset': array_offset,
         'bytes': array_bytes},
        {'name': window.PAGE_ARENA_SEGMENT, 'virtual_offset': 0x1000,
         'bytes': arena_pages << window.PAGE_SHIFT},
    ]
    return bytes(image), segments, symbols


class DerivationTests(unittest.TestCase):
    def derive(self, **kwargs):
        image, segments, symbols = synthetic(**kwargs)
        return window.derive_managed_page_window(
            image, segments, symbols, RUNTIME_VIRTUAL_BASE)

    def test_window_follows_the_frozen_bases(self):
        derived = self.derive()
        self.assertEqual(derived['managed_pages'], 2048)
        self.assertEqual(derived['physical_start'], 0x2B10000)
        self.assertEqual(derived['physical_end'], 0x3310000)
        self.assertEqual(derived['direct_map_start'], 0xFFFF888002B10000)

    def test_only_the_direct_map_window_resolves(self):
        derived = self.derive()
        for address in (derived['direct_map_start'],
                        derived['direct_map_end'] - 0x1000):
            self.assertTrue(window.resolves_to_page_array(
                derived, address, RUNTIME_VIRTUAL_BASE), hex(address))
        for address in (derived['direct_map_start'] - 0x1000,
                        derived['direct_map_end'],
                        RUNTIME_VIRTUAL_BASE, 0):
            self.assertFalse(window.resolves_to_page_array(
                derived, address, RUNTIME_VIRTUAL_BASE), hex(address))

    def test_page_array_and_page_arena_must_agree(self):
        with self.assertRaises(window.AddressWindowError):
            self.derive(arena_pages=1024)

    def test_vmemmap_base_not_indexing_its_own_array_is_refused(self):
        with self.assertRaises(window.AddressWindowError):
            self.derive(vmemmap_skew=4)        # no whole struct page apart
        with self.assertRaises(window.AddressWindowError):
            self.derive(vmemmap_skew=0x100000)  # array below the base

    def test_missing_base_symbol_is_refused(self):
        image, segments, symbols = synthetic()
        with self.assertRaises(window.AddressWindowError):
            window.derive_managed_page_window(
                image, segments, [s for s in symbols
                                  if s['name'] != 'phys_base'],
                RUNTIME_VIRTUAL_BASE)

    def test_both_arms_of_the_successor_phys_addr(self):
        physical, arm = window.physical_address(
            0xFFFFFFFF906EAD60, 0, 0xFFFF888000000000)
        self.assertEqual((arm, physical), ('kernel-map', 0x106EAD60))
        physical, arm = window.physical_address(
            0xFFFF888002B10000, 0, 0xFFFF888000000000)
        self.assertEqual((arm, physical), ('direct-map', 0x2B10000))


@unittest.skipUnless((RUNTIME_DIR / 'successor-runtime.bin').is_file(),
                     'frozen successor runtime image is not built')
class FrozenImageTests(unittest.TestCase):
    """The same invariant on the real artifact, and what it rules out."""

    @classmethod
    def setUpClass(cls):
        cls.image = (RUNTIME_DIR / 'successor-runtime.bin').read_bytes()
        cls.segments = [json.loads(line) for line in
                        (RUNTIME_DIR / 'runtime-segments.ndjson').read_text()
                        .splitlines()]
        cls.symbols = [json.loads(line) for line in
                       (RUNTIME_DIR / 'runtime-symbols.ndjson').read_text()
                       .splitlines()]
        cls.window = window.derive_managed_page_window(
            cls.image, cls.segments, cls.symbols, RUNTIME_VIRTUAL_BASE)

    def segment_at(self, offset):
        for segment in self.segments:
            if (segment['virtual_offset'] <= offset <
                    segment['virtual_offset'] + segment['bytes']):
                return segment['name']
        return None

    def test_frozen_bases_are_self_consistent(self):
        self.assertEqual(self.window['managed_pages'], 2048)
        self.assertEqual(self.window['physical_start'], 0x2B10000)
        self.assertEqual(self.window['direct_map_start'], 0xFFFF888002B10000)

    def test_a_direct_map_address_resolves_onto_the_page_array(self):
        self.assertTrue(window.resolves_to_page_array(
            self.window, self.window['direct_map_start'],
            RUNTIME_VIRTUAL_BASE))

    def test_the_bpf_map_value_pointer_does_not_resolve(self):
        """The value the canonical program actually holds at the conversion,
        observed as R6 in results/exp-copyimm-kvm-20260918/stdout.log."""
        self.assertFalse(window.resolves_to_page_array(
            self.window, 0xFFFFC9000071DDA8, RUNTIME_VIRTUAL_BASE))

    def test_the_frozen_symbol_va_lands_in_the_initramfs(self):
        """The constant that `d1e51f1` recorded as confirmed by field data.
        It satisfies the verifier because the verifier checks no values; it
        indexes 3.6 MB past the page array, inside the packed initramfs."""
        address = 0xFFFFFFFF906EAD60
        self.assertFalse(window.resolves_to_page_array(
            self.window, address, RUNTIME_VIRTUAL_BASE))
        physical, arm = window.physical_address(
            address, self.window['phys_base'], self.window['page_offset_base'])
        self.assertEqual(arm, 'kernel-map')
        page = (self.window['vmemmap_base'] +
                (physical >> window.PAGE_SHIFT) * window.STRUCT_PAGE_BYTES)
        self.assertEqual(self.segment_at(page - RUNTIME_VIRTUAL_BASE),
                         'successor-initramfs')

    def test_the_consistent_page_offset_base_is_the_arena_base(self):
        """The value that makes every managed page resolve is not fitted: it
        comes out as EBPFOS_ARENA_BASE exactly, because the free-page arena
        sits one slot stride into the arena."""
        arena = next(s for s in self.segments
                     if s['name'] == window.PAGE_ARENA_SEGMENT)
        required = window.required_page_offset_base(
            self.window, arena['virtual_offset'], ARENA_USER_BASE)
        self.assertEqual(required, EBPFOS_ARENA_BASE)
        consistent = dict(self.window, page_offset_base=required)
        for offset in (0, arena['bytes'] // 2, arena['bytes'] - 0x1000):
            self.assertTrue(window.resolves_to_page_array(
                consistent, ARENA_USER_BASE + arena['virtual_offset'] + offset,
                RUNTIME_VIRTUAL_BASE), hex(offset))
        self.assertFalse(window.resolves_to_page_array(
            consistent,
            ARENA_USER_BASE + arena['virtual_offset'] + arena['bytes'],
            RUNTIME_VIRTUAL_BASE))

    def test_the_frozen_page_offset_base_is_still_the_donor_value(self):
        """Pins the open defect. The image inherits the donor kernel's direct
        map base, so an arena-user-base pointer resolves nowhere. Invert this
        assertion together with the runtime-image fix; until then no scalar
        substituted at the conversion can be correct."""
        arena = next(s for s in self.segments
                     if s['name'] == window.PAGE_ARENA_SEGMENT)
        required = window.required_page_offset_base(
            self.window, arena['virtual_offset'], ARENA_USER_BASE)
        self.assertNotEqual(self.window['page_offset_base'], required)
        self.assertEqual(self.window['page_offset_base'], 0xFFFF888000000000)
        self.assertFalse(window.resolves_to_page_array(
            self.window, ARENA_USER_BASE + arena['virtual_offset'],
            RUNTIME_VIRTUAL_BASE))

    def test_a_zero_projection_does_not_resolve(self):
        """What the shipped pointer-copy scalarization actually leaves in the
        register: `b7 .. 00000000`, measured in program.bpf.bin by 8f53c07."""
        self.assertFalse(window.resolves_to_page_array(
            self.window, 0, RUNTIME_VIRTUAL_BASE))


if __name__ == '__main__':
    unittest.main(verbosity=2)
