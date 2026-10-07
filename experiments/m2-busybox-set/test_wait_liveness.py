#!/usr/bin/env python3
"""Regression controls for lost or invented SSA continuation obligations."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
import wait_liveness as analysis


class LivenessTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.directory = tempfile.TemporaryDirectory(prefix='m2-wait-controls-')
        cls.root = Path(cls.directory.name)
        analysis.build(cls.root / 'build.log')
        fixture = analysis.ROOT / 'tools/componentizer/idioms/wait-liveness-fixture.ll'
        cls.data = analysis.census(fixture, cls.root / 'census.json',
                                  cls.root / 'opt.log', cls.root / 'after.bc')
        subprocess.run(['opt-18', str(fixture), '-o', str(cls.root / 'before.bc')], check=True)
        cls.functions = {f['function']: f for f in cls.data['functions']}

    @classmethod
    def tearDownClass(cls):
        cls.directory.cleanup()

    def call(self, function):
        calls = self.functions[function]['calls']
        self.assertEqual(len(calls), 1)
        return calls[0]

    def live(self, function):
        return {v['name'] for v in self.call(function)['live_across']}

    def test_ir_unchanged(self):
        self.assertEqual((self.root / 'before.bc').read_bytes(),
                         (self.root / 'after.bc').read_bytes())

    def test_dead_and_pre_call_values_not_captured(self):
        self.assertEqual(self.live('straight'), {'keep', 'out'})

    def test_result_is_not_available_before_wait(self):
        self.assertEqual(self.live('result_only'), set())
        call = self.call('result_only')
        self.assertTrue(call['result_live_after_return'])
        self.assertEqual({v['name'] for v in call['local_argument_values']}, {'input'})
        self.assertEqual(self.live('result_and_old'), {'input'})

    def test_phi_uses_only_current_predecessor(self):
        self.assertEqual(self.live('phi_edges'), {'left_value'})

    def test_loop_progress_and_bound_survive(self):
        self.assertEqual(self.live('loop_progress'), {'progress', 'limit'})
        self.assertGreater(self.functions['loop_progress']['dataflow_rounds'], 1)

    def test_previous_dynamic_load_instance_is_killed(self):
        self.assertEqual(self.live('loop_redefines'), {'input', 'condition'})

    def test_absent_ssa_alloca_is_not_absent_memory(self):
        call = self.call('alloca_not_ssa_live')
        self.assertEqual(self.live('alloca_not_ssa_live'), set())
        self.assertEqual([v['name'] for v in call['dominating_allocas']], ['slot'])

    def test_alias_and_clone_recognition(self):
        self.assertEqual(self.call('alias_call')['callee'], 'schedule')
        self.assertEqual(self.live('alias_call'), set())
        self.assertEqual(self.call('compiler_clone')['callee'], 'schedule.llvm.7')

    def test_preemption_is_not_voluntary_wait(self):
        self.assertEqual(self.call('preemption')['category'], 'preemption')

    def test_unresolved_calls_are_outside_selected_inventory(self):
        self.assertNotIn('unclassified', self.functions)

    def test_invoke_preserves_old_value_not_result(self):
        self.assertEqual(self.live('invoke_wait'), {'input'})
        self.assertTrue(self.call('invoke_wait')['invoke'])
        self.assertTrue(self.call('invoke_wait')['result_live_after_return'])

    def test_summary_counts_occurrences_not_unique_values(self):
        summary = analysis.summarize(self.data['functions'])
        self.assertEqual(summary['sites'], 13)
        self.assertEqual(summary['live_values'], self.data['live_value_occurrences'])
        self.assertEqual(summary['live_pointers'], self.data['live_pointer_occurrences'])

    def test_cleared_debug_location_is_not_a_value(self):
        self.assertEqual(self.live('debug_cleared'), set())


class CallerLivenessTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.directory = tempfile.TemporaryDirectory(prefix='m2-wait-caller-controls-')
        cls.root = Path(cls.directory.name)
        analysis.build(cls.root / 'build.log')
        fixture = analysis.ROOT / 'tools/componentizer/idioms/wait-liveness-fixture.ll'
        names = ['nested_caller', 'nested_alias', 'wait_cycle_a', 'wait_cycle_b',
                 'closed_cycle', 'opaque_helper', 'unclassified', 'absent_root']
        callers = cls.root / 'callers.txt'
        callers.write_text('\n'.join(names) + '\n')
        cls.data = analysis.census(fixture, cls.root / 'census.json', cls.root / 'opt.log',
                                  cls.root / 'after.bc', callers=callers)
        subprocess.run(['opt-18', str(fixture), '-o', str(cls.root / 'before.bc')], check=True)
        cls.functions = {f['function']: f for f in cls.data['functions']}

    @classmethod
    def tearDownClass(cls):
        cls.directory.cleanup()

    def test_pass_does_not_change_ir(self):
        self.assertEqual((self.root / 'before.bc').read_bytes(),
                         (self.root / 'after.bc').read_bytes())

    def test_nested_caller_retains_own_state_and_future_result(self):
        call = self.functions['nested_caller']['calls'][0]
        self.assertEqual({v['name'] for v in call['live_across']}, {'saved', 'out'})
        self.assertTrue(call['result_live_after_return'])
        self.assertEqual(call['selection'], 'transitive_direct')
        self.assertEqual(call['direct_path_to_api'], ['result_only', 'schedule_timeout'])

    def test_alias_resolves_to_helper_body(self):
        call = self.functions['nested_alias']['calls'][0]
        self.assertEqual(call['direct_path_to_api'], ['result_only', 'schedule_timeout'])
        self.assertEqual({v['name'] for v in call['live_across']}, {'input'})

    def test_cycle_with_wait_has_finite_shortest_witness(self):
        call = self.functions['wait_cycle_a']['calls'][0]
        self.assertEqual(call['direct_path_to_api'], ['wait_cycle_b', 'schedule'])
        self.assertEqual({v['name'] for v in call['live_across']}, {'saved'})
        kinds = {c['selection'] for c in self.functions['wait_cycle_b']['calls']}
        self.assertEqual(kinds, {'transitive_direct', 'declared_api'})

    def test_unknown_and_wait_free_cycles_are_not_invented_paths(self):
        for name in ['closed_cycle', 'opaque_helper', 'unclassified', 'absent_root']:
            self.assertNotIn(name, self.functions)
        self.assertIn('absent_root', self.data['requested_callers'])

    def test_unselected_waiting_helper_is_not_reported_as_a_caller(self):
        self.assertNotIn('result_only', self.functions)
        self.assertNotIn('straight', self.functions)


if __name__ == '__main__':
    unittest.main()
