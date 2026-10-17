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

    def test_scheduler_gap_tracks_other_lane_links_and_withdrawals(self):
        rt=coverage.rows(coverage.ROOT/'experiments/rt-live/image-intake-data/batch-19/functions.csv')
        p=coverage.rows(coverage.ROOT/'experiments/p-asm-files/boundary-contract-composition-20261017/scheduler-links.csv')
        data=dict(ledger=rt,sources=[dict(source_id='frozenRT19')],snapshot=dict(frozenRT19=dict(functions=rt)))
        before=coverage.scheduler_gap(data)
        data['ledger']=rt+p
        joined=coverage.scheduler_gap(data)
        self.assertEqual(before['counts']['compiled_unlinked'],390)
        self.assertEqual(joined['counts']['compiled_unlinked'],387)
        self.assertEqual((before['counts']['admitted_unlinked'],joined['counts']['admitted_unlinked']),(86,83))
        for key in ['named_refusals_unlinked','unchecked_unlinked']:
            self.assertEqual(before['counts'][key],joined['counts'][key])
        self.assertEqual({r['function']for r in before['functions']}-{r['function']for r in joined['functions']},{'__sched_clock_gtod_offset','cond_tick_broadcast_enter','cond_tick_broadcast_exit'})
        data['ledger']=rt
        self.assertEqual(coverage.scheduler_gap(data),before)

    def test_task_component_requires_compiled_hits_and_release(self):
        source=coverage.ROOT/'experiments/eval/agent-evolution/task-agent-component'
        functions,metrics=coverage.checked_task_component(source)
        self.assertEqual({r['function']:r['execution_hits']for r in functions},{'__x64_sys_mmap':960,'__x64_sys_munmap':960})
        self.assertEqual(metrics['graph_releases'],12)
        for mutation in ['native-pid','wrong-count','missing-release']:
            with self.subTest(mutation=mutation),tempfile.TemporaryDirectory()as temporary:
                root=Path(temporary)
                for name in ['observed-entry','observed-programs','observed-admissions','observed-releases','observed-summary','observed-checks']:shutil.copyfile(source/(name+'.csv'),root/(name+'.csv'))
                name='observed-releases'if mutation=='missing-release'else'observed-entry'
                data=coverage.rows(root/(name+'.csv'))
                if mutation=='native-pid':data[0]['pid']=coverage.rows(root/'observed-summary.csv')[0]['control_pid']
                elif mutation=='wrong-count':data[0]['actual']=str(int(data[0]['expected'])-1)
                else:data.pop()
                coverage.write(root/(name+'.csv'),data)
                with self.assertRaises(AssertionError):coverage.checked_task_component(root)

if __name__=='__main__':unittest.main()
