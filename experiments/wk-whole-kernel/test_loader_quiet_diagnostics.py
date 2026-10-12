#!/usr/bin/env python3
"""Quiet loads retain only actual named independent-body evidence."""
import unittest
import run


class QuietLoaderDiagnostics(unittest.TestCase):
    def apply(self, raw, rc=0):
        row = dict(function='root', compiled=True, admitted=False)
        measured = dict(rc=rc, errno=-rc, stage='load', global_functions=2,
                        verifier_log_level=1, verifier_log_full=False)
        run.apply_verdict(row, measured, raw, '' if not rc else 'BPF program load failed')
        return row

    def test_named_root_survives_quiet_log(self):
        row = self.apply("Func#1 ('root') is safe for any args that match its prototype\n")
        self.assertTrue(row['admitted'])
        self.assertEqual(row['own_body_verdict'], 'admitted')

    def test_loaded_global_membership_cannot_replace_missing_root_check(self):
        row = self.apply("Func#2 ('helper') is safe for any args that match its prototype\n")
        self.assertFalse(row['admitted'])
        self.assertEqual(row['own_body_verdict'], 'not_checked')
        self.assertEqual(row['global_functions'], 2)

    def test_saturated_failed_load_keeps_named_body_but_never_load_success(self):
        row = self.apply("Func#1 ('root') is safe for any args that match its prototype\n", -28)
        self.assertTrue(row['admitted'])
        self.assertNotEqual(row['rc'], 0)
        self.assertNotEqual(row['load_verification'], 'admitted')

    def test_missing_marker_stays_unmeasured(self):
        row = self.apply('processed 100 insns (limit 1000000)\n')
        self.assertFalse(row['admitted'])
        self.assertEqual(row['own_body_verdict'], 'not_checked')


if __name__ == '__main__':
    unittest.main()
