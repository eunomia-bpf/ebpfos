import gzip
import json
from pathlib import Path
import tempfile
import unittest

from runtime.measure.native_perf_bpf import callback_rows


class PerfCallbackLogs(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory(dir='/var/tmp', prefix='v-perf-reader-')
        self.addCleanup(self.directory.cleanup)
        self.raw = Path(self.directory.name)

    def write(self, name, text):
        path = self.raw / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(gzip.compress(text.encode()))

    def fixture(self, windows=12):
        output = 'native-perf-bpf,11,1,1,1,1\n'
        self.write('oracle/workload.stdout.gz', output)
        self.write('oracle/workload.stderr.gz', 'native-perf-bpf-counts,32,64\n')
        self.jobs = []
        for index in range(windows):
            self.write(f'f1/native-link/workload{index}.stdout.gz', output)
            self.jobs.append(dict(op='exec', stdout=f'/output/workload{index}.stdout',
                                  errno=0, wait_status=0, children_drained=True))
        self.write('f1/native-link/controller.log.gz', ''.join(
            f'other diagnostic\nnative-perf-bpf-counts,{index + 1},{index + 2}\n'
            for index in range(windows)))
        self.save_jobs()

    def save_jobs(self):
        self.write('f1/native-link/workloads.jsonl.gz', '\n'.join(map(json.dumps, self.jobs)))

    def test_combined_stderr_keeps_numeric_window_order(self):
        self.fixture()
        rows = callback_rows(self.raw, windows=12)
        self.assertEqual(len(rows), 13)
        self.assertEqual(rows[11][1:4], ['workload10.stdout.gz', 'controller.log.gz', 10])
        self.assertEqual(rows[11][6:8], [11, 12])

    def test_missing_counter_record_is_not_an_empty_success(self):
        self.fixture(2)
        self.write('f1/native-link/controller.log.gz', 'native-perf-bpf-counts,32,64\n')
        with self.assertRaisesRegex(ValueError, 'incomplete'):
            callback_rows(self.raw, windows=2)

    def test_reordered_jobs_cannot_relabel_counter_records(self):
        self.fixture(2)
        self.jobs.reverse()
        self.save_jobs()
        with self.assertRaisesRegex(ValueError, 'unordered'):
            callback_rows(self.raw, windows=2)

    def test_failed_job_cannot_supply_successful_callback_evidence(self):
        self.fixture(2)
        self.jobs[0]['wait_status'] = 512
        self.save_jobs()
        with self.assertRaisesRegex(ValueError, 'unsuccessful'):
            callback_rows(self.raw, windows=2)


if __name__ == '__main__':
    unittest.main()
