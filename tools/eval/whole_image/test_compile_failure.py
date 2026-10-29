"""Infrastructure failures stop this run's extraction, not Linux function bodies."""
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[3]

# Run the orchestration in its own process group: the old bug waits forever
# for a reader after a worker has already failed. The test must reap that
# diagnostic without leaving its reader behind.
SCRIPT = r'''
from pathlib import Path
import sys,json,time,os
from unittest.mock import patch
sys.path.insert(0, str(Path.cwd()/'tools/eval/whole_image'))
import run
from cache_budget import CacheCapacityError
root=Path(sys.argv[1]);mode=sys.argv[2];work=root/'work';work.mkdir()
if mode=='checkpoint':os.environ['P_QUEUE_CHECKPOINT']='1'
else:os.environ.pop('P_QUEUE_CHECKPOINT',None)
(root/'units').write_text('#!/usr/bin/env python3\nimport sys,time,os\nfrom pathlib import Path\na=sys.argv;out=Path(a[a.index("--out")+1]);shard=int(a[a.index("--shard")+1]);shards=int(a[a.index("--shards")+1])\nif os.environ.get("P_QUEUE_CHECKPOINT") and shard:\n while not (out.parent/"results/rows/0.json.gz").exists():time.sleep(.01)\nfor i in range(shard,8,shards):\n (out/(str(i)+".bc")).write_bytes(b"source")\n print(i,flush=True)\n'+('while True:time.sleep(1)\n' if mode in ('capacity','checkpoint') else ''))
(root/'units').chmod(0o755)
def lower(build,source,folder,logs):
 if mode=='capacity':raise CacheCapacityError('offline cache capacity reached')
 if mode=='checkpoint' and source.stem!='0':
  deadline=time.monotonic()+5
  while not (root/'results/rows/0.json.gz').exists():
   if time.monotonic()>deadline:raise RuntimeError('completed row was not published')
   time.sleep(.01)
  raise CacheCapacityError('offline cache capacity reached')
 return 'codegen','ordinary unsupported source',None
with patch('scratch.unit_directory',return_value=work),patch('native_dependencies.native_rows',return_value={}),patch.object(run,'lower',side_effect=lower):
 try:
  rows=run.compile_all(root,root/'results',root/'prepared.bc',[{'id':i,'function':'f'+str(i)}for i in range(8)],2,None)
 except CacheCapacityError as error:
  if mode=='checkpoint':
   import gzip
   row=json.loads(gzip.decompress((root/'results/rows/0.json.gz').read_bytes()))
   assert row['function']=='f0' and row['compiler_stage']=='codegen' and not row['compiled']
   assert list((root/'results/extraction').glob('*.gz'))
   print('completed row and extraction log retained')
  print(type(error).__name__+': '+str(error));raise SystemExit(42)
 assert len(rows)==8 and all(not row['compiled'] for row in rows.values())
 print('all ordinary compiler refusals recorded')
'''


class CompileFailureTest(unittest.TestCase):
    def run_controller(self, mode):
        with tempfile.TemporaryDirectory() as directory:
            process = subprocess.Popen([sys.executable, '-c', SCRIPT, directory, mode],
                cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                text=True, start_new_session=True)
            try:
                stdout, stderr = process.communicate(timeout=15)
                return process.returncode, stdout, stderr
            finally:
                try:
                    os.killpg(process.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                process.communicate()

    def test_cache_capacity_error_stops_readers_and_retains_original_failure(self):
        rc, stdout, stderr = self.run_controller('capacity')
        self.assertEqual(rc, 42, stderr)
        self.assertIn('CacheCapacityError: offline cache capacity reached', stdout)
        self.assertNotIn('extractor shard', stderr)

    def test_ordinary_compiler_refusals_still_produce_all_rows(self):
        rc, stdout, stderr = self.run_controller('refusal')
        self.assertEqual(rc, 0, stderr)
        self.assertIn('all ordinary compiler refusals recorded', stdout)

    def test_worker_failure_keeps_completed_checkpoint_rows_and_extractor_logs(self):
        rc, stdout, stderr = self.run_controller('checkpoint')
        self.assertEqual(rc, 42, stderr)
        self.assertIn('completed row and extraction log retained', stdout)
