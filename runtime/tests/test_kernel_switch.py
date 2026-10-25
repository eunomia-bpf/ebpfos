import csv,gzip,io,tempfile,unittest
from pathlib import Path
from runtime.link.kernel_switch import report_kernel_switch
from runtime.measure.measurement import table_rows

class KernelSwitch(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory();self.raw=Path(self.temp.name);self.out=self.raw/'out';self.out.mkdir();self.boot=self.raw/'kvm/priced/server';self.boot.mkdir(parents=True)
  self.row=dict(operation='link-name',observed='1',control_result='0',sequence='1',descriptor='7',requested_from='0',requested_to='1',from_='0',to='1',kernel_result='0',begin_ns='110',end_ns='210',clock_begin_ns='100',clock_end_ns='105',clock='CLOCK_MONOTONIC');self.row['from']=self.row.pop('from_')
 def tearDown(self):self.temp.cleanup()
 def save(self,rows):
  f=io.StringIO();w=csv.DictWriter(f,list(self.row));w.writeheader();w.writerows(rows);(self.boot/'switch-kernel-times.csv.gz').write_bytes(gzip.compress(f.getvalue().encode()))
 def report(self):return report_kernel_switch(self.raw,self.out,dict(clock='CLOCK_MONOTONIC'))
 def test_publish_restore_and_noop_are_separate(self):
  restore=dict(self.row,operation='unlink-name',requested_from='1',requested_to='0',to='0');restore['from']='1'
  noop=dict(self.row,operation='shutdown-name',requested_to='0',to='0')
  self.save([self.row,restore,noop]);self.report();r=table_rows(self.out,'measurement-kernel-switch-costs');self.assertEqual({x['operation']for x in r},{'publish','restore','native_noop'});self.assertEqual({float(x['median_ns'])for x in r},{5,100})
 def test_stale_map_record_is_retained_without_price(self):
  self.save([dict(self.row,observed='0')]);self.report();self.assertEqual(table_rows(self.out,'measurement-kernel-switches')[0]['switch_ns'],'');self.assertFalse((self.out/'measurement-kernel-switch-costs.csv').exists())
 def test_failed_switch_is_retained_without_success_price(self):
  self.save([dict(self.row,kernel_result='-22',control_result='-22')]);self.report();self.assertFalse((self.out/'measurement-kernel-switch-costs.csv').exists())
 def test_mixed_clock_refused(self):
  self.save([dict(self.row,clock='CLOCK_MONOTONIC_RAW')]);self.assertRaisesRegex(AssertionError,'mixed',self.report)
 def test_stale_operands_refused(self):
  self.save([dict(self.row,requested_to='2')]);self.assertRaisesRegex(AssertionError,'operands',self.report)
 def test_reversed_clock_refused(self):
  self.save([dict(self.row,end_ns='109')]);self.assertRaisesRegex(AssertionError,'bracket',self.report)

if __name__=='__main__':unittest.main()
