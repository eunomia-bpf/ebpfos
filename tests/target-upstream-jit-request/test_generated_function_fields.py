import copy
import json
from pathlib import Path
import struct
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'tools/component-gen'))
import target_successor_runtime as runtime
import target_upstream_jit_request as request


class GeneratedFunctionFieldsTests(unittest.TestCase):
    def setUp(self):
        self.base = 0x100000
        self.image = bytearray(512)
        self.old = {'id': 'oldfn', 'name': 'callback', 'section_id': 'oldtext',
                    'bytes': 16, 'virtual_offset': 32, 'virtual_address': self.base + 32,
                    'implementation': 'canonical-bpf', 'symbol_type': 2, 'donor_resource': False}
        self.segment = {'id': 'state', 'virtual_offset': 256, 'bytes': 64,
                        'permissions': 'rw', 'donor_resource': False}
        self.certificate = runtime.write_generated_function_pointer(
            self.image, 264, self.old, self.segment, self.base)
        self.target = {'id': 'newfn', 'name': 'callback', 'arena': 'successor-code',
                       'section_id': 'newtext', 'section_offset': 16, 'bytes': 24,
                       'symbol_type': 2, 'donor_resource': False}
        self.layout = {'load_section_id': 'newtext', 'source_arena': 'successor-code',
                       'virtual_offset': 128, 'bytes': 64, 'permissions': 'rx'}

    def rebind(self, certificates=None, targets=None, image=None):
        return request.rebind_generated_function_fields(
            bytes(self.image), bytes(self.image) if image is None else image,
            [self.certificate] if certificates is None else certificates,
            [self.old], [self.target] if targets is None else targets,
            [self.layout], [self.segment], self.base)

    def test_exact_written_function_rebound(self):
        self.assertEqual(struct.unpack_from('<Q', self.image, 264)[0], self.base + 32)
        image, records = self.rebind()
        self.assertEqual(struct.unpack_from('<Q', image, 264)[0], self.base + 144)
        self.assertEqual(image[:264], self.image[:264])
        self.assertEqual(image[272:], self.image[272:])
        self.assertEqual(records[0]['source_function_id'], 'oldfn')
        self.assertEqual(records[0]['target_function_id'], 'newfn')

    def test_runtime_override_preserved(self):
        struct.pack_into('<Q', self.image, 264, 77)
        image, records = self.rebind()
        self.assertEqual(image, self.image)
        self.assertEqual(records[0]['status'], 'preserved-runtime-initialized-field')

    def test_certificate_survives_sorted_manifest_roundtrip(self):
        serialized = json.dumps(self.certificate, sort_keys=True)
        self.certificate = json.loads(serialized)
        image, _ = self.rebind()
        self.assertEqual(struct.unpack_from('<Q', image, 264)[0], self.base + 144)

    def test_missing_duplicate_and_wrong_target_rejected(self):
        for targets in ([], [self.target, copy.deepcopy(self.target)],
                        [dict(self.target, symbol_type=1)], [dict(self.target, arena='successor-state')],
                        [dict(self.target, section_offset=17)], [dict(self.target, section_offset=64)],
                        [dict(self.target, section_id='absent')], [dict(self.target, donor_resource=True)]):
            with self.subTest(targets=targets), self.assertRaises(request.RequestError):
                self.rebind(targets=targets)
        self.layout['permissions'] = 'rw'
        with self.assertRaises(request.RequestError):
            self.rebind()

    def test_tampering_and_overlap_rejected(self):
        with self.assertRaises(request.RequestError):
            self.rebind(certificates=[self.certificate, self.certificate])
        bad = dict(self.certificate, field_offset=272)
        with self.assertRaisesRegex(request.RequestError, 'certificate'):
            self.rebind(certificates=[bad])
        self.old['virtual_address'] += 8
        with self.assertRaisesRegex(request.RequestError, 'old compiler identity'):
            self.rebind()

    def test_other_migration_must_not_overwrite_field(self):
        changed = bytearray(self.image)
        struct.pack_into('<Q', changed, 264, 999)
        with self.assertRaisesRegex(request.RequestError, 'overwritten'):
            self.rebind(image=bytes(changed))

    def test_writer_rejects_unowned_or_outside_field(self):
        for offset, function, segment in [(320, self.old, self.segment),
                (264, dict(self.old, symbol_type=1), self.segment),
                (264, self.old, dict(self.segment, permissions='rx'))]:
            with self.assertRaises(runtime.RuntimeError):
                runtime.write_generated_function_pointer(self.image, offset, function, segment, self.base)


if __name__ == '__main__':
    unittest.main()
