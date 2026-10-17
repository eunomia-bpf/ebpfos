"""Regression controls for observed missing-lane and double-counting mistakes."""
import csv,shutil,tempfile,unittest
from pathlib import Path
import linked_coverage as coverage

class LaneUnion(unittest.TestCase):
    def test_frozen_cross_lane_union(self):
        root=coverage.ROOT
        rt=coverage.rows(root/'experiments/rt-live/image-intake-data/batch-14/functions.csv')
        u,_=coverage.checked_cohort(root/'experiments/u-imports/field-storage-layout-20261017/live')
        p=coverage.rows(root/'experiments/p-asm-files/boundary-contract-composition-20261017/scheduler-links.csv')
        names={r['function']for r in rt+u+p+p}
        self.assertEqual(len(names),2265) # duplicate P input must not add another nine
        cut={r['function']for r in coverage.rows(root/'experiments/wk-module-cut/large-members.csv')if r['module']=='kernel/sched'}
        self.assertEqual(len(names&cut),271)
        additions={r['function']for r in p}-{r['function']for r in rt}
        self.assertEqual(additions,{'__sched_clock_gtod_offset','cond_tick_broadcast_enter','cond_tick_broadcast_exit'})
        self.assertLessEqual(additions,cut) # names suggested timekeeping; ownership is scheduler

    def test_incomplete_or_corrupt_receipts_do_not_gain_links(self):
        source=coverage.ROOT/'experiments/u-imports/field-storage-layout-20261017/live'
        for mutation in ['duplicate-name','short-rollback','wrong-target']:
            with self.subTest(mutation=mutation),tempfile.TemporaryDirectory()as temporary:
                root=Path(temporary)
                for name in ['functions.csv','arms.csv','workload.csv','entry-bytes.csv']:shutil.copyfile(source/name,root/name)
                name={'duplicate-name':'functions.csv','short-rollback':'arms.csv','wrong-target':'entry-bytes.csv'}[mutation]
                data=coverage.rows(root/name)
                if mutation=='duplicate-name':data.append(dict(data[0]))
                elif mutation=='short-rollback':next(r for r in data if r['arm']=='failure')['rolled_back']='31'
                else:data[0]['decoded_target']=str(int(data[0]['target'])+1)
                coverage.write(root/name,data)
                with self.assertRaises(AssertionError):coverage.checked_cohort(root)

if __name__=='__main__':unittest.main()
