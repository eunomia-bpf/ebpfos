import copy
import struct
import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'tools/component-gen'))
import target_upstream_jit_request as request


class SchedulerReplayTests(unittest.TestCase):
    def setUp(self):
        self.base = 0x100000
        self.old = [dict(name='rq', virtual_offset=16, bytes=16, section='.data..percpu'),
                    dict(name='task', virtual_offset=64, bytes=24),
                    dict(name='class', virtual_offset=96, bytes=8)]
        self.symbols = [dict(name='rq', arena='successor-state', section_id='data', section_offset=0, bytes=16),
                        dict(name='task', arena='successor-state', section_id='data', section_offset=144, bytes=24),
                        dict(name='class', arena='successor-constant', section_id='rodata', section_offset=0, bytes=8)]
        self.layout = [dict(load_section_id='data', virtual_offset=16, bytes=168),
                       dict(load_section_id='rodata', virtual_offset=200, bytes=8)]
        self.source = bytearray(512)
        struct.pack_into('<QQ', self.source, 16, self.base+64, self.base+64)
        struct.pack_into('<Q', self.source, 72, self.base+96)
        self.image = bytearray(self.source)
        self.image[16:32] = self.source[16:32]
        self.image[160:184] = self.source[64:88]
        self.instances = [dict(cpu=0, id='frozen-cpu-0', percpu_delta=0,
            owner='successor-typed-percpu-arena', native_fallback=0, donor_resource=False,
            virtual_address=self.base+16, bytes=16,
            runqueue_current_address=self.base+16, runqueue_current_task=self.base+64,
            runqueue_idle_address=self.base+24, runqueue_idle_task=self.base+64,
            scheduler_task_class_address=self.base+72, scheduler_task_class=self.base+96)]

    def replay(self):
        return request.rebind_frozen_scheduler_fields(bytes(self.source), bytes(self.image),
            self.old, self.symbols, self.layout, self.instances, self.base,
            old_layout_identity="sha256:"+"a"*64, new_layout_identity="sha256:"+"a"*64)

    def test_same_size_changed_compiler_layout_rejected(self):
        with self.assertRaisesRegex(request.RequestError, 'layout identity'):
            request.rebind_frozen_scheduler_fields(bytes(self.source), bytes(self.image),
                self.old, self.symbols, self.layout, self.instances, self.base,
                old_layout_identity='sha256:'+'a'*64, new_layout_identity='sha256:'+'b'*64)

    def test_replays_explicit_generated_fields_and_readonly_pointee(self):
        image, records = self.replay()
        self.assertEqual(struct.unpack_from('<QQ', image, 16), (self.base+160, self.base+160))
        self.assertEqual(struct.unpack_from('<Q', image, 168)[0], self.base+200)
        self.assertEqual(len(records), 3)
        self.assertEqual(self.source[16:32], self.image[16:32])

    def test_percpu_delta_and_shared_task_field(self):
        second = copy.deepcopy(self.instances[0]); second.update(cpu=1, id='frozen-cpu-1', percpu_delta=256, virtual_address=self.base+272)
        for field in ('runqueue_current_address', 'runqueue_idle_address'):
            second[field] += 256
        self.source[272:288] = self.source[16:32]
        self.image[272:288] = self.source[16:32]
        self.instances.append(second)
        image, records = self.replay()
        self.assertEqual(struct.unpack_from('<QQ', image, 272), (self.base+160, self.base+160))
        self.assertEqual(len(records), 6)

    def test_changed_source_is_not_reinterpreted_as_a_pointer(self):
        self.source[16] ^= 1
        with self.assertRaisesRegex(request.RequestError, 'frozen certificate'): self.replay()

    def test_unrelated_destination_not_overwritten(self):
        self.image[16] ^= 1
        with self.assertRaisesRegex(request.RequestError, 'destination'): self.replay()

    def test_ambiguous_source_object_rejected(self):
        self.old.append(dict(self.old[0]))
        with self.assertRaisesRegex(request.RequestError, 'one stable'): self.replay()

    def test_changed_object_size_rejected(self):
        self.symbols[1]['bytes'] = 32
        with self.assertRaisesRegex(request.RequestError, 'bounds changed'): self.replay()

    def test_shifted_field_cannot_escape_frozen_cpu_storage(self):
        self.symbols[0]['section_offset'] = 32
        with self.assertRaisesRegex(request.RequestError, 'destination escapes'):
            self.replay()

    def test_readonly_field_rejected(self):
        self.symbols[0]['arena'] = 'successor-constant'
        with self.assertRaisesRegex(request.RequestError, 'not writable'): self.replay()

    def test_target_section_bounds_rejected(self):
        self.layout[1]['bytes'] = 4
        with self.assertRaisesRegex(request.RequestError, 'bounds changed'): self.replay()

    def test_pointee_outside_certified_objects_rejected(self):
        self.instances[0]['scheduler_task_class'] = self.base+99
        with self.assertRaisesRegex(request.RequestError, 'frozen certificate'): self.replay()


if __name__ == '__main__': unittest.main()
