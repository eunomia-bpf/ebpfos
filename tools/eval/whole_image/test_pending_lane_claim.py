"""An unsupported lane claim cannot block or inflate checked cohort coverage."""
import csv,tempfile,unittest
from pathlib import Path
import linked_coverage as coverage

class PendingLaneClaim(unittest.TestCase):
 def test_orphan_claim_is_withheld_while_completed_cohorts_refresh(self):
  # Real failure: a new lane table appeared before its accepted source receipts.
  name='__bpf_trace_sched_wakeup_template'
  with tempfile.NamedTemporaryFile(mode='w',suffix='.csv',prefix='pending-claim-',
        dir=coverage.ROOT/'experiments/p-asm-files')as stream:
   writer=csv.DictWriter(stream,fieldnames=['function','linked']);writer.writeheader()
   writer.writerow(dict(function=name,linked='1'));stream.flush()
   result=coverage.collect()
   source=str(Path(stream.name).relative_to(coverage.ROOT))
  self.assertTrue(result['ledger'])
  self.assertNotIn(name,{row['function']for row in result['ledger']})
  self.assertTrue(any(row['source']==source and row['detail']==name and
       row['status']=='lane entry claim lacks checked cohort; no link or witness credit'
       for row in result['pending']))
  self.assertTrue(any(row['function_table']==source and row['unaccounted']==name
       for row in result['audit']))

if __name__=='__main__':unittest.main()
