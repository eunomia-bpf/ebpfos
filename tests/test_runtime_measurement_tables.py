import tempfile,unittest
from pathlib import Path
from runtime.measure.measurement import table,table_rows

class MeasurementTables(unittest.TestCase):
 def test_small_extract_keeps_the_existing_bytes(self):
  with tempfile.TemporaryDirectory()as temporary:
   out=Path(temporary);table(out,'jobs',[dict(job=1,result='ok')])
   self.assertEqual((out/'jobs.csv').read_bytes(),b'job,result\n1,ok\n')
 def test_large_quoted_utf8_rows_round_trip_below_the_bound(self):
  data=[dict(job=str(i),result='line,\n'+('é'*400))for i in range(2500)]
  with tempfile.TemporaryDirectory()as temporary:
   out=Path(temporary);table(out,'jobs',data)
   self.assertFalse((out/'jobs.csv').exists())
   self.assertGreater(len(list(out.iterdir())),1)
   self.assertTrue(all(p.stat().st_size<=1_000_000 for p in out.iterdir()))
   self.assertEqual(table_rows(out,'jobs'),data)
   (out/'jobs-other.csv').write_text('unrelated\n')
   table(out,'jobs',[dict(job='last',result='ok')])
   self.assertEqual(table_rows(out,'jobs'),[dict(job='last',result='ok')])
   self.assertEqual(sorted(p.name for p in out.iterdir()),['jobs-other.csv','jobs.csv'])
 def test_indivisible_row_refuses_before_writing_an_oversized_extract(self):
  with tempfile.TemporaryDirectory()as temporary:
   out=Path(temporary)
   with self.assertRaises(ValueError):table(out,'jobs',[dict(result='x'*1_000_000)])
   self.assertEqual(list(out.iterdir()),[])
 def test_valid_large_field_can_be_read(self):
  with tempfile.TemporaryDirectory()as temporary:
   out=Path(temporary);data=[dict(result='x'*200_000)]
   table(out,'jobs',data);self.assertEqual(table_rows(out,'jobs'),data)

if __name__=='__main__':unittest.main()
