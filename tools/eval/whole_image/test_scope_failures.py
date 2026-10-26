"""Saved first stops do not establish unobserved E/F gains."""
import unittest
from scope_failures import observed_option, rank, writer_coverage, recipe_policy


class ScopeFailures(unittest.TestCase):
    def test_entry_stop_does_not_become_an_own_body_rejection(self):
        rows = [dict(function='f', compiled=True, own_body_verdict='not_checked',
                     verification='not_checked', verifier_class='load_entry',
                     verifier_message='pointer store: field authority missing for func#0')]
        ranked, candidates, totals = rank(rows)
        self.assertEqual(ranked[0]['stage'], 'body not checked')
        self.assertEqual({r['scope'] for r in candidates}, {'own', 'load'})
        self.assertEqual(totals['functions'], 1)

    def test_complete_object_failure_preserves_own_admission(self):
        rows = [dict(function='f', compiled=True, own_body_verdict='admitted',
                     verification='verifier_failure', load_verification='verifier_failure',
                     load_verifier_class='loop_bound',
                     load_verifier_message='infinite loop detected at insn 4')]
        ranked, candidates, totals = rank(rows)
        self.assertEqual([r['scope'] for r in ranked], ['load'])
        self.assertEqual(candidates[0]['option'], 'E')
        self.assertEqual(totals['own_admitted'], 1)

    def test_fixed_memory_contract_is_not_type_authority(self):
        self.assertEqual(observed_option('arg#0 fixed memory cannot erase typed write authority'), '')
        self.assertEqual(observed_option('processed 1000000 insns (limit 1000000)'), '')

    def test_sort_by_class_size_and_preserve_compiler_stops(self):
        rows = [dict(function=name, compiled=False, compiler_stage=stage)
                for name, stage in [('a', 'codegen'), ('b', 'codegen'), ('c', 'types')]]
        ranked, _, totals = rank(rows)
        self.assertEqual([r['functions'] for r in ranked], [2, 1, 2, 1])
        self.assertEqual(totals['compiled'], 0)

    def test_type_coverage_counts_functions_and_preserves_unknown(self):
        coverage = writer_coverage([
            dict(function='f', btf_id='3', source='source_layout'),
            dict(function='f', btf_id='4', source='source_layout'),
            dict(function='f', btf_id='0', source='unresolved')])
        rows = [dict(function='f', compiled=False, compiler_stage='codegen')]
        ranked, _, _ = rank(rows, coverage)
        self.assertEqual(ranked[0]['written_type_functions'], 1)
        self.assertEqual(ranked[0]['unresolved_writer_functions'], 1)
        self.assertEqual(rank(rows)[0][0]['written_type_functions'], '')

    def test_loop_shapes_are_candidates_not_observed_rejections(self):
        rows = [dict(function='f', compiled=False, compiler_stage='types')]
        ranked, observed, totals = rank(rows, loops={'f': True})
        self.assertEqual(ranked[0]['protocol_candidate_functions'], 1)
        self.assertEqual(observed, [])
        self.assertNotIn('E_admitted', totals)
        self.assertEqual(rank(rows)[0][0]['protocol_candidate_functions'], '')

    def test_inserted_checks_cannot_supply_the_direct_recipe(self):
        policy = recipe_policy(dict(lowering_stages=[
            ['scope', [], 'ebpfos-check-scope<>,verify'],
            ['loop', [], 'ebpfos-checked-loop-backedges,verify']]))
        self.assertFalse(policy['direct_recipe_recorded'])
        self.assertEqual(policy['retired_check_passes'], ['ebpfos-checked-loop-backedges'])

    def test_missing_internal_scope_does_not_mean_direct(self):
        self.assertFalse(recipe_policy({})['direct_recipe_recorded'])
        self.assertFalse(recipe_policy(dict(lowering_stages=[['types', [], 'verify']]))['direct_recipe_recorded'])

    def test_explicit_direct_recipe_retains_its_scope(self):
        policy = recipe_policy(dict(lowering_stages=[['scope', [], 'ebpfos-check-scope<>,verify']]))
        self.assertTrue(policy['direct_recipe_recorded'])
        self.assertEqual(policy['retired_check_passes'], [])


if __name__ == '__main__':
    unittest.main()
