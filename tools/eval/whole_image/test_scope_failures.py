"""Saved first stops do not establish unobserved E/F gains."""
import unittest
import gzip
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from scope_failures import observed_option, rank, writer_coverage, recipe_policy


class ScopeFailures(unittest.TestCase):
    def test_entry_stop_does_not_become_an_own_body_rejection(self):
        rows = [dict(function='f', compiled=True, own_body_verdict='not_checked',
                     verification='not_checked', verifier_class='load_entry',
                     verifier_message='pointer store: field authority missing for func#0')]
        ranked, candidates, totals = rank(rows)
        self.assertEqual(ranked[0]['stage'], 'body not checked')
        self.assertEqual({r['scope'] for r in candidates}, {'load'})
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

    def test_unchecked_callee_message_does_not_declare_own_loop_reliance(self):
        rows = [dict(function='f', compiled=True, own_body_verdict='not_checked',
                     verifier_class='uncompiled_callee',
                     verifier_message='infinite loop detected at insn 4')]
        _, candidates, _ = rank(rows)
        self.assertEqual([(r['scope'], r['option']) for r in candidates], [('load', 'E')])

    def test_actual_own_field_rejection_retains_both_observations(self):
        rows = [dict(function='f', compiled=True, own_body_verdict='rejected',
                     verifier_class='field_authority',
                     verifier_message='pointer store: field authority missing for func#1')]
        _, candidates, _ = rank(rows)
        self.assertEqual([(r['scope'], r['option']) for r in candidates], [('own', 'F'), ('load', 'F')])

    def test_selected_outcomes_cannot_become_a_post_A_D_whole_image(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            outcomes = root / 'outcomes.jsonl.gz'
            with gzip.open(outcomes, 'wt') as stream:
                stream.write(json.dumps(dict(function='f', compiled=True,
                    own_body_verdict='admitted', load_verification='admitted')) + '\n')
            with gzip.open(root / 'identity.json.gz', 'wt') as stream:
                json.dump(dict(lowering_stages=[['scope', [], 'ebpfos-check-scope<>,verify']]), stream)
            config = root / 'config.json'
            config.write_text(json.dumps(dict(outcomes=str(outcomes), applied_options='ABCD')))
            subprocess.run([sys.executable, str(Path(__file__).with_name('scope_failures.py')),
                            '--config', str(config), '--out', str(root / 'report')],
                           capture_output=True, text=True, check=True)
            counts = json.loads((root / 'report/counts.json').read_text())
            self.assertTrue(counts['direct_recipe_recorded'])
            self.assertTrue(counts['post_A_D_requested'])
            self.assertFalse(counts['post_A_D'])
            self.assertFalse(counts['whole_image'])
            self.assertEqual(counts['own_admitted'], 1)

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
