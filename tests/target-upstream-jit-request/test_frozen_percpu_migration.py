import copy
import struct
import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'tools/component-gen'))
import target_upstream_jit_request as request


class PerCpuReplayTests(unittest.TestCase):
    def setUp(self):
        self.base = 0x100000
        self.source = bytearray(512)
        self.layout = [dict(load_section_id='cpu', section='.data..percpu', virtual_offset=0,
                            bytes=64, alignment=8, origin='canonical-bpf', permissions='rw',
                            donor_resource=False, id='cpu-layout')]
        self.symbols = [dict(id='internal', section_id='cpu', name='slot', bytes=64, section_offset=0),
                        dict(id='external', section_id='other')]
        self.old = [dict(name='slot', section='.data..percpu', bytes=64, virtual_offset=0)]
        self.relocations = [dict(id='external-field', target_section_id='cpu', provider_id='external'),
                            dict(id='internal-field', target_section_id='cpu', provider_id='internal')]
        self.records = [dict(relocation_id='external-field', source_offset=8, target_offset=8,
            status='rebound-unchanged-compiler-initializer', previous_value=self.base+256,
            value=self.base+272, source_certificate_id='old-external', owner_symbol='slot', owner_offset=8),
            dict(relocation_id='internal-field', source_offset=16, target_offset=16,
            status='rebound-unchanged-compiler-initializer', previous_value=self.base+32,
            value=self.base+32, source_certificate_id='old-internal', owner_symbol='slot', owner_offset=16)]
        self.instances = []
        for cpu, delta in enumerate((0, 128, 192, 320)):
            self.instances.append(dict(cpu=cpu, percpu_delta=delta, virtual_offset=delta,
                virtual_address=self.base+delta, template_virtual_address=self.base,
                bytes=64, owner='successor-typed-percpu-arena', native_fallback=0,
                donor_resource=False, id=f'cpu-{cpu}'))
            struct.pack_into('<QQ', self.source, delta+8, self.base+256, self.base+32+delta)
        self.image = bytearray(self.source)
        struct.pack_into('<Q', self.image, 8, self.base+272)

    def replay(self):
        return request.rebind_frozen_percpu_initializers(bytes(self.source), bytes(self.image),
            self.records, self.instances, self.symbols, self.layout, self.relocations, self.base)

    def test_external_target_rebound_all_cpus_internal_stays_cpu_local(self):
        output, records = self.replay()
        for instance in self.instances:
            delta = instance['percpu_delta']
            self.assertEqual(struct.unpack_from('<QQ', output, delta+8),
                             (self.base+272, self.base+32+delta))
        self.assertEqual(len(records), 6)
        self.assertEqual(struct.unpack_from('<Q', self.source, 136)[0], self.base+256)

    def test_runtime_override_preserved_without_interpreting_scalar(self):
        self.source[136:144] = self.image[136:144] = b'RUNTIME!'
        output, records = self.replay()
        self.assertEqual(output[136:144], b'RUNTIME!')
        self.assertEqual(records[0]['status'], 'preserved-runtime-initialized-field')
        self.assertNotIn('value', records[0])

    def test_changed_destination_not_overwritten(self):
        self.image[136] ^= 1
        with self.assertRaisesRegex(request.RequestError, 'overwritten'): self.replay()

    def test_duplicate_cpu_rejected(self):
        self.instances.append(copy.deepcopy(self.instances[1]))
        with self.assertRaisesRegex(request.RequestError, 'instance differs'): self.replay()

    def test_overlapping_instances_rejected(self):
        self.instances[1].update(percpu_delta=32, virtual_offset=32, virtual_address=self.base+32)
        with self.assertRaisesRegex(request.RequestError, 'overlaps|instances overlap'): self.replay()

    def test_new_canonical_section_cannot_overwrite_clone(self):
        self.layout.append(dict(load_section_id='intruder', section='.data', virtual_offset=136,
            bytes=8, alignment=8, origin='canonical-bpf', permissions='rw', donor_resource=False))
        with self.assertRaisesRegex(request.RequestError, 'overlaps current canonical'): self.replay()

    def test_clone_section_alignment_retained(self):
        self.layout[0]['alignment'] = 128
        with self.assertRaisesRegex(request.RequestError, 'lost section alignment'): self.replay()

    def test_outside_runtime_rejected(self):
        self.instances[1].update(percpu_delta=480, virtual_offset=480, virtual_address=self.base+480)
        with self.assertRaisesRegex(request.RequestError, 'instance differs'): self.replay()

    def test_template_geometry_changed_rejected(self):
        self.instances[1]['bytes'] = 32
        with self.assertRaisesRegex(request.RequestError, 'instance differs'): self.replay()

    def test_moved_internal_target_rejected(self):
        self.records[1]['value'] = self.base+40
        with self.assertRaisesRegex(request.RequestError, 'internal target layout changed'): self.replay()

    def test_duplicated_field_rejected(self):
        self.records.append(copy.deepcopy(self.records[0]))
        with self.assertRaisesRegex(request.RequestError, 'fields overlap'): self.replay()

    def test_internal_target_escape_rejected(self):
        self.records[1]['value'] = self.base+80
        with self.assertRaisesRegex(request.RequestError, 'internal target layout changed|internal target escapes'): self.replay()

    def test_field_moves_rejected(self):
        self.records[0]['target_offset'] = 24
        with self.assertRaisesRegex(request.RequestError, 'field layout changed'): self.replay()


if __name__ == '__main__': unittest.main()
