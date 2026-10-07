"""Host reference-graph counterexamples, never KVM switching evidence."""
from collections import Counter
from copy import deepcopy
import unittest
from switch_references import ReferenceModel, address, explore


def publish(model):
    model.prepare()
    for slot in sorted(model.targets):
        model.rebase(slot)
    model.commit(); model.check()


class ReferenceSwitching(unittest.TestCase):
    def test_every_finite_rebind_order_arrival_and_abort_preserves_the_graph(self):
        states, edges, finished = explore()
        outcomes = Counter(m.failed or 'forward_and_back' for m in finished)
        self.assertEqual(set(outcomes), {'forward', 'backward', 'forward_and_back'})
        self.assertGreater(states, 1000)
        for m in finished:
            m.check()
            self.assertTrue(m.delivered)
            self.assertIn('arrival', m.pointers)
        print(f'bounded reference states={states}, transitions={edges}, '
              f'terminals={len(finished)}, outcomes={dict(outcomes)}')

    def test_constant_base_delta_keeps_a_stale_interior_member_offset(self):
        m = ReferenceModel(); m.prepare(); slot = 'wait.cursor'
        m.draft['pointers'][slot] += m.draft['locations']['a'] - m.locations['a']
        m.rebound |= {slot}
        with self.assertRaises(AssertionError): m.check()

    def test_missing_alias_cannot_publish_or_retire_the_old_object(self):
        m = ReferenceModel(); m.prepare()
        for slot in sorted(m.targets.keys() - {'holder.alias'}): m.rebase(slot)
        with self.assertRaises(AssertionError): m.commit()
        # Even a falsely marked complete inventory cannot make the stale alias valid.
        m.rebound |= {'holder.alias'}
        with self.assertRaises(AssertionError): m.commit()

    def test_cycles_and_self_aliases_need_two_phase_object_allocation(self):
        m = ReferenceModel(); before = deepcopy(m)
        publish(m)
        self.assertEqual(m.pointers['a.next'], m.locations['b'])
        self.assertEqual(m.pointers['b.next'], m.locations['a'])
        self.assertEqual(m.pointers['a.self'], m.locations['a'])
        self.assertNotEqual(m.pointers['global'], before.pointers['global'])
        self.assertEqual(m.values, before.values)

    def test_percpu_instances_cannot_be_coalesced_during_relocation(self):
        m = ReferenceModel(); m.prepare()
        m.draft['locations']['cpu1'] = m.draft['locations']['cpu0']
        for slot in sorted(m.targets): m.rebase(slot)
        with self.assertRaises(AssertionError): m.commit()

    def test_root_accepted_after_prepare_joins_rebind_and_survives_abort(self):
        m = ReferenceModel(); m.prepare(); m.arrive()
        for slot in sorted(m.targets.keys() - {'arrival'}): m.rebase(slot)
        with self.assertRaises(AssertionError): m.commit()
        m.abort(); m.check(); m.deliver()
        self.assertEqual(m.pointers['arrival'], address(m.targets['arrival'], m.locations, m.layout))

    def test_replaying_a_preprepare_root_snapshot_loses_an_accepted_reference(self):
        m = ReferenceModel(); saved = dict(m.pointers)
        m.prepare(); m.arrive(); m.abort(); m.pointers = saved
        with self.assertRaises(AssertionError): m.check()

    def test_back_migration_preserves_current_values_and_new_roots(self):
        m = ReferenceModel(); original = deepcopy(m.values)
        publish(m); m.mutate(); m.arrive(); current = deepcopy(m.values)
        publish(m); m.deliver(); m.check()
        self.assertEqual(m.epoch, 2); self.assertEqual(m.layout, 0)
        self.assertEqual(m.values, current); self.assertNotEqual(m.values, original)

    def test_partial_rebind_is_not_available_to_a_wait_resume(self):
        m = ReferenceModel(); m.arrive(); m.prepare(); m.rebase('global')
        with self.assertRaises(AssertionError): m.deliver()
        m.pointers = dict(m.draft['pointers']); m.locations = dict(m.draft['locations'])
        m.layout = m.draft['layout']
        with self.assertRaises(AssertionError): m.check()

    def test_unknown_reference_holder_active_frame_and_unverified_migration_refused(self):
        for kwargs in [{'inventory':['global']}, {'drained':False}, {'admitted':False}]:
            m = ReferenceModel()
            with self.assertRaises(AssertionError): m.prepare(**kwargs)
            self.assertEqual(m.phase, 'open'); self.assertIsNone(m.draft)

    def test_graph_preservation_does_not_establish_cross_selector_pointer_equality(self):
        m = ReferenceModel()
        before = address(('a','object'),m.locations,m.layout) == address(('a','progress'),m.locations,m.layout)
        publish(m); m.check()
        after = address(('a','object'),m.locations,m.layout) == address(('a','progress'),m.locations,m.layout)
        self.assertFalse(before); self.assertTrue(after)
        # The graph passes, yet an address-observing implementation could see a
        # semantic difference. A component abstraction must justify this edit.


if __name__ == '__main__': unittest.main()
