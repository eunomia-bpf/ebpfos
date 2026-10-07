"""Explicit address observations, bounded flow, and deliberate analysis gaps."""
from collections import Counter
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
PLUGIN = ROOT/'.build/m2-idiom-census/pointer-observations.so'
FIXTURE = ROOT/'tools/componentizer/idioms/pointer-observations-fixture.ll'
spec = importlib.util.spec_from_file_location('pointer_report', Path(__file__).with_name('pointer-observations.py'))
report = importlib.util.module_from_spec(spec)
spec.loader.exec_module(report)


class Observations(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.work = Path(cls.temp.name)
        cls.before = FIXTURE.read_bytes()
        subprocess.run(['opt-18', '-load-pass-plugin', PLUGIN,
                        '-passes=ebpfos-pointer-observations', FIXTURE, '-o', cls.work/'after.bc'],
                       env={**os.environ, 'EBPFOS_POINTER_OBSERVATIONS_OUT': str(cls.work/'census.json')}, check=True)
        cls.census = json.loads((cls.work/'census.json').read_text())
        cls.rows = {r['function']: r for r in cls.census['functions']}

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def counts(self, name):
        return Counter(s['category'] for s in self.rows[name]['sites'])

    def test_null_equality_and_order_are_separate(self):
        self.assertEqual(self.counts('equal'), {'pointer_equality': 1})
        self.assertEqual(self.counts('null_only'), {'pointer_null_comparison': 1})
        self.assertEqual(self.counts('ordered'), {'pointer_order': 1})

    def test_hash_flow_to_storage_call_and_return(self):
        self.assertEqual(self.counts('hashed'), {'pointer_to_integer': 1, 'encoded_arithmetic': 1,
                         'encoded_store': 1, 'encoded_call_argument': 1, 'encoded_return': 1})

    def test_tagged_roundtrip_stops_at_pointer(self):
        self.assertEqual(self.counts('roundtrip'), {'pointer_to_integer': 1, 'encoded_arithmetic': 1,
                         'encoded_reconstruction': 1})

    def test_cyclic_phi_converges_without_tainting_independent_counter(self):
        self.assertEqual(self.counts('looped'), {'pointer_to_integer': 1, 'encoded_arithmetic': 1,
                         'encoded_return': 1})

    def test_select_condition_is_observed_without_tainting_values(self):
        self.assertEqual(self.counts('select_condition'), {'pointer_to_integer': 1, 'encoded_control': 1})

    def test_memory_and_callee_returns_remain_gaps(self):
        self.assertEqual(self.counts('load_gap'), {'pointer_to_integer': 1, 'encoded_store': 1})
        self.assertEqual(self.counts('callee_return_gap'), {'pointer_to_integer': 1, 'encoded_call_argument': 1})

    def test_constant_expression_and_vector_origins(self):
        self.assertEqual(len(self.rows['constant_origin']['constant_address_origins']), 1)
        self.assertEqual(self.counts('constant_origin'), {'encoded_arithmetic': 1, 'encoded_return': 1})
        self.assertEqual(self.counts('vector_origin'), {'pointer_to_integer': 1, 'encoded_arithmetic': 1,
                         'encoded_return': 1})

    def test_integer_equality_counts_once_for_two_origins(self):
        self.assertEqual(self.counts('integer_compare'), {'pointer_to_integer': 2, 'encoded_comparison': 1})

    def test_atomic_and_assembly_sinks_without_return_taint(self):
        self.assertEqual(self.counts('atomic_sink'), {'pointer_to_integer': 1, 'encoded_atomic': 2,
                         'encoded_assembly_argument': 1})
        self.assertNotIn('plain_integer', self.rows)

    def test_read_only_ir_and_report_accounting(self):
        self.assertEqual(self.before, FIXTURE.read_bytes())
        subprocess.run(['opt-18', FIXTURE, '-o', self.work/'before.bc'], check=True)
        self.assertEqual((self.work/'before.bc').read_bytes(), (self.work/'after.bc').read_bytes())
        joined = report.summarize(self.census, {'hashed', 'plain_integer'})
        self.assertEqual(joined['traced_functions_with_records'], 1)
        self.assertEqual(sum(r['sites'] for r in joined['classes']), sum(len(r['sites']) for r in self.rows.values()))
        self.assertEqual(joined['functions_with_non_null_records'], len(self.rows)-1)

    def test_candidate_join_deduplicates_without_inventing_type_or_admission(self):
        joined = report.summarize(self.census, set())
        rows = report.join_envelopes(joined, [
            {'name': 'candidate', 'milestone_boundary': True, 'configured': True,
             'assembly_dependency_expansion': {'members': ['hashed', 'equal', 'null_only', 'equal', 'missing']}},
            {'name': 'eventfd', 'configured': False, 'assembly_dependency_expansion': {'members': []}}])
        self.assertEqual(rows[0]['envelope_functions'], 4)
        self.assertEqual(rows[0]['with_records'], 3)
        self.assertEqual(rows[0]['with_non_null_records'], 2)
        self.assertEqual(rows[0]['with_encoded_flow'], 1)
        self.assertEqual(rows[0]['with_pointer_equality'], 1)
        self.assertFalse(rows[1]['configured'])


if __name__ == '__main__':
    unittest.main()
