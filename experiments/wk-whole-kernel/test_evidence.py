"""Cleanup must retain measured raw when its required publication fails."""
import csv
import gzip
import io
import json
from pathlib import Path
import tempfile
import unittest

from evidence import metadata, render
from retention import preserve_metadata, prune


class Evidence(unittest.TestCase):
    def test_interrupted_failure_receipt_keeps_raw_and_partial_scope(self):
        for payload in [b'', gzip.compress(b'{'), gzip.compress(b'{"failure":1}')[:-5]]:
            with self.subTest(payload=payload), tempfile.TemporaryDirectory() as directory:
                run = Path(directory)/'wk-host-control'; run.mkdir()
                path = run/'batch-failure.json.gz'; path.write_bytes(payload)
                data = metadata(run.parent, run)
                self.assertEqual(path.read_bytes(), payload)
                failure = data['batch-failure.json.gz']['failure']
                self.assertEqual(failure['type'], 'IncompleteFailureRecord')
                self.assertIn(str(len(payload))+' saved bytes', failure['message'])
                text, table = render(run.name, data)
                self.assertIn('IncompleteFailureRecord', text)
                self.assertIn('stock_admission_complete,False', table)

    def test_interrupted_summary_remains_an_error(self):
        with tempfile.TemporaryDirectory() as directory:
            run = Path(directory)/'wk-host-control'; run.mkdir()
            (run/'summary.json.gz').write_bytes(b'')
            with self.assertRaises(ValueError): metadata(run.parent, run)

    def test_runtime_source_bundle_keeps_admitted_auxiliary_callees(self):
        from zipfile import ZipFile
        with tempfile.TemporaryDirectory() as directory:
            run = Path(directory)/'wk-host-control'
            (run/'units').mkdir(parents=True)
            (run/'whole-run-audit.json.gz').write_bytes(gzip.compress(b'{}'))
            for filename, index, name in [('per-function.jsonl.gz', 1, 'original'),
                                          ('auxiliary-functions.jsonl.gz', 2, 'callee')]:
                row = dict(function=name, id=index, admitted=True,
                           own_body_verdict='admitted')
                (run/filename).write_bytes(gzip.compress((json.dumps(row)+'\n').encode()))
                (run/'units'/f'{index}.bc.gz').write_bytes(gzip.compress(b'typed fixture'))
            data = metadata(run.parent, run)
            self.assertEqual(data['admitted-sources-summary.json.gz']['retained'], 2)
            with ZipFile(run/'admitted-sources.zip') as archive:
                names = {row['function'] for row in json.loads(archive.read('manifest.json'))}
            self.assertEqual(names, {'original', 'callee'})

    def test_named_losses_render_without_publication_filesystem_context(self):
        from admission_losses import measure
        losses = measure([dict(function='lost', compiled=True, admitted=False,
            closure_complete=False, verifier_class='ownership',
            verification='verifier_failure', own_body_verdict='rejected',
            verifier_message='unreleased reference')],
            dict(admitted={'lost'}, closure_complete={'lost'}), 'previous')
        text, _ = render('wk-host-control', {'summary.json.gz': dict(
            diagnostic=False, denominator=1, compiled=1, admitted=0,
            closure_complete=0, admission_losses=losses)})
        self.assertIn('wk-host-control-losses-01.csv', text)

    def test_source_manifest_is_published_even_without_admission_losses(self):
        from unittest.mock import patch
        from zipfile import ZipFile
        import evidence
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            run = root/'results/wk-host-control'
            run.mkdir(parents=True)
            records = [dict(function='retained', id=1, status='retained',
                            member='units/1.bc.gz', ir_sha256='fixture')]
            with ZipFile(run/'admitted-sources.zip', 'w') as archive:
                archive.writestr('manifest.json', json.dumps(records))
            data = {'summary.json.gz': dict(diagnostic=False, denominator=1,
                compiled=1, admitted=1, closure_complete=1)}
            with patch.object(evidence, 'ROOT', root), \
                 patch.object(evidence, 'metadata', return_value=data), \
                 patch('publication.submit', return_value=True) as submit:
                self.assertTrue(evidence.publish(run.parent, [run]))
            name = 'docs/history/wk-runs/wk-host-control-admitted-sources-01.csv'
            self.assertIn(name, submit.call_args.args[1])
            with (root/name).open() as stream:
                self.assertEqual(next(csv.DictReader(stream))['function'], 'retained')

    def test_native_dependency_extract_keeps_caller_and_same_run_path_counts(self):
        data = {'summary.json.gz': dict(diagnostic=False, denominator=2,
            compiled=2, admitted=0, closure_complete=0,
            native_dependencies=dict(dependency_waiting_callers=2,
                dependency_blockers=[dict(callee='callback_reader', functions=2, busybox_paths=8),
                                     dict(callee='missing_metadata', functions=1, busybox_paths=None)]))}
        _, table = render('wk-host-control', data)
        rows = list(csv.DictReader(io.StringIO(table)))
        caller = [r for r in rows if r['scope'] == 'native caller dependency (overlapping sets)']
        paths = [r for r in rows if r['scope'] == 'native caller dependency BusyBox paths (overlapping sets)']
        self.assertEqual([(r['metric'], r['value']) for r in caller],
                         [('callback_reader', '2'), ('missing_metadata', '1')])
        self.assertEqual([(r['metric'], r['value']) for r in paths], [('callback_reader', '8')])

    def test_retained_analysis_payload_survives_scratch_cache_loss(self):
        from retention import retire_published_payload
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); raw = root/'results'; raw.mkdir()
            scratch = root/'scratch'; scratch.mkdir()
            table = gzip.compress(b'{"compiled":1}\n')
            (scratch/'table.gz').write_bytes(table)
            (raw/'summary.json.gz').symlink_to(scratch/'table.gz')
            (raw/'compiler').symlink_to(scratch, target_is_directory=True)
            retire_published_payload(raw, keep={'summary.json.gz', 'compiler'})
            import shutil
            shutil.rmtree(scratch)
            self.assertFalse((raw/'summary.json.gz').is_symlink())
            self.assertFalse((raw/'compiler').is_symlink())
            self.assertEqual((raw/'summary.json.gz').read_bytes(), table)
            self.assertEqual((raw/'compiler/table.gz').read_bytes(), table)

    def test_publication_refreshes_retention_imported_before_clock_helper(self):
        import retention
        helper = retention.preserve_completed_clock
        del retention.preserve_completed_clock
        try:
            with tempfile.TemporaryDirectory() as tmp:
                results = Path(tmp); live = results/'wk-host-control'; live.mkdir()
                (live/'cache-metrics.json.gz').write_bytes(gzip.compress(json.dumps(dict(
                    complete=True, elapsed_seconds=190.5)).encode()))
                data = metadata(results, live)
                self.assertEqual(data['completed-clock.json.gz']['elapsed_seconds'], 190.5)
                self.assertTrue(callable(retention.preserve_completed_clock))
        finally:
            retention.preserve_completed_clock = helper

    def test_completed_clock_survives_archive_without_large_cache_manifest(self):
        with tempfile.TemporaryDirectory() as tmp:
            results=Path(tmp);live=results/'wk-host-control';live.mkdir()
            history=results/'wk-history';history.mkdir()
            (live/'summary.json.gz').write_bytes(gzip.compress(json.dumps(dict(
                diagnostic=False,compiled=1,admitted=1,closure_complete=1,
                incremental=dict(pre_report_seconds=170))).encode()))
            (live/'per-function.jsonl.gz').write_bytes(gzip.compress(b'{}\n'))
            (live/'cache-metrics.json.gz').write_bytes(gzip.compress(json.dumps(dict(
                complete=True,elapsed_seconds=190.5,records=['GC manifest only'],blobs=['GC manifest only'])).encode()))
            before=metadata(results,live)
            clock=before['completed-clock.json.gz']
            self.assertEqual(clock['elapsed_seconds'],190.5)
            self.assertNotIn('records',clock)
            self.assertNotIn('blobs',clock)
            preserve_metadata(live,history)
            after=metadata(results,results/(live.name+'.tar.gz'))
            self.assertEqual(before,after)
            self.assertEqual(render(live.name,before),render(live.name,after))
            text,table=render(live.name,after)
            rows=list(csv.DictReader(io.StringIO(table)))
            self.assertEqual(next(r for r in rows if r['scope']=='completed batch cache clock' and r['metric']=='elapsed')['value'],'190.5')
            self.assertIn('before cache pruning',text)
            self.assertIn('not an isolated single-rule measurement',text)

    def test_incomplete_cache_snapshot_does_not_claim_completed_clock(self):
        with tempfile.TemporaryDirectory() as tmp:
            results=Path(tmp);live=results/'wk-host-control';live.mkdir()
            (live/'cache-metrics.json.gz').write_bytes(gzip.compress(json.dumps(dict(
                complete=False,elapsed_seconds=170)).encode()))
            data=metadata(results,live)
            self.assertNotIn('completed-clock.json.gz',data)
            self.assertFalse((live/'completed-clock.json.gz').exists())
            text,table=render(live.name,data)
            self.assertNotIn('completed batch cache clock',table)
            self.assertIn('incomplete batch',text)

    def test_archived_publication_retains_live_control_data(self):
        with tempfile.TemporaryDirectory() as tmp:
            results=Path(tmp);live=results/'wk-host-control';live.mkdir()
            history=results/'wk-history';history.mkdir()
            data={'summary.json.gz':dict(diagnostic=False,denominator=1,
                compiled=1,admitted=1,closure_complete=1),
                'evidence-control.json.gz':dict(tests_passed=84),
                'compiler-checkpoint.json.gz':dict(scope='compilation only'),
                'progress.json.gz':dict(attempted=1),
                'batch-failure.json.gz':dict(failure='actual retained interruption'),
                'single-pass-interrupted.json.gz':dict(complete=False)}
            for name,value in data.items():
                (live/name).write_bytes(gzip.compress(json.dumps(value).encode()))
            (live/'per-function.jsonl.gz').write_bytes(gzip.compress(b'{}\n'))
            before=metadata(results,live)
            preserve_metadata(live,history)
            after=metadata(results,results/(live.name+'.tar.gz'))
            self.assertEqual(before,after)
            self.assertEqual(render(live.name,before),render(live.name,after))

    def test_failed_data_publication_preserves_old_raw_and_generated_objects(self):
        with tempfile.TemporaryDirectory() as tmp:
            results=Path(tmp)
            runs=[]
            for number in range(1,4):
                folder=results/f'wk-20261010T00000{number}Z';folder.mkdir();runs.append(folder)
                (folder/'objects').mkdir();(folder/'objects/real.o.gz').write_bytes(gzip.compress(b'compiled object'))
                (folder/'summary.json.gz').write_bytes(gzip.compress(json.dumps(dict(diagnostic=False)).encode()))
                (folder/'per-function.jsonl.gz').write_bytes(gzip.compress(b'{}\n'))
            def failed_publication(root,sources):
                self.assertEqual(root,results)
                self.assertEqual(sources,runs)
                self.assertTrue(all((folder/'objects/real.o.gz').exists() for folder in runs))
                raise RuntimeError('actual publication operation refused')
            with self.assertRaisesRegex(RuntimeError,'publication operation refused'):
                prune(results,publisher=failed_publication)
            self.assertTrue(all((folder/'objects/real.o.gz').exists() for folder in runs))
            self.assertTrue(runs[0].exists())
            prune(results,publisher=lambda *args:None)
            self.assertFalse(runs[0].exists())

    def test_shared_publication_cooldown_keeps_raw_and_generated_inputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            results=Path(tmp);run=results/'wk-20261010T000001Z';run.mkdir()
            (run/'objects').mkdir();(run/'objects/real.o.gz').write_bytes(gzip.compress(b'actual object'))
            (run/'summary.json.gz').write_bytes(gzip.compress(json.dumps(dict(diagnostic=False)).encode()))
            (run/'per-function.jsonl.gz').write_bytes(gzip.compress(b'{}\n'))
            self.assertEqual(prune(results,publisher=lambda *args:False),[])
            self.assertTrue((run/'objects/real.o.gz').exists())
            self.assertTrue((run/'summary.json.gz').exists())

    def test_completed_frozen_controller_resubmits_exact_full_status(self):
        import evidence
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);run=root/'results/wk-20261012T000001Z';run.mkdir(parents=True)
            for name in ('summary.json.gz','whole-run-audit.json.gz'):
                (run/name).write_bytes(gzip.compress(b'{}'))
            status=root/'experiments/wk-whole-kernel/STATUS.md';status.parent.mkdir(parents=True)
            status.write_bytes(b'full completed counts')
            (run/'STATUS.md.gz').write_bytes(gzip.compress(status.read_bytes()))
            with patch.object(evidence,'ROOT',root),patch.object(evidence,'metadata',return_value={}),patch.object(evidence,'render',return_value=('analysis','key,data\n')),patch('publication.submit',return_value=True) as submit:
                self.assertTrue(evidence.publish(run.parent,[run]))
            self.assertIn('experiments/wk-whole-kernel/STATUS.md',submit.call_args.args[1])
            self.assertEqual(submit.call_args.kwargs['completed_run'],run)

    def test_completed_report_preserves_a_newer_scoped_status_page(self):
        import evidence
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);run=root/'results/wk-20261012T000001Z';run.mkdir(parents=True)
            for name in ('summary.json.gz','whole-run-audit.json.gz'):
                (run/name).write_bytes(gzip.compress(b'{}'))
            status=root/'experiments/wk-whole-kernel/STATUS.md';status.parent.mkdir(parents=True)
            status.write_bytes(b'newer scoped board')
            (run/'STATUS.md.gz').write_bytes(gzip.compress(b'full completed counts'))
            with patch.object(evidence,'ROOT',root),patch.object(evidence,'metadata',return_value={}),patch.object(evidence,'render',return_value=('analysis','key,data\n')),patch('publication.submit',return_value=True) as submit:
                evidence.publish(run.parent,[run])
            self.assertNotIn('experiments/wk-whole-kernel/STATUS.md',submit.call_args.args[1])
            self.assertEqual(status.read_bytes(),b'newer scoped board')

    def test_csv_extract_distinguishes_partial_and_completed_times(self):
        summary=dict(denominator=20965,measured=20965,compiled=14000,admitted=3000,
            closure_complete=2600,clusters=[dict(cause='dependency not compiled',functions=9000)],
            blocking_callees=[dict(callee='real_missing',functions=8900)],
            incremental=dict(pre_report_seconds=170,operations={'stock_load_reused':9000}))
        text,table=render('wk-run',{'summary.json.gz':summary})
        rows=list(csv.DictReader(io.StringIO(table)))
        self.assertEqual(next(r for r in rows if r['metric']=='own_body_admitted')['value'],'3000')
        self.assertEqual(next(r for r in rows if r['scope']=='blocking callee (overlapping sets)')['value'],'8900')
        self.assertNotIn('completed single-plugin comparison',[r['scope'] for r in rows])
        self.assertIn('not a single-rule end-to-end timing',text)
        timing=dict(elapsed_seconds=190,phase_seconds={'stock_verdicts':15})
        text,table=render('wk-run',{'summary.json.gz':summary,'single-pass-timing.json.gz':timing})
        self.assertIn('completed single-plugin comparison',table)
        self.assertIn('190.000 seconds',text)

    def test_pending_compilation_does_not_claim_admission(self):
        checkpoint=dict(compiled_originals=13875,compiled_auxiliary=226,
            original_denominator=20965,compiled_total=14101,baseline='results/wk-prior',
            delta=dict(net=24,gained=['real_gain'],lost=['sha256_blocks_generic']),
            operations=dict(codegen_reused=9268),cache_elapsed_seconds=2043.3)
        text,table=render('wk-pending',{
            'progress.json.gz':dict(attempted=12000,compiled=8000,inventory=21322),
            'compiler-checkpoint.json.gz':checkpoint})
        self.assertIn('incomplete batch',text)
        rows=list(csv.DictReader(io.StringIO(table)))
        self.assertEqual(next(r for r in rows if r['metric']=='stock_admission_complete')['value'],'False')
        self.assertFalse(any(r['metric']=='own_body_admitted' for r in rows))
        self.assertEqual(next(r for r in rows if r['metric']=='compiled_originals')['value'],'13875')
        self.assertEqual(next(r for r in rows if r['scope']=='compiler delta lost')['metric'],'sha256_blocks_generic')
        self.assertEqual(next(r for r in rows if r['metric']=='cache_elapsed')['scope'],'compile phase before preparation')
        self.assertNotIn('completed single-plugin comparison',[r['scope'] for r in rows])
        self.assertIn('KVM loads and closure results remain pending',text)

    def test_startup_without_results_and_selected_guest_do_not_claim_loads(self):
        text,table=render('wk-starting',{})
        rows=list(csv.DictReader(io.StringIO(table)))
        self.assertEqual([row['metric'] for row in rows],['stock_admission_complete'])
        self.assertEqual(rows[0]['value'],'False')
        self.assertIn('no completed summary',text)
        identity=dict(kernel_build='/actual/l1/image',input={'image.bzImage':'actual-image-hash'})
        text,table=render('wk-preparing',{'identity.json.gz':identity})
        rows=list(csv.DictReader(io.StringIO(table)))
        self.assertEqual(next(row['value'] for row in rows if row['metric']=='image_sha256'),'actual-image-hash')
        self.assertFalse(any(row['metric'] in {'own_body_admitted','closure_complete','compiled'} for row in rows))
        self.assertIn('not evidence of a completed KVM load',text)


if __name__=='__main__':unittest.main()
