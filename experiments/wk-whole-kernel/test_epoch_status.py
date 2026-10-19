"""Prevent the observed mixed-cohort STATUS counts and failure ranking."""
import unittest
from epoch_status import refresh


class EpochStatus(unittest.TestCase):
    def setUp(self):
        self.body = '''# Live results

**Whole image: 3,688/20,965 functions linked in place.**
Since the last distinct value **3,686→3,688: +2/−0 linked** (V +2).

[P9 full delta](old.csv): Last full:11,247 compiled/4,672 own.

[Normalized complete-object first causes](old-causes.csv),old cohort:

| Cause | Functions | Owner |
|---|---:|---|
| Historical storage count | 1549 | U |

Dependency0 belongs to the open-boundary recipe. Source-only counts overlap.

**BusyBox:** 775 compiled/191 own/189 complete loads;old cohort.

**Main usefulness:** GNU id rollback;no application benefit.

**Current epoch prefix:** duplicate prefix prose.
'''
        self.c = dict(common_functions=20224,before_compiled=10822,after_compiled=10810,
                      after_own=4524,after_complete=4452,newly_own_admitted=44,
                      own_admission_lost=72,newly_complete_admitted=51,
                      complete_admission_lost=74,first_PC_changed=405)
        self.b = dict(self.c,common_functions=1012,after_compiled=757,after_own=183,
                      after_complete=181,newly_own_admitted=1,own_admission_lost=9,
                      newly_complete_admitted=1,complete_admission_lost=9,
                      own_cause_changed=38,first_PC_changed=25)
        self.classes = [dict(cause='assembly: inline asm',functions=110,owner='P'),
                        dict(cause='dependency not compiled',functions=0,owner='P/U/V/SC'),
                        dict(cause='codegen: unimplemented opcode',functions=4,owner='U'),
                        dict(cause='kernel-globals: LLVM ERROR: live Linux allocation lacks real kernel storage',functions=1058,owner='U')]
        self.kinds = [dict(kind='scheduler logic and initialization',own_gained=0,own_lost=3),
                      dict(kind='trace-forwarding wrappers',own_gained=0,own_lost=1)]
        self.snapshot = dict(counts=dict(pending=741,total=20965))
    def render(self,body=None,**kwargs):
        return refresh(self.body if body is None else body,'current',self.snapshot,
                       [self.c,self.b],self.classes,self.kinds,[],**kwargs)
    def test_new_counts_and_rank_replace_historical_blocks_together(self):
        body=self.render()
        self.assertNotIn('1549',body);self.assertNotIn('191 own',body)
        self.assertIn('757 compiled/183 own/181 complete loads',body)
        self.assertIn('compiled -12;own +44/−72',body)
        self.assertLess(body.index('| Live allocation'),body.index('| Inline asm'))
        self.assertLess(body.index('| Inline asm'),body.index('| Unimplemented opcode'))
        self.assertLess(body.index('| Unimplemented opcode'),body.index('| Dependency not compiled'))
        self.assertIn('| Dependency not compiled | 0 |',body)
        self.assertNotIn('**Current epoch prefix:**',body)
        self.assertIn('741 pending,excluded from losses',body)
        self.assertIn('Scheduler logic +0/−3;trace wrappers +0/−1',body)
    def test_live_entry_usefulness_and_source_censoring_prose_survive(self):
        body=self.render()
        for line in self.body.splitlines():
            if line.startswith(('**Whole image:','Since the last distinct',
                                '**Main usefulness:','Dependency0')):
                self.assertIn(line,body)
        self.assertEqual(self.render(body),body)
    def test_completed_epoch_and_small_actual_csv_name(self):
        self.snapshot['counts']['pending']=0;self.c['common_functions']=20965
        body=self.render(first_part='functions.csv')
        self.assertIn('Completed epoch: 20,965/20,965',body)
        self.assertNotIn('pending,excluded',body)
        self.assertIn('current/delta/functions.csv',body)
        self.assertNotIn('functions-01.csv',body)
        self.assertIn('Past classes: none',body)


if __name__=='__main__':unittest.main()
