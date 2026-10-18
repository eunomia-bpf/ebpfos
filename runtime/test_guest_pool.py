"""Independent guest scheduling keeps failures and waits for every export."""
import gzip,json,tempfile,threading,unittest
from pathlib import Path
from runtime.guest_pool import run_guests

class GuestPoolTests(unittest.TestCase):
    def test_independent_arms_overlap_before_readback(self):
        with tempfile.TemporaryDirectory()as directory:
            barrier=threading.Barrier(2,timeout=5);finished=[]
            def run(arm):barrier.wait();finished.append(arm)
            path=Path(directory)/'receipt.gz'
            report=run_guests(['native','compiled'],run,jobs=2,receipt=path)
            self.assertEqual(set(finished),{'native','compiled'})
            self.assertTrue(all(r['ok']for r in report['arms']))
            a,b=report['arms']
            self.assertLess(max(a['start_seconds'],b['start_seconds']),min(a['end_seconds'],b['end_seconds']))
            self.assertEqual(json.loads(gzip.decompress(path.read_bytes())),report)

    def test_failure_joins_and_retains_other_arm(self):
        with tempfile.TemporaryDirectory()as directory:
            barrier=threading.Barrier(2,timeout=5);finished=[]
            def run(arm):
                barrier.wait();finished.append(arm)
                if arm=='compiled':raise RuntimeError('kernel fault retained')
            path=Path(directory)/'receipt.gz'
            with self.assertRaisesRegex(RuntimeError,'compiled: RuntimeError: kernel fault retained'):
                run_guests(['native','compiled'],run,jobs=2,receipt=path)
            self.assertEqual(set(finished),{'native','compiled'})
            report=json.loads(gzip.decompress(path.read_bytes()))
            self.assertEqual([r['ok']for r in report['arms']],[True,False])

    def test_serial_option_retains_order(self):
        with tempfile.TemporaryDirectory()as directory:
            finished=[]
            report=run_guests(['native','compiled'],finished.append,jobs=1,receipt=Path(directory)/'receipt.gz')
            self.assertEqual(finished,['native','compiled'])
            self.assertLessEqual(report['arms'][0]['end_seconds'],report['arms'][1]['start_seconds'])

    def test_duplicate_labels_cannot_share_staging(self):
        with self.assertRaisesRegex(ValueError,'unique'):
            run_guests(['native','native'],lambda arm:None,receipt=Path('/unused'))

    def test_worker_limit_is_explicit(self):
        with self.assertRaisesRegex(ValueError,'jobs'):
            run_guests(['native'],lambda arm:None,jobs=4,receipt=Path('/unused'))

if __name__=='__main__':unittest.main()
