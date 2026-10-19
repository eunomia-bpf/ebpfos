"""Regression controls for observed missing-lane and double-counting mistakes."""
import csv,shutil,tempfile,unittest
from unittest.mock import patch
from pathlib import Path
import linked_coverage as coverage

class LaneUnion(unittest.TestCase):
    def test_one_protocol_runtime_refusal_keeps_other_checked_cohorts(self):
        original=coverage.checked_cohort
        bad=coverage.ROOT/'experiments/u-imports/union-pointer-writers-20261018/live/live'
        def refused(path):
            if path==bad:raise RuntimeError('rollback history depth differs')
            return original(path)
        with patch.object(coverage,'checked_cohort',refused):data=coverage.collect()
        pending=[r for r in data['pending']if r['source']==str((bad/'functions.csv').relative_to(coverage.ROOT))]
        self.assertTrue(any('rollback history depth differs'in r['detail']for r in pending))
        names={r['function']for r in data['ledger']}
        self.assertTrue({'bpf_cpumask_clear_cpu','bpf_cpumask_set_cpu'}<=names)
        self.assertGreaterEqual(data['sources'][0]['linked_functions'],2481)

    def test_memory_path_price_excludes_counted_arm_and_retains_natural_path_scope(self):
        source=coverage.ROOT/'experiments/eval/mprotect-path-cost-20261019'
        value=coverage.memory_path_call_cost(source)
        self.assertIn('1.068–1.177× ordinary syscall loop',value)
        self.assertIn('binding unmeasured',value)
        with tempfile.TemporaryDirectory()as temporary:
            root=Path(temporary)
            for name in ['call-summary.csv','engagement.csv']:shutil.copyfile(source/name,root/name)
            # The actual counted original/native ratio is 1.460,which must
            # never replace the separate probe-free prices in the headline.
            data=coverage.rows(root/'call-summary.csv')
            for row in data:
                if row['boot']=='counted':row['original_over_native']='999'
            coverage.write(root/'call-summary.csv',data)
            self.assertEqual(coverage.memory_path_call_cost(root),value)
            hits=coverage.rows(root/'engagement.csv')
            for row in hits:
                if row['variant']=='original'and row['mode']=='unlocked':row['calls']='0'
            coverage.write(root/'engagement.csv',hits)
            with self.assertRaises(AssertionError):coverage.memory_path_call_cost(root)

    def test_plain_raw_citations_retain_checked_lane_sources(self):
        cases=[('Raw: results/u-source-effects-20261018/ (paired queries).','results/u-source-effects-20261018'),
               ('Raw:results/u-storage-layout-20261019/;captured compiler.','results/u-storage-layout-20261019'),
               ('Raw source/control commands and outputs: results/u-write-once-final-20261019/. Captured source.','results/u-write-once-final-20261019'),
               ('Raw output was under results/retired-cohort/. Its analysis and extracts remain.','results/retired-cohort'),
               ('Raw output was under `results/retired-cohort/`; retired after push.','results/retired-cohort'),
               ('Raw: `results/quoted/`.','results/quoted'),
               ('Commands,raw compiler/KVM receipts and link outputs:results/u-storage-declarations-20261019/. The owned active tree is .build/example/.','results/u-storage-declarations-20261019')]
        for text,expected in cases:
            with self.subTest(text=text):self.assertEqual(coverage.raw_reference(text),expected)
        self.assertIsNone(coverage.raw_reference('An unrelated results/example/ path is not a raw citation.'))

    def test_context_repair_withdraws_historical_receipts_without_a_name_blacklist(self):
        withdrawals=coverage.context_source_withdrawals()
        affected={name for values in withdrawals.values()for name in values}
        self.assertEqual(len(affected),46)
        functions,_=coverage.checked_cohort(coverage.ROOT/'experiments/rt-live/image-intake-data/batch-38')
        old={r['function']for r in functions}
        kept=coverage.retained_context_functions('RT-batch-38',functions,withdrawals)
        self.assertNotIn('_raw_spin_lock',{r['function']for r in kept})
        self.assertEqual(old-{r['function']for r in kept},old&withdrawals['RT-batch-38'].keys())
        # A genuinely new checked source is eligible for ordinary readmission.
        self.assertEqual(coverage.retained_context_functions('fresh-checked-cohort',functions,withdrawals),functions)

    def test_nested_named_lane_receipts_add_actual_links_and_keep_byte_checks(self):
        root=coverage.ROOT/'experiments/u-imports'
        expected=root/'union-pointer-writers-20261018/live/live/functions.csv'
        sources=list(coverage.named_lane_sources(root))
        matches=[r for r in sources if r[1]==expected]
        self.assertEqual(len(matches),1)
        self.assertEqual(matches[0][2],root/'union-pointer-writers-20261018/analysis.md')
        functions,metrics=coverage.checked_cohort(expected.parent)
        self.assertEqual(metrics['functions'],27)
        self.assertTrue({'__ns_common_init','put_pipe_info'}<={r['function']for r in functions})
        self.assertEqual(sum(int(r['execution_hits'])for r in functions if r['function']=='put_pipe_info'),16)
        with tempfile.TemporaryDirectory()as d:
            target=Path(d)/'live';shutil.copytree(expected.parent,target)
            rows=coverage.rows(target/'entry-bytes.csv')
            row=next(r for r in rows if int(r['target']))
            row['target']=str(int(row['target'])+1)
            coverage.write(target/'entry-bytes.csv',rows)
            with self.assertRaises(AssertionError):coverage.checked_cohort(target)

    def test_new_live_csv_before_analysis_does_not_stop_other_cohort_refreshes(self):
        analysis=coverage.ROOT/'experiments/u-imports/write-once-proof-20261018/analysis.md'
        read=Path.read_text
        def missing(path,*args,**kwargs):
            if path==analysis:raise FileNotFoundError(path)
            return read(path,*args,**kwargs)
        with patch.object(Path,'read_text',missing):result=coverage.collect()
        names={r['function']for r in result['ledger']}
        self.assertTrue(any(r['status']=='checked cohort awaiting source analysis'and 'write-once-proof'in r['source']for r in result['pending']))
        self.assertTrue(any(r['source_id'].startswith('RT-')for r in result['sources']))
        self.assertGreaterEqual(len(names),2518)

    def test_successful_file_cost_requires_all_selected_bodies_and_probe_free_price(self):
        source=coverage.ROOT/'experiments/eval/task-file-success-costs'
        value=coverage.successful_file_task_cost(source)
        self.assertIn('1.033× syscall window (tmpfs)',value)
        with tempfile.TemporaryDirectory()as d:
            root=Path(d)
            for name in ['summary.csv','engagement.csv','window-contrasts.csv']:shutil.copyfile(source/name,root/name)
            data=coverage.rows(root/'window-contrasts.csv')
            for r in data:
                if r['arm']=='counted':r['middle_vs_faster_native']='999'
            coverage.write(root/'window-contrasts.csv',data)
            self.assertEqual(coverage.successful_file_task_cost(root),value)
            engaged=coverage.rows(root/'engagement.csv');engaged[0]['actual_compiled_entries']='0'
            coverage.write(root/'engagement.csv',engaged)
            with self.assertRaises(AssertionError):coverage.successful_file_task_cost(root)

    def test_file_cost_excludes_observer_prices_and_requires_all_three_witnesses(self):
        source=coverage.ROOT/'experiments/eval/named-file-costs'
        self.assertIn('1.009–1.052× syscall windows',coverage.named_file_call_cost(source))
        for file,key,value in [('engagement.csv','actual_compiled_entries','0'),
                               ('window-contrasts.csv','arm','counted')]:
            with self.subTest(file=file),tempfile.TemporaryDirectory()as d:
                root=Path(d)/'data';shutil.copytree(source,root)
                data=coverage.rows(root/file)
                next(r for r in data if file=='engagement.csv'or(r['arm']=='priced'and r['workload']=='read_null'))[key]=value
                coverage.write(root/file,data)
                with self.assertRaises(AssertionError):coverage.named_file_call_cost(root)

    def test_kernel_call_measurement_requires_real_targets_and_compiled_counts(self):
        source=coverage.ROOT/'experiments/eval/kernel-call-costs'
        ff,metrics=coverage.checked_kernel_measurement(source)
        self.assertEqual(ff[0]['execution_hits'],163840)
        self.assertIn('1.440× ordinary kernel-call loop',coverage.kernel_measurement_call_cost(source))
        repeat=coverage.ROOT/'experiments/eval/framework-measurement'
        if (repeat/'summary.csv').exists():
            self.assertIn('1.461× ordinary kernel-call loop',coverage.kernel_measurement_call_cost(repeat))
            self.assertIn('1.440–1.461× ordinary kernel-call loop',coverage.kernel_measurement_call_cost())
        for file,key,value in [('caller-targets.csv','direct_target','0'),('entry-bytes.csv','word0','0'),('call-counts.csv','calls','0')]:
            with self.subTest(file=file),tempfile.TemporaryDirectory()as d:
                root=Path(d)/'data';shutil.copytree(source,root)
                data=coverage.rows(root/file);next(r for r in data if file!='entry-bytes.csv'or int(r['target']))[key]=value;coverage.write(root/file,data)
                with self.assertRaises(AssertionError):coverage.checked_kernel_measurement(root)

    def test_checked_named_u_calls_reach_the_shared_witness_union(self):
        source=coverage.ROOT/'experiments/u-imports/opaque-storage-20261018/live'
        functions,metrics=coverage.checked_cohort(source)
        self.assertEqual(next(r['execution_hits']for r in functions if r['function']=='__flush_tlb_all'),'16')
        self.assertIn('__flush_tlb_all',coverage.named_cohort_observations(source,functions))
        with tempfile.TemporaryDirectory()as temporary:
            root=Path(temporary)/'data';shutil.copytree(source,root)
            data=coverage.rows(root/'functions.csv');next(r for r in data if r['function']=='__flush_tlb_all')['execution_hits']='17';coverage.write(root/'functions.csv',data)
            with self.assertRaises(AssertionError):coverage.checked_cohort(root)
    def test_legacy_link_rows_do_not_gain_unchecked_witnesses(self):
        with tempfile.TemporaryDirectory()as temporary:
            self.assertEqual(coverage.named_cohort_observations(Path(temporary),[dict(function='body',execution_hits='999')]),[])

    def test_named_cost_uses_probe_free_windows_and_keeps_syscall_scope(self):
        source=coverage.ROOT/'experiments/eval/named-measure'
        value=coverage.named_measurement_call_cost(source)
        self.assertIn('1.042× syscall',value)
        self.assertIn('binding unmeasured',value)
        with tempfile.TemporaryDirectory()as temporary:
            root=Path(temporary)
            for name in ['summary.csv','syscall-contrasts.csv']:shutil.copyfile(source/name,root/name)
            path=root/'syscall-contrasts.csv';data=coverage.rows(path)
            next(r for r in data if r['arm']=='counted')['paired_ratio_median']='999'
            coverage.write(path,data);self.assertEqual(coverage.named_measurement_call_cost(root),value)
            coverage.write(path,[r for r in data if r['arm']!='priced'])
            with self.assertRaises(AssertionError):coverage.named_measurement_call_cost(root)

    def test_source_run_reference_accepts_the_observed_descriptive_label(self):
        for label in ['Raw:','Raw evidence:','Raw output:','Raw output is','Raw commands, complete verifier logs and three-arm outputs:']:
            self.assertEqual(coverage.raw_reference(label+' `results/checked-run/`, retained here.'),'results/checked-run')
        self.assertIsNone(coverage.raw_reference('No source citation; `results/guessed-name/` is not a run receipt.'))

    def test_global_direct_cost_retains_route_and_retained_graph_scope(self):
        source=coverage.ROOT/'experiments/eval/dup3-direct-costs'
        value=coverage.dup3_task_call_cost(source,route='direct')
        self.assertIn('global-direct',value)
        self.assertIn('old graphs retained',value)
        self.assertIn('binding unmeasured',value)
        with tempfile.TemporaryDirectory()as temporary:
            root=Path(temporary)/'data';shutil.copytree(source,root)
            path=root/'comparisons.csv';coverage.write(path,[r for r in coverage.rows(path)if r['boot']=='direct-forward'])
            with self.assertRaises(AssertionError):coverage.dup3_task_call_cost(root,route='direct')

    def test_shared_task_views_keep_real_calls_and_unmeasured_cost(self):
        for name,count,function,calls in [('memory-shared',12,'__x64_sys_mseal',258),('file-effects',13,'__x64_sys_dup3',133),('unshare',14,'__x64_sys_unshare',3),('personality',15,'__x64_sys_personality',266)]:
            functions,metrics=coverage.checked_resident_task_views(coverage.ROOT/'experiments/rt-live'/(name+'-data'))
            self.assertEqual(len(functions),count)
            self.assertEqual(next(r['execution_hits']for r in functions if r['function']==function),calls)
            self.assertEqual(metrics['timing_samples'],0)

    def test_dup3_cost_keeps_both_copy_orders_and_whole_syscall_scope(self):
        source=coverage.ROOT/'experiments/eval/dup3-entry-costs'
        value=coverage.dup3_task_call_cost(source)
        self.assertIn('dup3 task-view',value)
        self.assertIn('binding unmeasured',value)
        for mutation in ['unfinished','missing-reverse']:
            with self.subTest(mutation=mutation),tempfile.TemporaryDirectory()as temporary:
                root=Path(temporary)/'data';shutil.copytree(source,root)
                if mutation=='unfinished':
                    path=root/'result-summary.csv';data=coverage.rows(path)
                    next(r for r in data if r['metric']=='successful_primary_KVM_boots')['value']='3'
                    coverage.write(path,data);self.assertIsNone(coverage.dup3_task_call_cost(root))
                else:
                    path=root/'comparisons.csv';coverage.write(path,[r for r in coverage.rows(path)if r['boot']=='task-forward'])
                    with self.assertRaises(AssertionError):coverage.dup3_task_call_cost(root)

    def test_resident_receipts_are_discovered_without_a_family_name_list(self):
        names={name for name,_,_ in coverage.resident_task_sources(coverage.ROOT/'experiments/rt-live')}
        self.assertTrue({'memory-shared','file-effects','unshare','personality'}<=names)

    def test_early_observer_diagnostic_cannot_add_witnesses(self):
        with tempfile.TemporaryDirectory()as temporary:
            root=Path(temporary)/'data';shutil.copytree(coverage.ROOT/'experiments/rt-live/unshare-data',root)
            path=root/'immediate-observed.csv';data=coverage.rows(path)
            for row in data:row['calls']='999999'
            coverage.write(path,data)
            functions,metrics=coverage.checked_resident_task_views(root)
            self.assertEqual(metrics['explicit_compiled_calls'],663)
            self.assertEqual(metrics['diagnostic_guests'],1)
            self.assertEqual(next(r['execution_hits']for r in functions if r['function']=='__x64_sys_unshare'),3)

    def test_shared_views_refuse_wrong_target_partial_retirement_and_native_observer(self):
        for mutation in ['target','retirement','native','slot']:
            with self.subTest(mutation=mutation),tempfile.TemporaryDirectory()as temporary:
                root=Path(temporary)/'data';shutil.copytree(coverage.ROOT/'experiments/rt-live/file-effects-data',root)
                name={'target':'compiled-bindings.csv','retirement':'leases-leases.csv','native':'arms.csv','slot':'compiled-admission.csv'}[mutation]
                path=root/name;data=coverage.rows(path)
                if mutation=='target':data[0]['target']=format(int(data[0]['target'],16)+8,'x')
                elif mutation=='retirement':
                    row=next(r for r in data if r['stage']=='both-native-tasks-live');row['live']=row['expected_live']='1'
                elif mutation=='native':next(r for r in data if r['role']=='original')['observed']='1'
                else:
                    row=next(r for r in data if r['function']=='__x64_sys_mseal');row['slot']='2'
                    for other in ['compiled-bindings.csv','per-call.csv']:
                        target=root/other;changed=coverage.rows(target)
                        for item in changed:
                            if item['function']=='__x64_sys_mseal':
                                item['slot']='2'
                                if other=='per-call.csv':item['entry_calls']='130'
                        coverage.write(target,changed)
                coverage.write(path,data)
                with self.assertRaises(AssertionError):coverage.checked_resident_task_views(root)

    def test_nested_workload_keeps_the_joint_cohort_and_scoped_calls_separate(self):
        root=coverage.ROOT/'experiments/rt-live/image-intake-data/batch-38'
        functions,_=coverage.checked_cohort(root)
        self.assertEqual(len(functions),2518)
        history,checks,pending=coverage.historical_rt_witnesses(
            [root/'terminal'],{'tty_unthrottle'},set())
        self.assertEqual([(r['function'],r['execution_hits'],r['source_id'])for r in history],
            [('tty_unthrottle',48,'RT-batch-38-terminal')])
        self.assertEqual(history[0]['source_run'],'results/rt-image-intake-20261017-01/batch-38/terminal')
        self.assertTrue(checks)
        self.assertEqual(pending,[])

    def test_resident_derived_view_keeps_real_routing_and_complete_release(self):
        root=coverage.ROOT/'experiments/rt-live/task-derive-data'
        functions,metrics=coverage.checked_derived_task_component(root)
        self.assertEqual((len(functions),metrics['explicit_base_calls'],metrics['new_root_calls'],metrics['compiled_graphs_retired']),(11,22,1,21))
        self.assertEqual(metrics['timing_samples'],0)
        read=coverage.rows
        for mutation in ['wrong-target','leaked-descriptor','unretired-graph','unobserved-new-root']:
            def changed(path):
                data=read(path)
                if mutation=='wrong-target'and path.name=='derived-bindings.csv':data[0]['target']='1'
                if mutation=='leaked-descriptor'and path.name=='controls.csv':data[0]['fd_after']=str(int(data[0]['fd_before'])+1)
                if mutation=='unretired-graph'and path.name=='leases.csv':
                    next(r for r in data if r['stage']=='both-restored-tasks-live')['live']='1'
                if mutation=='unobserved-new-root'and path.name=='derived-bindings.csv':
                    next(r for r in data if r['observed_new_root_calls'].isdigit())['observed_new_root_calls']='0'
                return data
            with self.subTest(mutation=mutation),patch.object(coverage,'rows',side_effect=changed):
                with self.assertRaises(AssertionError):coverage.checked_derived_task_component(root)

    def test_scoped_price_does_not_price_unmeasured_modules_or_observers(self):
        directory=coverage.ROOT/'experiments/wk-whole-kernel/sched-call-cost'
        actual=coverage.scoped_call_cost('Target kernel/sched',directory)
        self.assertIn('1 function: sched_yield 2.21–2.26× syscall',actual)
        self.assertIn('binding unmeasured',actual)
        for label in ['BusyBox paths','VFS core fs/*.c']:
            self.assertEqual(coverage.scoped_call_cost(label,directory),'Unmeasured')
        with patch.object(coverage,'rows',return_value=[r for r in coverage.rows(directory/'contrasts.csv')if not r['arm'].startswith('active')]):
            with self.assertRaises(AssertionError):coverage.scoped_call_cost('Whole image',directory)

    def test_historical_hits_survive_a_later_unsampled_round(self):
        root=coverage.ROOT/'experiments/rt-live/image-intake-data'
        paths=[root/'batch-24',root/'batch-23']
        name='__try_to_del_timer_sync'
        latest={r['function']:r for r in coverage.rows(paths[0]/'functions.csv')}
        self.assertIn(name,latest)
        self.assertEqual(latest[name]['execution_hits'],'not measured')
        history,checks,pending=coverage.historical_rt_witnesses(paths,{name},set())
        self.assertEqual([(r['function'],r['source_id'])for r in history],[(name,'RT-batch-23')])
        self.assertGreater(history[0]['execution_hits'],0)
        self.assertTrue(checks)
        self.assertEqual(pending,[])
        self.assertEqual(coverage.historical_rt_witnesses(reversed(paths),{name},set()),(history,checks,pending))
        # An old positive sample supplies neither a withdrawn binding nor a
        # second witness for an already witnessed canonical function.
        for accepted,observed in [(set(),set()),({name},{name})]:
            with patch.object(coverage,'checked_cohort')as verify:
                self.assertEqual(coverage.historical_rt_witnesses(paths,accepted,observed),([],[],[]))
                verify.assert_not_called()
        # A positive counter in a cohort with incomplete rollback gets no credit.
        with patch.object(coverage,'checked_cohort',side_effect=AssertionError('partial rollback')):
            rejected,checks,pending=coverage.historical_rt_witnesses(paths,{name},set())
        self.assertEqual((rejected,checks),([],[]))
        self.assertEqual(len(pending),1)

    def test_checked_WK_application_and_separate_runtime_refusals(self):
        source=coverage.ROOT/'experiments/wk-whole-kernel/ready-scheduler/live'
        functions,metrics=coverage.checked_cohort(source)
        self.assertEqual({r['function']for r in functions},{'__try_to_del_timer_sync'})
        self.assertEqual(metrics['entry_byte_checks'],10)
        self.assertEqual(metrics['normal_restored'],metrics['failure_restored'])
        self.assertEqual(functions[0]['execution_hits'],'not measured')
        frontier,_=coverage.checked_cohort(coverage.ROOT/'experiments/wk-whole-kernel/callee-closure/live')
        self.assertEqual({r['function']for r in frontier},{'perf_sched_delayed'})
        self.assertEqual(frontier[0]['execution_hits'],'not measured')
        rt=coverage.rows(coverage.ROOT/'experiments/rt-live/image-intake-data/batch-21/functions.csv')
        data=dict(ledger=rt,sources=[dict(source_id='frozenRT21')],snapshot=dict(frozenRT21=dict(functions=rt)))
        gap=coverage.scheduler_gap(data,coverage.SCHEDULER)
        actual=[r for r in gap['functions']if r.get('runtime_cause')=='runtime: replacement result not scalar or void']
        self.assertEqual(len(actual),8)
        self.assertTrue(all(r['own_body_verdict']=='admitted'for r in actual))
        advanced=[r for r in gap['functions']if r['function']in
                  {'sched_set_normal','sched_setattr','sched_setattr_nocheck'}]
        self.assertEqual(len(advanced),3)
        self.assertTrue(all(r['own_body_verdict']=='admitted'and
                            r.get('runtime_cause')=='btf_prototype: arg## modeled lifetime cannot be erased at global call'
                            for r in advanced))
        prior=coverage.ROOT/'experiments/wk-whole-kernel/ordinary-imports/runtime-refusals.csv'
        later=coverage.ROOT/'experiments/wk-whole-kernel/callee-closure/runtime-refusals.csv'
        ordered=coverage.latest_runtime_refusals([prior,later])
        self.assertEqual(ordered,coverage.latest_runtime_refusals([later,prior]))
        for name in {'sched_set_normal','sched_setattr','sched_setattr_nocheck'}:
            self.assertIn('wk-callee-closure-20261017T162604Z',ordered[name]['source_scope'])
            self.assertIn('modeled lifetime',ordered[name]['cause'])
        self.assertEqual(len({r['function']for r in rt+functions+functions})-len(rt),1)
        classes=coverage.rows(source.parent/'tied-class-inputs.csv')
        visible={r['cause']for r in coverage.leading_classes(classes)}
        self.assertIn('runtime: replacement result not scalar or void',visible)
        self.assertIn("btf_prototype: Caller passes invalid args into func## ('<symbol>')",visible)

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
        before=coverage.scheduler_gap(data,coverage.SCHEDULER)
        data['ledger']=rt+p
        joined=coverage.scheduler_gap(data,coverage.SCHEDULER)
        self.assertEqual(before['counts']['compiled_unlinked'],390)
        self.assertEqual(joined['counts']['compiled_unlinked'],387)
        self.assertEqual((before['counts']['admitted_unlinked'],joined['counts']['admitted_unlinked']),(86,83))
        for key in ['named_refusals_unlinked','unchecked_unlinked']:
            self.assertEqual(before['counts'][key],joined['counts'][key])
        self.assertEqual({r['function']for r in before['functions']}-{r['function']for r in joined['functions']},{'__sched_clock_gtod_offset','cond_tick_broadcast_enter','cond_tick_broadcast_exit'})
        data['ledger']=rt
        self.assertEqual(coverage.scheduler_gap(data,coverage.SCHEDULER),before)

    def test_complete_source_cohorts_stay_separate_from_historical_gap(self):
        rt=coverage.rows(coverage.ROOT/'experiments/rt-live/image-intake-data/batch-19/functions.csv')
        data=dict(ledger=rt,sources=[dict(source_id='frozenRT19')],snapshot=dict(frozenRT19=dict(functions=rt)))
        historical=coverage.scheduler_gap(data,coverage.SCHEDULER)
        with tempfile.TemporaryDirectory()as temporary:
            directory=Path(temporary);source=coverage.rows(coverage.SCHEDULER/'functions.csv')
            linked={r['function']for r in rt}
            changed=next(r for r in source if r['compiled']=='0'and r['function']not in linked)
            changed.update(compiled='1',own_body_verdict='admitted',cause='',load_rc='0')
            coverage.write(directory/'functions.csv',source)
            with patch.object(coverage,'scheduler_source',return_value=directory):
                current=coverage.scheduler_gap(data)
            self.assertEqual(current['counts']['compiled_unlinked'],historical['counts']['compiled_unlinked']+1)
            self.assertEqual(current['source'],str(directory))
            self.assertEqual(coverage.scheduler_gap(data,coverage.SCHEDULER),historical)
            coverage.write(directory/'functions.csv',source[:-1])
            with self.assertRaises(AssertionError):coverage.scheduler_gap(data,directory)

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

    def test_split_runtime_receipts_and_native_counts(self):
        source=coverage.ROOT/'experiments/u-imports/sized-object-contracts-20261017/live'
        raw=coverage.ROOT/'results/u-scheduler-ownership-20261017'
        published=coverage.ROOT/'experiments/wk-whole-kernel/linked-coverage/source-cohorts/sized-object-contracts-20261017'
        with tempfile.TemporaryDirectory()as temporary:
            normal=Path(temporary)/'normal';normal.mkdir()
            for p in published.glob('*.csv'):shutil.copyfile(p,normal/p.name)
            functions,metrics,records=coverage.checked_split_cohort(source,raw,normal)
            self.assertEqual({r['function']:r['execution_hits']for r in functions},{'activate_task':979,'enqueue_task':0,'deactivate_task':0})
            self.assertEqual(metrics['entry_byte_checks'],30)
            self.assertEqual(metrics['decoded_nonzero_targets'],24)
            for name,data in records.items():coverage.write(normal/(name+'.csv'),data)
            # Pushed extracts must survive the owning lane's later raw retirement.
            again=coverage.checked_split_cohort(source,Path(temporary)/'retired',normal)
            self.assertEqual(again[:2],(functions,metrics))
        for mutation in ['wrong-jump','short-rollback','native-only-hits']:
            with self.subTest(mutation=mutation),tempfile.TemporaryDirectory()as temporary:
                root=Path(temporary)/'source';root.mkdir()
                for name in ['compiled-linked','failure-linked','summaries','compiled-entry-bytes','failure-entry-bytes','call-counts','compiled-sample-misses']:
                    shutil.copyfile(source/(name+'.csv'),root/(name+'.csv'))
                name={'wrong-jump':'compiled-entry-bytes','short-rollback':'summaries','native-only-hits':'call-counts'}[mutation];data=coverage.rows(root/(name+'.csv'))
                if mutation=='wrong-jump':data[0]['word0']=str(int(data[0]['word0'])^256)
                elif mutation=='short-rollback':next(r for r in data if r['arm']=='failure')['rolled_back']='2'
                else:
                    for r in data:
                        if r['arm']=='compiled':r['calls']='0'
                coverage.write(root/(name+'.csv'),data)
                if mutation=='native-only-hits':
                    normal=Path(temporary)/'normal';normal.mkdir()
                    for p in published.glob('*.csv'):shutil.copyfile(p,normal/p.name)
                    expected=coverage.rows(normal/'functions.csv')
                    for r in expected:r['execution_hits']='0'
                    coverage.write(normal/'functions.csv',expected)
                    ff,mm,_=coverage.checked_split_cohort(root,raw,normal)
                    self.assertEqual(mm['positive_compiled_calls'],0)
                    self.assertTrue(all(r['execution_hits']==0 for r in ff))
                else:
                    with self.assertRaises(AssertionError):coverage.checked_split_cohort(root,raw,Path(temporary)/'normal')

if __name__=='__main__':unittest.main()
