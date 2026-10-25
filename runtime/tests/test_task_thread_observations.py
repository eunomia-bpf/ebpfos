"""Thread ownership regressions from the real shared-runtime SQLite KVM pair."""
import shutil
import tempfile
import unittest
from pathlib import Path
from runtime.link.named_cohort import rows,write
from runtime.process.task_cohort import checked_tables

ROOT=Path(__file__).resolve().parents[2]/'experiments/rt-live/sqlite-threads-20261019-01-data/live'

class ThreadObservations(unittest.TestCase):
    def test_actual_worker_threads_are_credited(self):
        self.assertEqual(checked_tables(ROOT)[1]['positive_compiled_calls'],470)
        counters=rows(ROOT/'task-counts.csv')
        threads=[r for r in counters if r['pid']!=r['tgid']]
        self.assertEqual(sum(int(r['calls'])for r in threads),452)
        self.assertEqual(len({r['pid']for r in threads}),2)

    def refuses(self,change):
        with tempfile.TemporaryDirectory()as temporary:
            target=Path(temporary)/'live';shutil.copytree(ROOT,target)
            counters=rows(target/'task-counts.csv')
            thread=next(r for r in counters if r['pid']!=r['tgid'])
            change(thread,counters,target)
            write(target/'task-counts.csv',counters)
            with self.assertRaises(AssertionError):checked_tables(target)

    def test_known_tid_cannot_authorize_an_unrelated_thread_group(self):
        self.refuses(lambda r,c,p:r.update(tgid='999999'))

    def test_tid_cannot_substitute_for_missing_process_ancestry(self):
        def change(thread,counters,target):
            path=target/'task-parents.csv'
            write(path,[r for r in rows(path)if r['pid']!=thread['tgid']])
        self.refuses(change)

    def test_thread_cannot_claim_an_unoffered_version(self):
        self.refuses(lambda r,c,p:r.update(version='999'))

    def test_thread_cannot_borrow_another_sessions_capabilities(self):
        self.refuses(lambda r,c,p:r.update(session='1'))

    def test_zero_tid_is_not_an_observed_thread(self):
        self.refuses(lambda r,c,p:r.update(pid='0'))

if __name__=='__main__':unittest.main()
