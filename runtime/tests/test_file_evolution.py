"""Report controls for observed group labels, lifecycle data and paired work."""
import csv
import gzip
import json
from pathlib import Path
import tempfile
import unittest
from runtime.process.file_evolution import collect


class Collection(unittest.TestCase):
 def fixture(self,root):
  directory=root/'data/run-0/object-link';directory.mkdir(parents=True)
  for tag,start,end in [('same',100,200),('candidate',110,180)]:
   row=dict(phase='application',tag=tag,round='0',jobs=1,block_bytes=64,
            blocks_per_job=16,begin_ns=start,end_ns=end,user_us=0,system_us=1,errors=0)
   with gzip.open(directory/(tag+'.csv.gz'),'wt')as stream:
    w=csv.DictWriter(stream,fieldnames=row);w.writeheader();w.writerow(row)
  (directory/'workload-lifecycle.csv.gz').write_bytes(gzip.compress(b'pid,status\n12,0\n'))
  return directory

 def test_control_groups_are_taken_from_observations_not_round_number(self):
  with tempfile.TemporaryDirectory()as temporary:
   root=Path(temporary);self.fixture(root)
   rows=collect([root/'data'],dict(comparisons=[['native','same'],['same','candidate']]),root/'report',root)
   self.assertEqual(len(rows),2)
   self.assertTrue(all(row['jobs']=='1'for row in rows))
   self.assertIn('0.700', (root/'report/analysis.md').read_text())

 def test_different_work_cannot_be_reported_as_a_speedup(self):
  with tempfile.TemporaryDirectory()as temporary:
   root=Path(temporary);directory=self.fixture(root)
   p=directory/'candidate.csv.gz';text=gzip.decompress(p.read_bytes()).decode().replace(',64,16,',',64,8,')
   p.write_bytes(gzip.compress(text.encode()))
   with self.assertRaisesRegex(RuntimeError,'different application work'):
    collect([root/'data'],dict(comparisons=[['same','candidate']]),root/'report',root)

 def test_independent_control_directories_with_the_same_basename_keep_both_boots(self):
  with tempfile.TemporaryDirectory()as temporary:
   root=Path(temporary);self.fixture(root/'first');self.fixture(root/'second')
   rows=collect([root/'first/data',root/'second/data'],dict(comparisons=[['same','candidate']]),root/'report',root)
   self.assertEqual(len({row['boot']for row in rows}),2)
   medians=json.loads(gzip.decompress((root/'paired-medians.json.gz').read_bytes()))
   self.assertEqual(len(medians[0]['boot_medians']),2)

 def test_repeated_inputs_do_not_become_extra_measurements(self):
  with tempfile.TemporaryDirectory()as temporary:
   root=Path(temporary);self.fixture(root)
   with self.assertRaisesRegex(RuntimeError,'duplicate application group'):
    collect([root/'data',root/'data'],dict(comparisons=[['same','candidate']]),root/'report',root)


if __name__=='__main__':unittest.main()
