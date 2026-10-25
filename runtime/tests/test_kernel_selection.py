import csv,gzip,tempfile,unittest
from pathlib import Path
from runtime.measure.measurement import report_kernel_selection,table_rows


class KernelSelection(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.raw=Path(self.tmp.name);self.out=self.raw/'tables';self.out.mkdir()
  self.server=self.raw/'kvm/priced/server';self.server.mkdir(parents=True)
  self.row=dict(operation='resident_select',observed='1',control_result='0',sequence='2',descriptor='7',kernel_result='0',begin_ns='110',end_ns='230',clock_begin_ns='100',clock_end_ns='105',clock='CLOCK_MONOTONIC')
 def tearDown(self):self.tmp.cleanup()
 def save(self,rows):
  import io
  f=io.StringIO();w=csv.DictWriter(f,list(self.row),lineterminator='\n');w.writeheader();w.writerows(rows)
  (self.server/'selection-kernel-times.csv.gz').write_bytes(gzip.compress(f.getvalue().encode()))
 def report(self):report_kernel_selection(self.raw,self.out,dict(clock='CLOCK_MONOTONIC'))
 def test_real_brackets_keep_clock_control_and_selection_separate(self):
  self.save([self.row,dict(self.row,sequence='3',end_ns='310')]);self.report()
  data=table_rows(self.out,'measurement-kernel-selection-costs');by={r['window']:r for r in data}
  self.assertEqual(float(by['selection_ns']['median_ns']),160)
  self.assertEqual(float(by['clock_pair_ns']['median_ns']),5)
  self.assertIn('not a global pause',by['selection_ns']['scope'])
 def test_old_manager_without_timing_map_adds_no_measurement(self):
  self.report();self.assertEqual(list(self.out.iterdir()),[])
 def test_unobserved_stale_record_has_no_price(self):
  self.save([dict(self.row,observed='0',begin_ns='0',end_ns='0')]);self.report()
  self.assertEqual(table_rows(self.out,'measurement-kernel-selections')[0]['selection_ns'],'')
  self.assertFalse((self.out/'measurement-kernel-selection-costs.csv').exists())
 def test_mixed_clock_is_not_a_matched_price(self):
  self.save([dict(self.row,clock='CLOCK_MONOTONIC_RAW')])
  with self.assertRaisesRegex(AssertionError,'mixed'):self.report()
 def test_reversed_time_is_refused(self):
  self.save([dict(self.row,end_ns='109')])
  with self.assertRaisesRegex(AssertionError,'clock bracket'):self.report()
 def test_failed_selection_is_retained_without_success_price(self):
  self.save([dict(self.row,control_result='-22',kernel_result='-22')]);self.report()
  self.assertEqual(table_rows(self.out,'measurement-kernel-selections')[0]['control_result'],'-22')
  self.assertFalse((self.out/'measurement-kernel-selection-costs.csv').exists())


if __name__=='__main__':unittest.main()
