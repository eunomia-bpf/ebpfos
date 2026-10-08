"""Shared memory scheduling: threads and independent batches use one limit."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import select
import subprocess
import sys
import tempfile
import threading
import unittest
from parse_slots import image_parse_slot


class ParseSlots(unittest.TestCase):
    def test_threads_hold_distinct_slots_and_wait_at_capacity(self):
        with tempfile.TemporaryDirectory() as tmp:
            entered=[threading.Event() for _ in range(3)]
            release=threading.Event()
            def reader(index):
                with image_parse_slot(Path(tmp),slots=2):
                    entered[index].set()
                    if not release.wait(5): raise TimeoutError('test reader not released')
            with ThreadPoolExecutor(max_workers=3) as pool:
                futures=[pool.submit(reader,index) for index in range(2)]
                self.assertTrue(entered[0].wait(2)); self.assertTrue(entered[1].wait(2))
                futures.append(pool.submit(reader,2))
                try: self.assertFalse(entered[2].wait(.2))
                finally: release.set()
                for future in futures: future.result(timeout=3)
                self.assertTrue(entered[2].is_set())

    def test_independent_processes_share_slots_and_death_releases_them(self):
        code='''import sys,time
from parse_slots import image_parse_slot
print("waiting",flush=True)
with image_parse_slot(sys.argv[1],slots=1):
 print("acquired",flush=True)
 if sys.argv[2]=="hold": time.sleep(100)
'''
        with tempfile.TemporaryDirectory() as tmp:
            first=subprocess.Popen([sys.executable,'-u','-c',code,tmp,'hold'],stdout=subprocess.PIPE,text=True)
            second=None
            try:
                self.assertEqual(first.stdout.readline().strip(),'waiting')
                self.assertEqual(first.stdout.readline().strip(),'acquired')
                second=subprocess.Popen([sys.executable,'-u','-c',code,tmp,'exit'],stdout=subprocess.PIPE,text=True)
                self.assertEqual(second.stdout.readline().strip(),'waiting')
                self.assertFalse(select.select([second.stdout],[],[],.2)[0])
                first.kill(); first.wait(timeout=3)
                output,_=second.communicate(timeout=3)
                self.assertEqual(output.strip(),'acquired')
                self.assertEqual(second.returncode,0)
            finally:
                for process in [first,second]:
                    if process is not None:
                        if process.poll() is None: process.kill(); process.wait()
                        if process.stdout: process.stdout.close()


if __name__=='__main__': unittest.main()
