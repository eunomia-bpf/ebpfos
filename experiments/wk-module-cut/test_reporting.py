"""Replay published module rows through the paired reporter without execution."""
import csv
import gzip
import importlib.util
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import Mock, patch

ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('module_cut',Path(__file__).with_name('run.py'))
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
BASE=ROOT/'archive/history/wk-runs/wk-scheduler-cut-20261015T052501Z'


def baseline_rows(source=BASE):
    rows=[]
    for part in sorted(source.glob('functions-*.csv')):
        with part.open() as stream:
            for row in csv.DictReader(stream):
                if row['module']!='kernel/sched':continue
                rows.append(dict(function=row['function'],compiled=row['compiled']=='True',
                    admitted=row['own_body_admitted']=='True',closure_complete=row['closure_complete']=='True',
                    own_body_verdict=row['own_body_verdict'],normalized_cause=row['cause'],
                    failed_subprogram=row['failed_subprogram'],
                    verifier_instruction=int(row['instruction']) if row['instruction'] else None))
    return rows


class ModuleDelta(unittest.TestCase):
    def test_published_caller_position_survives_old_compact_schema(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);before=root/'before';after=root/'after'
            before.mkdir();after.mkdir()
            fields=['module','function','compiled','own_body_admitted','closure_complete',
                    'own_body_verdict','cause','instruction','failed_subprogram']
            with (before/'functions-01.csv').open('w') as stream:
                writer=csv.DictWriter(stream,fieldnames=fields);writer.writeheader()
                writer.writerow(dict(module='kernel/sched',function='caller_blocked',compiled=True,
                    own_body_admitted=False,closure_complete=False,own_body_verdict='not_checked',
                    cause='btf_prototype: Caller passes invalid args into func##',instruction='',
                    failed_subprogram=''))
            (before/'first-stop-functions.csv').write_text(
                'function,current_phase,current_instruction\ncaller_blocked,load_or_dependency,2\n')
            current=dict(function='caller_blocked',compiled=True,admitted=False,closure_complete=False,
                own_body_verdict='not_checked',normalized_cause='btf_prototype: Caller passes invalid args into func##',
                verifier_instruction=None,load_verifier_instruction=2,failed_subprogram='')
            self.assertEqual(module.publish_delta(before,[current],after),{'unchanged first stop':1})
            with (after/'first-stop-functions.csv').open() as stream:
                pair=next(csv.DictReader(stream))
            self.assertEqual((pair['previous_instruction'],pair['current_instruction']),('2','2'))
            # A genuinely different saved caller position stays visible.
            current['load_verifier_instruction']=3
            self.assertEqual(module.publish_delta(before,[current],after),
                {'position changed; direction unestablished':1})
            # Future compact tables retain the load position directly and
            # take precedence over the historical table's older value.
            compact=before/'functions-01.csv'
            with compact.open() as stream:row=next(csv.DictReader(stream))
            row['load_instruction']='4'
            with compact.open('w') as stream:
                writer=csv.DictWriter(stream,fieldnames=list(row));writer.writeheader();writer.writerow(row)
            current['load_verifier_instruction']=4
            self.assertEqual(module.publish_delta(before,[current],after),{'unchanged first stop':1})

    def test_generated_trace_stubs_dispatch_and_formatters_are_not_logic_gains(self):
        generated = ['__probestub_sched_switch', '__traceiter_sched_switch',
                     '__do_trace_sched_switch', '__do_trace_pelt_cfs_tp.4967',
                     'perf_trace_sched_switch', 'trace_event_raw_event_sched_switch',
                     'trace_raw_output_sched_switch']
        names = generated + ['__bpf_trace_sched_switch', '__initstub__sched', 'update_curr']
        before = {name: dict(admitted=False, closure_complete=False) for name in names}
        after = {name: dict(admitted=True, closure_complete=True) for name in names}
        result = {row['kind']: row for row in module.admission_kinds(before, after)}
        self.assertEqual(result['tracepoint/perf instrumentation']['admitted_gains'], 7)
        self.assertEqual(result['trace-forwarding wrappers']['admitted_gains'], 1)
        self.assertEqual(result['boot initstub wrappers']['admitted_gains'], 1)
        self.assertEqual(result['scheduler logic and initialization']['admitted_gains'], 1)
        self.assertEqual(sum(row['admitted_gains'] for row in result.values()), len(names))
        self.assertTrue(all(row['new_real_entry_credit'] == 0 for row in result.values()))

    def test_source_trace_forwarders_and_generated_idle_trace_are_not_scheduler_logic(self):
        names = ['__trace_set_current_state', '__trace_set_need_resched',
                 'call_trace_sched_update_nr_running', 'trace_cpu_idle', 'account_user_time']
        before = {name: dict(admitted=False, closure_complete=False) for name in names}
        after = {name: dict(admitted=True, closure_complete=False) for name in names}
        result = {row['kind']: row for row in module.admission_kinds(before, after)}
        self.assertEqual(result['trace-forwarding wrappers']['admitted_gains'], 3)
        self.assertEqual(result['tracepoint/perf instrumentation']['admitted_gains'], 1)
        self.assertEqual(result['scheduler logic and initialization']['admitted_gains'], 1)

    def test_observed_native_frame_and_storage_stops_have_specific_mechanisms(self):
        self.assertEqual(module.mechanism('native-reconcile: LLVM ERROR: native inline frames require EBPFOS_NATIVE_INLINE_IR')[:2],
                         ('retained native-frame input', 'WK'))
        self.assertEqual(module.mechanism('native-reconcile: LLVM ERROR: native inline template target differs from source module')[:2],
                         ('source ABI phase / checked native-frame import', 'SC / P'))
        self.assertEqual(module.mechanism('kernel-globals: LLVM ERROR: live Linux allocation lacks real kernel storage')[:2],
                         ('typed globals', 'U'))

    def test_old_publisher_kind_extracts_refresh_without_changing_verdict_rows(self):
        from scheduler_kinds import refresh
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);before=root/'before';after=root/'after'
            before.mkdir();after.mkdir()
            for output,admitted in [(before,False),(after,True)]:
                with (output/'functions-01.csv').open('w') as stream:
                    writer=csv.DictWriter(stream,fieldnames=['module','function','compiled',
                        'own_body_admitted','closure_complete']);writer.writeheader()
                    for name in ['__do_trace_sched_switch','update_curr']:
                        writer.writerow(dict(module='kernel/sched',function=name,compiled=True,
                            own_body_admitted=admitted,closure_complete=False))
            source=(after/'functions-01.csv').read_bytes()
            (after/'analysis.md').write_text('[Own-body gains/losses by function kind](admission-gains-by-kind.csv): old stale split.\n')
            status=root/'STATUS.md'
            status.write_text('Target **kernel/sched**: totals unchanged. Own gains/losses: tracepoint/perf instrumentation 0/0; scheduler logic and initialization 2/0. Next pending.\n')
            paths=refresh(after,before,status)
            self.assertEqual((after/'functions-01.csv').read_bytes(),source)
            with (after/'admission-gains-by-kind.csv').open() as stream:
                rows={r['kind']:r for r in csv.DictReader(stream)}
            self.assertEqual(rows['tracepoint/perf instrumentation']['admitted_gains'],'1')
            self.assertEqual(rows['scheduler logic and initialization']['admitted_gains'],'1')
            self.assertEqual(len(paths),4)
            self.assertIn('instrumentation 1/0',(after/'analysis.md').read_text())
            self.assertIn('instrumentation 1/0',status.read_text())
            self.assertIn('totals unchanged.',status.read_text())
            self.assertIn('Next pending.',status.read_text())
            self.assertEqual(len(refresh(after,before)),2)

    def test_fresh_child_publishes_complete_compile_snapshot_before_exit(self):
        with tempfile.TemporaryDirectory() as directory:
            arm=Path(directory)
            rows=baseline_rows()
            (arm/'per-function.jsonl.gz').write_bytes(gzip.compress(
                '\n'.join(json.dumps(row) for row in rows).encode()))
            child=Mock();child.poll.side_effect=[None,0];child.wait.return_value=0
            with patch.object(module.time,'sleep'):
                result=module.wait_with_checkpoints(child,lambda:module.capture_compile_checkpoint(
                    arm,ROOT/'experiments/wk-module-cut/large-members.csv','kernel/sched'))
            snapshot=json.loads(gzip.decompress((arm/'root-compile-checkpoint.json.gz').read_bytes()))
            self.assertEqual(result,0)
            self.assertEqual((snapshot['denominator'],snapshot['compiled']),(827,518))
            self.assertEqual((snapshot['compiler_calls'],snapshot['kvm_calls']),(0,0))
            child.wait.assert_called_once()

    def test_complete_busybox_followup_preserves_original_145_and_refuses_omission(self):
        from regression_followup import publish_busybox
        source=BASE.parent/'wk-busybox-open-scope-20261015T035022Z-result'
        with tempfile.TemporaryDirectory() as directory:
            output=Path(directory)
            for name in ['functions.csv','first-stop-functions.csv']:
                shutil.copyfile(source/name,output/name)
            summary=publish_busybox(output,Path('results/wk-busybox-open-scope-20261015T035022Z'))
            self.assertEqual(summary['measured'],145)
            self.assertEqual(summary['movement'],{'unchanged first stop':133,
                'advanced phase':9,'changed stop; direction unestablished':3})
            with (output/'busybox-145.csv').open() as stream:rows=list(csv.DictReader(stream))
            self.assertTrue(all(row['original_commits'] and row['original_owner'] for row in rows))
            with (output/'functions.csv').open() as stream:
                reader=csv.DictReader(stream);fields=reader.fieldnames
                remaining=[r for r in reader if r['function']!=rows[0]['function']]
            with (output/'functions.csv').open('w') as stream:
                writer=csv.DictWriter(stream,fieldnames=fields,lineterminator='\n')
                writer.writeheader();writer.writerows(remaining)
            with self.assertRaisesRegex(ValueError,'absent from comparison'):
                publish_busybox(output,Path('results/diagnostic'))

    def test_original_busybox_regressions_remain_a_separate_module_intersection(self):
        source=BASE.parent/'wk-sched-forward-refresh-20261015T065209Z'
        with tempfile.TemporaryDirectory() as directory:
            output=Path(directory)
            for name in ['functions-01.csv','first-stop-functions.csv']:
                shutil.copyfile(source/name,output/name)
            summary=module.regression_followup(output)
            self.assertEqual(summary,dict(measured=14,own_body=1,
                movement={'unchanged first stop':14}))
            with (output/'busybox-145-scheduler-counts.csv').open() as stream:
                counts={r['metric']:int(r['functions']) for r in csv.DictReader(stream)}
            self.assertEqual(counts['original BusyBox regressions'],145)
            self.assertEqual(counts['outside this module measurement'],131)
            with (output/'busybox-145-scheduler.csv').open() as stream:
                rows=list(csv.DictReader(stream))
            admitted=[r['function'] for r in rows if r['scheduler_own_body_admitted']=='True']
            self.assertEqual(admitted,['sched_balance_trigger'])
            self.assertTrue(all(r['original_commits'] and r['original_owner'] for r in rows))

    def test_same_published_cohort_has_no_flag_or_first_stop_movement(self):
        with tempfile.TemporaryDirectory() as directory:
            output=Path(directory)
            rows=baseline_rows()
            # Live audited admissions have no failure cause, unlike older CSVs.
            for row in rows:
                if row['admitted']:row['normalized_cause']=None
            movement=module.publish_delta(BASE,rows,output)
            self.assertEqual(movement,{'unchanged first stop':827})
            with (output/'delta.csv').open() as stream:delta=list(csv.DictReader(stream))
            self.assertEqual([int(row['current']) for row in delta],[518,139,92])
            self.assertTrue(all(int(row[key])==0 for row in delta for key in ['gained','lost','net']))

    def test_partial_cohort_cannot_supply_a_full_module_delta(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaisesRegex(ValueError,'cohorts differ'):
                module.publish_delta(BASE,baseline_rows()[:-1],Path(directory))

    def test_published_trace_and_boot_wrappers_do_not_inflate_logic_gains(self):
        cases=[('093420Z','103846Z',(38,0,2,0)),
               ('103846Z','113914Z',(0,1,26,12))]
        for previous,current,expected in cases:
            before=BASE.parent/('wk-sched-compiler-refresh-20261015T'+previous)
            after=BASE.parent/('wk-sched-compiler-refresh-20261015T'+current)
            with self.subTest(current=current), tempfile.TemporaryDirectory() as directory:
                output=Path(directory)
                module.publish_delta(before,baseline_rows(after),output)
                with (output/'admission-gains-by-kind.csv').open() as stream:
                    rows={r['kind']:r for r in csv.DictReader(stream)}
                self.assertEqual((int(rows['trace-forwarding wrappers']['admitted_gains']),
                    int(rows['boot initstub wrappers']['admitted_gains']),
                    int(rows['scheduler logic and initialization']['admitted_gains']),
                    int(rows['scheduler logic and initialization']['admitted_losses'])),expected)
                with (output/'delta.csv').open() as stream:
                    own=next(r for r in csv.DictReader(stream) if r['metric']=='own_body_admitted')
                self.assertEqual(sum(int(r['admitted_gains']) for r in rows.values()),int(own['gained']))
                self.assertEqual(sum(int(r['admitted_losses']) for r in rows.values()),int(own['lost']))
                self.assertTrue(all(r['new_real_entry_credit']=='0' for r in rows.values()))


if __name__=='__main__':unittest.main()
