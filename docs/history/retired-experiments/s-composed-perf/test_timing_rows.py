"""Check lossless timing aggregation and compatibility with recorded logs."""
import unittest
from timing_rows import read_batches


def sample(repeats, raw=True):
    lines = []
    for base in (2048, 4096):
        if raw:
            lines += [f"S_SLOT_SUB_BATCH mode=accounting sample=2 base_calls={base} repeat={i} ns={base + i}"
                      for i in range(repeats)]
        duration = sum(base + i for i in range(repeats))
        lines.append(f"S_SLOT_BATCH mode=accounting sample=2 calls={base * repeats} ns={duration} "
                     f"sub_batches={repeats} base_calls={base}")
    return lines


class TimingRows(unittest.TestCase):
    def test_recorded_and_long_batches(self):
        for repeats in (1, 8, 64):
            for raw in (False, True):
                rows, small, large, actual = read_batches(sample(repeats, raw), "S_SLOT", 1)
                self.assertEqual((small, large, actual), (2048 * repeats, 4096 * repeats, repeats))
                self.assertEqual(len(rows), 1)

    def test_legacy_bridge(self):
        lines = [f"S_BRIDGE_BATCH mode=compiled-bridge sample=2 calls={count} ns=1000"
                 for count in (16384, 32768)]
        self.assertEqual(read_batches(lines, "S_BRIDGE", 8)[1:], (16384, 32768, 8))

    def test_packed_durations(self):
        lines = sample(64, False)
        for base in (2048, 4096):
            durations = ",".join(str(base + i) for i in range(64))
            lines.append(f"S_SLOT_SUB_BATCHES mode=accounting sample=2 base_calls={base} ns={durations}")
        self.assertEqual(read_batches(lines, "S_SLOT", 1)[1:], (131072, 262144, 64))
        with self.assertRaises(AssertionError):
            read_batches(lines + lines[-1:], "S_SLOT", 1)

    def test_missing_raw_duration(self):
        with self.assertRaises(AssertionError):
            read_batches(sample(64)[1:], "S_SLOT", 1)

    def test_duplicate_raw_duration(self):
        lines = sample(64)
        with self.assertRaises(AssertionError):
            read_batches(lines + lines[:1], "S_SLOT", 1)

    def test_changed_sum(self):
        lines = sample(64)
        lines[-1] = lines[-1].replace("ns=", "ns=9")
        with self.assertRaises(AssertionError):
            read_batches(lines, "S_SLOT", 1)

    def test_partial_batch_pair(self):
        with self.assertRaises(AssertionError):
            read_batches(sample(64)[:-1], "S_SLOT", 1)


if __name__ == "__main__":
    unittest.main()
