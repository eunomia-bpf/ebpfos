import copy
import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools/component-gen'))
import target_upstream_jit_request as request


class FrozenRuntimeMigrationTests(unittest.TestCase):
    def setUp(self):
        self.base = 0x100000
        self.source = bytearray(256)
        struct.pack_into('<QQ', self.source, 16, self.base + 80, self.base + 84)
        self.source[32:40] = b'RETAINED'
        self.pristine = bytearray(128)
        struct.pack_into('<Q', self.pristine, 8, 100)  # STT_SECTION target offset
        self.old = [{'name': 'owner', 'virtual_offset': 16, 'bytes': 24},
                    {'name': 'target', 'virtual_offset': 80, 'bytes': 8}]
        self.symbols = [
            {'id': 'owner', 'name': 'owner', 'arena': 'successor-state',
             'section_id': 'data', 'section_offset': 0, 'bytes': 24, 'symbol_type': 1},
            {'id': 'target', 'name': 'target', 'arena': 'successor-state',
             'section_id': 'data', 'section_offset': 96, 'bytes': 8, 'symbol_type': 1},
            {'id': 'section', 'name': '', 'arena': 'successor-state',
             'section_id': 'data', 'section_offset': 0, 'bytes': 0, 'symbol_type': 3}]
        self.layout = [{'load_section_id': 'data', 'source_arena': 'successor-state',
                        'source_arena_offset': 0, 'virtual_offset': 64,
                        'bytes': 128, 'permissions': 'rw'}]
        self.relocations = [
            {'id': 'direct', 'target_arena': 'successor-state', 'type': 2,
             'relocation': 'R_BPF_64_ABS64', 'target_section_id': 'data',
             'offset': 0, 'provider_id': 'target', 'addend': 0, 'addend_kind': 'implicit'},
            {'id': 'section', 'target_arena': 'successor-state', 'type': 2,
             'relocation': 'R_BPF_64_ABS64', 'target_section_id': 'data',
             'offset': 8, 'provider_id': 'section', 'addend': 0, 'addend_kind': 'implicit'}]
        self.certificates = [
            {'id': 'old-direct', 'place': self.base + 16, 'isa': 'bpf',
             'type': 'R_BPF_64_ABS64', 'native_fallback': 0, 'applied_value': self.base + 80},
            {'id': 'old-section', 'place': self.base + 24, 'isa': 'bpf',
             'type': 'R_BPF_64_ABS64', 'native_fallback': 0, 'applied_value': self.base + 84}]

    def migrate(self):
        return request.migrate_frozen_runtime_state(
            bytes(self.source), self.old, self.symbols, self.layout,
            self.relocations, self.certificates, bytes(self.pristine), self.base)

    def test_direct_and_section_initializer_rebound_from_new_compiler_bytes(self):
        image, count, records = self.migrate()
        self.assertEqual(count, 2)
        self.assertEqual(struct.unpack_from('<QQ', image, 64), (self.base + 160, self.base + 164))
        self.assertEqual(image[80:88], b'RETAINED')
        self.assertEqual(len(records), 2)
        self.assertTrue(all(r['status'] == 'rebound-unchanged-compiler-initializer' for r in records))
        self.assertEqual(struct.unpack_from('<Q', self.source, 16)[0], self.base + 80)

    def test_changed_runtime_field_preserved_without_pointer_inference(self):
        struct.pack_into('<Q', self.source, 16, self.base + 81)
        original = bytes(self.source)
        image, _, records = self.migrate()
        self.assertEqual(struct.unpack_from('<Q', image, 64)[0], self.base + 81)
        self.assertEqual(records[0]['status'], 'preserved-runtime-initialized-field')
        self.assertNotIn('value', records[0])
        self.assertEqual(struct.unpack_from('<Q', image, 72)[0], self.base + 164)
        self.assertEqual(bytes(self.source), original)

    def test_explicit_section_addend_ignores_encoded_field(self):
        self.relocations[1].update(addend_kind='explicit', addend=4)
        image, _, _ = self.migrate()
        self.assertEqual(struct.unpack_from('<Q', image, 72)[0], self.base + 68)

    def code_target(self, section=False):
        self.layout.append({'load_section_id': 'text', 'source_arena': 'successor-code',
                            'virtual_offset': 192, 'bytes': 64, 'permissions': 'rx'})
        self.symbols.append({'id': 'function', 'name': 'callback', 'arena': 'successor-code',
                             'section_id': 'text', 'section_offset': 16, 'bytes': 16, 'symbol_type': 2})
        self.relocations[0]['provider_id'] = 'function'
        if section:
            self.symbols.append({'id': 'code-section', 'name': '', 'arena': 'successor-code',
                                 'section_id': 'text', 'section_offset': 0, 'bytes': 0, 'symbol_type': 3})
            self.relocations[0]['provider_id'] = 'code-section'
            struct.pack_into('<Q', self.pristine, 0, 16)

    def test_moved_function_initializer_rebound(self):
        for section in (False, True):
            self.setUp()
            self.code_target(section)
            image, _, records = self.migrate()
            self.assertEqual(struct.unpack_from('<Q', image, 64)[0], self.base + 208)
            self.assertEqual(records[0]['previous_value'], self.base + 80)

    def test_code_runtime_override_preserved(self):
        self.code_target()
        struct.pack_into('<Q', self.source, 16, self.base + 88)
        image, _, records = self.migrate()
        self.assertEqual(struct.unpack_from('<Q', image, 64)[0], self.base + 88)
        self.assertEqual(records[0]['status'], 'preserved-runtime-initialized-field')

    def test_code_section_explicit_addend(self):
        self.code_target(True)
        self.relocations[0].update(addend_kind='explicit', addend=16)
        struct.pack_into('<Q', self.pristine, 0, 999)
        image, _, _ = self.migrate()
        self.assertEqual(struct.unpack_from('<Q', image, 64)[0], self.base + 208)

    def test_code_interior_and_one_past_rejected(self):
        for section, offset in [(False, 8), (False, 16), (True, 8), (True, 24), (True, 32)]:
            self.setUp()
            self.code_target(section)
            self.relocations[0].update(addend_kind='explicit', addend=offset)
            with self.subTest(section=section, offset=offset), self.assertRaisesRegex(request.RequestError, 'function'):
                self.migrate()

    def test_implicit_code_section_interior_rejected(self):
        self.code_target(True)
        struct.pack_into('<Q', self.pristine, 0, 24)
        with self.assertRaisesRegex(request.RequestError, 'canonical function identity'):
            self.migrate()

    def test_code_section_authority_rejected(self):
        for key, value in [('source_arena', 'successor-state'), ('permissions', 'rw'), ('load_section_id', 'wrong')]:
            self.setUp()
            self.code_target()
            self.layout[-1][key] = value
            with self.subTest(key=key), self.assertRaisesRegex(request.RequestError, 'code section'):
                self.migrate()

    def test_symbol_copy_must_fit_target_section(self):
        self.symbols[0]['section_offset'] = 120
        self.relocations = []
        with self.assertRaisesRegex(request.RequestError, 'target section'):
            self.migrate()

    def test_conflicting_nonpointer_copy_overlap_rejected(self):
        self.symbols[1]['section_offset'] = 16
        self.relocations = []
        with self.assertRaisesRegex(request.RequestError, 'copies overlap'):
            self.migrate()

    def test_missing_certificate_rejected(self):
        self.certificates.pop(0)
        with self.assertRaisesRegex(request.RequestError, 'one old certificate'):
            self.migrate()

    def test_ambiguous_certificate_rejected(self):
        self.certificates.append(copy.deepcopy(self.certificates[0]))
        with self.assertRaisesRegex(request.RequestError, 'one old certificate'):
            self.migrate()

    def test_tampered_certificate_kind_rejected(self):
        self.certificates[0]['type'] = 'R_BPF_64_64'
        with self.assertRaisesRegex(request.RequestError, 'certificate is invalid'):
            self.migrate()

    def test_section_addend_outside_extent_rejected(self):
        struct.pack_into('<Q', self.pristine, 8, 128)
        with self.assertRaisesRegex(request.RequestError, 'escapes its owned section'):
            self.migrate()

    def test_direct_addend_outside_object_rejected(self):
        struct.pack_into('<Q', self.pristine, 0, 9)
        with self.assertRaisesRegex(request.RequestError, 'escapes its compiler object'):
            self.migrate()

    def test_duplicate_relocation_field_rejected(self):
        self.relocations.append(copy.deepcopy(self.relocations[0]))
        with self.assertRaisesRegex(request.RequestError, 'overwritten|overlap'):
            self.migrate()


if __name__ == '__main__':
    unittest.main()
