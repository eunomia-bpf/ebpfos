"""Host protocol counterexamples; no verifier, runtime or KVM switching proof."""
from copy import deepcopy
from collections import Counter
import unittest
from switch_events import EventModel, EXPECTED_OUTPUT, SLOTS, explore


def drained():
    m = EventModel()
    m.step('a'); m.park(); m.step('b'); m.leave('b')
    return m


def published():
    m = drained(); m.prepare(); m.migrate()
    for slot in SLOTS:
        m.patch(slot)
    m.commit(); m.check()
    return m


class SwitchingEvents(unittest.TestCase):
    def test_every_bounded_interleaving_preserves_operations_and_notifications(self):
        states, edges, finished = explore()
        outcomes = Counter(m.failed or 'forward_and_back' for m in finished)
        self.assertEqual(set(outcomes), {'forward', 'backward', 'forward_and_back'})
        self.assertGreater(states, 100)
        for m in finished:
            self.assertEqual(set(m.output), EXPECTED_OUTPUT)
            self.assertEqual(m.retained(), (722, 35))
            self.assertEqual(m.delivered, {'wake', 'timer'})
            self.assertFalse(m.queue or m.frames or m.waits)
            self.assertIsNone(m.draft_registration)
        print(f'bounded event states={states}, transitions={edges}, terminals={len(finished)}, '
              f'outcomes={dict(outcomes)}')

    def test_abort_preserves_arrivals_after_prepare_and_reverts_partial_bindings(self):
        m = drained(); before = deepcopy(m)
        m.prepare(); m.migrate(); m.patch('timer')
        m.arrive('timer'); m.arrive('wake'); m.abort(); m.check()
        self.assertEqual(m.queue, ('timer', 'wake'))
        self.assertEqual(m.state, before.state)
        self.assertEqual(m.bindings, before.bindings)
        self.assertEqual(m.waits, before.waits)
        self.assertEqual(m.epoch, 0)

    def test_restoring_a_queue_snapshot_loses_an_accepted_arrival(self):
        m = drained(); m.prepare(); old_queue = m.queue
        m.arrive('timer'); m.migrate(); m.abort()
        m.queue = old_queue
        with self.assertRaises(AssertionError):
            m.check()

    def test_reopening_after_one_patch_exposes_a_mixed_call_graph(self):
        m = drained(); m.prepare(); m.migrate(); m.patch('entry')
        m.phase = 'open'
        with self.assertRaises(AssertionError):
            m.check()

    def test_queued_old_callback_address_cannot_run_after_publication(self):
        m = published(); m.arrive('timer'); m.deliver()
        m.frames['timer'] = (0, 3, 0)
        with self.assertRaises(AssertionError):
            m.step('timer')

    def test_pending_timer_uses_rebound_entry_after_forward_and_back(self):
        m = published(); m.arrive('timer'); m.arrive('wake')
        m.close_back(); m.prepare(); m.migrate()
        for slot in SLOTS:
            m.patch(slot)
        m.commit(); m.deliver()
        self.assertEqual(m.frames['timer'], (2, 3, 0))
        m.step('timer'); m.leave('timer'); m.deliver()
        m.resume(); m.step('a'); m.leave('a'); m.check()
        self.assertTrue(m.terminal())
        self.assertEqual(set(m.output), EXPECTED_OUTPUT)

    def test_restoring_pre_forward_state_after_new_effects_loses_operations(self):
        m = published(); before = m.retained()
        m.arrive('wake'); m.deliver(); m.resume(); m.step('a'); m.leave('a')
        m.close_back(); m.prepare(); m.migrate()
        self.assertNotEqual(m.retained(), before)
        m.set_retained(*before)
        with self.assertRaises(AssertionError):
            m.check()

    def test_wrong_reorder_is_detected_with_distinct_retained_fields(self):
        m = drained(); m.prepare(); m.migrate()
        cursor, added, total = m.state
        self.assertNotEqual(total, cursor)
        m.state = (total, added, cursor)
        with self.assertRaises(AssertionError):
            m.check()

    def test_restart_from_zero_would_duplicate_the_completed_first_step(self):
        m = published(); m.arrive('wake'); m.deliver()
        m.waits['a'] = (1, 0)
        m.resume()
        with self.assertRaises(AssertionError):
            m.step('a')

    def test_migration_or_new_dispatch_requires_quiescence_and_admission(self):
        m = EventModel()
        with self.assertRaises(AssertionError):
            m.prepare()
        m = drained()
        with self.assertRaises(AssertionError):
            m.prepare(admitted=False)
        m.arrive('timer')
        with self.assertRaises(AssertionError):
            m.deliver()
        m.prepare(); m.migrate()
        with self.assertRaises(AssertionError):
            m.resume()


if __name__ == '__main__':
    unittest.main()
