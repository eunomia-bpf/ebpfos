#!/usr/bin/env python3
"""Ensure caller-context retries stay localized to the measured member."""
import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location("retry", Path(__file__).with_name("retry-policy.py"))
retry = importlib.util.module_from_spec(spec)
spec.loader.exec_module(retry)


class PolicyTests(unittest.TestCase):
    def test_localized_failure(self):
        entries = [{"symbol": "member", "policy": "global"}]
        log = "Caller passes invalid args into func#2 ('member')\nLK_BUNDLE_REJECT"
        self.assertEqual(retry.rejected_member(log, entries), "member")
        validation = "Validating member() func#2...\ninvalid access\nLK_BUNDLE_REJECT"
        self.assertEqual(retry.rejected_member(validation, entries), "member")
        for refused in (log.replace("LK_BUNDLE_REJECT", "LK_ADMITTED"),
                        log.replace("'member'", "'generated_entry'"),
                        validation.replace("invalid access", "Func#2 ('member') is safe for any args")):
            with self.assertRaises(ValueError):
                retry.rejected_member(refused, entries)
        with self.assertRaises(ValueError):
            retry.rejected_member(log, [{"symbol": "member", "policy": "static"}])

    def test_component_diagnostic_feedback(self):
        members = [{"symbol": "member", "policy": "global"}]
        log = ("Validating member() func#1...\nR2 unbounded memory access\n"
               "LK_COMPONENT_RESULT object=/component.o rc=-13 object_programs=2\n")
        self.assertEqual(retry.rejected_member(log, members), "member")
        with self.assertRaises(ValueError):
            retry.rejected_member(log.replace("rc=-13", "rc=0"), members)


if __name__ == "__main__":
    unittest.main()
