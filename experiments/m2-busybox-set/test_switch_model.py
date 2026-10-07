#!/usr/bin/env python3
"""Host checks of explicit switching hazards; no admission/execution claim."""
from copy import deepcopy
import unittest
from switch_model import Model, schedules


class Switching(unittest.TestCase):
    def test_concurrent_old_calls_drain_before_migration_and_patch(self):
        states, finished = schedules()
        self.assertGreater(states, 10)
        self.assertEqual(len(finished), 2)  # both observable call orderings
        for model in finished:
            self.assertEqual(model.abstract()[:2], (2, 2))
            self.assertEqual(sorted(model.output), [(1, 0), (2, 0)])
            self.assertEqual(set(model.links.values()), {1})
            self.assertEqual(set(model.ledger.values()), {1})
            self.assertFalse(model.frames)
        print(f'bounded interleaving states={states}, completed schedules={len(finished)}')

    def test_early_callee_patch_is_torn_call_counterexample(self):
        model = Model(); model.enter('a'); model.close()
        model.links['callee'] = 1
        with self.assertRaises(AssertionError): model.step('a')

    def test_unverified_and_active_call_updates_refused(self):
        model=Model(); model.enter('a'); model.close()
        with self.assertRaises(AssertionError): model.prepare(1)
        model.leave('a')
        with self.assertRaises(AssertionError): model.prepare(1, admitted=False)
        with self.assertRaises(AssertionError): model.enter('b')

    def test_wait_restart_preserves_consumed_progress(self):
        model=Model(); model.enter('a'); model.step('a'); model.wait('a')
        model.close(); model.prepare(1); model.commit()
        model.resume('a'); model.step('a'); model.leave('a')
        self.assertEqual(model.output,[(1,0),(1,1)])
        self.assertEqual(model.abstract()[:2],(2,2))

    def test_abort_preserves_active_state_and_effects(self):
        model=Model(); model.enter('a'); model.step('a'); model.wait('a')
        before=deepcopy(model)
        model.close(); model.prepare(1); model.abort()
        self.assertEqual(model.abstract(), before.abstract())
        self.assertEqual(model.links, before.links)
        self.assertEqual(model.ledger, before.ledger)
        self.assertEqual(model.layout, before.layout)
        self.assertEqual(model.epoch, before.epoch)

    def test_switch_back_migrates_current_state_not_snapshot(self):
        model=Model(); snapshot=deepcopy(model)
        model.close(); model.prepare(1); model.commit()
        model.enter('a'); model.step('a'); model.leave('a')
        model.close(); model.prepare(0); model.commit()
        self.assertEqual(model.output,[(1,0)])
        self.assertEqual(model.state,(1,1))
        self.assertEqual(set(model.links.values()),{2})
        self.assertNotEqual(model.abstract(),snapshot.abstract())


if __name__=='__main__': unittest.main()
