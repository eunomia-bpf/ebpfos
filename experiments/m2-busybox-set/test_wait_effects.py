#!/usr/bin/env python3
"""Controls for invented wait-object pairs and unconditional cleanup claims."""
from pathlib import Path
import subprocess
import tempfile
import unittest
import wait_effects as analysis


class WaitEffectsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.directory = tempfile.TemporaryDirectory(prefix='m2-wait-effects-')
        cls.root = Path(cls.directory.name)
        analysis.build(cls.root / 'build.log')
        fixture = analysis.ROOT / 'tools/componentizer/idioms/wait-effects-fixture.ll'
        cls.data = analysis.census(fixture, cls.root / 'census.json', cls.root / 'opt.log',
                                  cls.root / 'after.bc')
        subprocess.run(['opt-18', str(fixture), '-o', str(cls.root / 'before.bc')], check=True)
        cls.functions = {f['function']: f for f in cls.data['functions']}

    @classmethod
    def tearDownClass(cls):
        cls.directory.cleanup()

    def row(self, function):
        pairs = self.functions[function]['candidate_pairs']
        self.assertEqual(len(pairs), 1)
        return pairs[0]

    def test_fixture_bitcode_is_unchanged(self):
        self.assertEqual((self.root / 'before.bc').read_bytes(),
                         (self.root / 'after.bc').read_bytes())

    def test_matching_cleanup_after_wait_retains_alloca_hint(self):
        pair = self.row('paired')
        self.assertTrue(pair['same_operand_pair'])
        self.assertTrue(pair['cleanup_cfg_postdominates'])
        self.assertTrue(pair['registration_dominates_cleanup'])
        self.assertEqual(self.functions['paired']['calls'][0]['entry']['base_hint_kind'], 'alloca')

    def test_head_and_entry_must_both_match(self):
        for name, head, entry in [('wrong_head', False, True), ('wrong_entry', True, False)]:
            pair = self.row(name)
            self.assertEqual(pair['same_head_operand'], head)
            self.assertEqual(pair['same_entry_operand'], entry)
            self.assertFalse(pair['same_operand_pair'])

    def test_earlier_cleanup_does_not_postdominate_later_registration(self):
        pair = self.row('cleanup_first')
        self.assertTrue(pair['same_operand_pair'])
        self.assertFalse(pair['cleanup_cfg_postdominates'])
        self.assertFalse(pair['registration_dominates_cleanup'])

    def test_exit_without_cleanup_remains_open(self):
        pair = self.row('missing_exit')
        self.assertTrue(pair['registration_dominates_cleanup'])
        self.assertFalse(pair['cleanup_cfg_postdominates'])

    def test_alternative_cleanups_are_not_individually_postdominant(self):
        pairs = self.functions['split_cleanups']['candidate_pairs']
        self.assertEqual(len(pairs), 2)
        self.assertTrue(all(p['same_operand_pair'] for p in pairs))
        self.assertFalse(any(p['cleanup_cfg_postdominates'] for p in pairs))

    def test_alias_casts_and_api_families(self):
        self.assertTrue(self.row('alias_and_cast')['same_operand_pair'])
        self.assertEqual(self.functions['alias_and_cast']['calls'][1]['callee'], 'finish_wait')
        self.assertEqual(self.functions['mixed_family']['candidate_pairs'], [])

    def test_loop_site_counts_are_static_not_runtime_registrations(self):
        function = self.functions['repeated_site']
        summary = analysis.summarize([function])
        self.assertEqual(summary['registration_sites'], 1)
        self.assertEqual(summary['registration_sites_with_nominal_pair'], 1)
        self.assertTrue(self.row('repeated_site')['cleanup_cfg_postdominates'])


if __name__ == '__main__':
    unittest.main()
