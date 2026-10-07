"""Host checks that incomplete or mismatching guest evidence is not reported."""
import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location("migration_report", Path(__file__).with_name("run-migration-closure.py"))
report = importlib.util.module_from_spec(spec)
spec.loader.exec_module(report)


def records(round_trip=False,reorder=False):
    lines = []
    for seed in range(768):
        mode = seed % 12
        result = 0xffffffea if 1 <= mode <= 7 and (not reorder or seed>=384) else 0
        state = [0] * 40
        state[30 if round_trip else 24], state[35 if round_trip else 29] = mode, result
        if reorder:
            original=lambda byte: ((seed*37+byte*13)^(seed>>3))&255
            current=lambda byte: original(16+(byte^4))^((0x5a+seed+byte*3)&255)
            target={5:96,6:97,7:95,8:104,9:88,10:105,11:87}.get(mode,16)
            data=bytearray(original(byte) for byte in range(240))
            phase=seed//384
            if phase:
                data[96:104]=bytes(current(byte) for byte in range(8))
                if not result:data[target:target+8]=bytes(current(byte^4) for byte in range(8))
            else:data[96:104]=bytes(original(16+(byte^4)) for byte in range(8))
            state[:30]=[int.from_bytes(data[i:i+8],'little') for i in range(0,240,8)]
            state[31:35]=[96,target,7 if mode==1 else 8,7 if mode==2 else 8] if phase else [16,96,8,8]
            state[39]=phase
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

    def test_reverse_projection_checks_current_state_and_forward_result(self):
        self.assertEqual(report.compare(records(True), records(True), True)["successful_projections"],320)
        for position in (36,37):
            changed=records(True).splitlines()
            words=changed[1].split()
            words[3+position]="0000000000000001"
            changed[1]=" ".join(words)
            with self.assertRaises(ValueError): report.compare("\n".join(changed),"\n".join(changed),True)
    def test_pure_reorder_requires_independent_forward_check(self):
        self.assertEqual(report.compare(records(True,True),records(True,True),True,True)
                         ['pure_reorder_full_forward_checks'],384)
        for seed in (0,384,767):
            for position in (0,11,29,31):
                changed=records(True,True).splitlines()
                row=2*seed+1
                words=changed[row].split()
                words[3+position]=f'{int(words[3+position],16)^1:016x}'
                changed[row]=' '.join(words)
                with self.assertRaisesRegex(ValueError,'independent'):
                    report.compare('\n'.join(changed),'\n'.join(changed),True,True)



if __name__ == "__main__": unittest.main()
