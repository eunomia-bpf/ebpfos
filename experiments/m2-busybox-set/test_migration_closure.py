"""Host checks that incomplete or mismatching guest evidence is not reported."""
import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location("migration_report", Path(__file__).with_name("run-migration-closure.py"))
report = importlib.util.module_from_spec(spec)
spec.loader.exec_module(report)


def records():
    lines = []
    for seed in range(768):
        mode = seed % 12
        result = 0xffffffea if 1 <= mode <= 7 else 0
        state = [0] * 40
        state[24], state[29] = mode, result
        lines.extend([f"CASE 0 {seed} {result}",
            f"STATE 0 {seed} " + " ".join(f"{word:016x}" for word in state)])
    return "\n".join(lines)


class MigrationEvidence(unittest.TestCase):
    def test_complete_records(self):
        self.assertEqual(report.compare(records(), records())["paired_cases"], 768)

    def test_return_or_post_state_difference(self):
        for replacement in ("CASE 0 0 1", "STATE 0 0 " + "0000000000000001 " * 39 + "0000000000000000"):
            changed = records().splitlines()
            changed[0 if replacement.startswith("CASE") else 1] = replacement
            with self.assertRaises(ValueError): report.compare(records(), "\n".join(changed))

    def test_missing_or_duplicate_records_even_if_both_guests_match(self):
        for changed in ("\n".join(records().splitlines()[:-2]), records() + "\nCASE 0 0 0"):
            with self.assertRaises(ValueError): report.compare(changed, changed)

    def test_independent_specification_failure_even_if_guests_match(self):
        changed = records().splitlines()
        words = changed[1].split()
        words[3 + 30] = "0000000000000001"
        changed[1] = " ".join(words)
        with self.assertRaises(ValueError): report.compare("\n".join(changed), "\n".join(changed))


if __name__ == "__main__": unittest.main()
