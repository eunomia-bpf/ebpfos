#!/usr/bin/env python3
"""Admission parsing when guest printk splits human-readable lines."""

import importlib.util
from pathlib import Path
import unittest


spec = importlib.util.spec_from_file_location(
    "load_cut_set", Path(__file__).with_name("load_cut_set.py"))
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class LoadResultTest(unittest.TestCase):
    def test_torn_program_and_case_return_still_admits(self):
        detail = ("PROGRAM CR2: verifier printk\n"
                  "f_probe_entry PA irq trace\n"
                  "SS fd=6\n"
                  "LOAD_RESULT 0\n"
                  "F_CASE_RC 14092_ irq trace\n"
                  "_unit__closure 0\n")
        self.assertTrue(module.loaded("14092", detail))

    def test_explicit_failure_overrides_other_load_marker(self):
        self.assertFalse(module.loaded("1", "PROGRAM f_probe_entry FAIL fd=-2\n"
                                       "LOAD_RESULT 0\n"))
        self.assertFalse(module.loaded("1", "LOAD_RESULT -13\n"))


if __name__ == "__main__":
    unittest.main()
