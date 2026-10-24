#!/usr/bin/env python3
"""A real serial tar can retain non-final log-capacity attempt records."""
import argparse
import base64
import csv
import gzip
import io
import json
from pathlib import Path
import tarfile
import tempfile
import unittest
from unittest.mock import patch
import run


class ResumeVerification(unittest.TestCase):
    def test_completed_compile_resume_keeps_driver_artifacts_and_cache(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); raw = root/'results/wk-sample'
            build = root/'.build/wk-whole-kernel/sample'
            (raw/'rows').mkdir(parents=True); (build/'original').mkdir(parents=True)
            (build/'driver').write_bytes(b'frozen driver')
            identity = dict(source_key='frozen', lowering_stages=[],
                            compiler={'driver':run.digest(build/'driver')})
            run.packed(raw/'identity.json.gz', json.dumps(identity).encode())
            table = b'id\tfunction\tcallees\tindirect\n1\tf\t\t0\n'
            run.packed(raw/'functions.tsv.gz', table)
            (build/'original/functions-0.tsv').write_bytes(table)
            run.packed(raw/'rows/1.json.gz', b'{"id":1,"function":"f","compiled":true}')
            run.packed(raw/'load-dependency-refusals.json.gz', b'{"functions":0}')
            run.packed(raw/'prepared-image.json.gz', b'{"context":{"image":"same image"}}')
            run.packed(raw/'cache-metrics.json.gz', json.dumps(dict(elapsed_seconds=100,
                observed_unix=1000, operations={'function_result_executed':1},
                records=['old-record'], blobs=['old-blob'])).encode())
            args = argparse.Namespace(resume=raw, limit=0)
            def finish(*arguments):
                self.assertEqual(arguments[-1], 'frozen')
                self.assertEqual(run.FROZEN_STAGES, [])
                self.assertEqual(run.CACHE.context, {'image':'same image'})
                self.assertEqual(run.CACHE.counts['function_result_executed'], 1)
                self.assertEqual(run.CACHE.used, {'old-record'})
                self.assertEqual(run.CACHE.blobs, {'old-blob'})
                # Historical accounting does not promise to read each old
                # blob again; only actual consumers acquire active GC pins.
                self.assertEqual(run.CACHE.pinned, set())
                self.assertEqual((build/'driver').read_bytes(), b'frozen driver')
                run.CACHE.close(False)
                return 'frozen'
            with patch.object(run, 'ROOT', root), patch.object(run, 'CACHE', None), \
                 patch.object(run, 'FROZEN_STAGES', None), patch.object(run, 'configure_image'), \
                 patch.object(run, 'recover_preparation', return_value=False), \
                 patch.object(run, 'invoke', side_effect=AssertionError('compiler or driver rebuilt')), \
                 patch.object(run, 'finish_run', side_effect=finish):
                self.assertEqual(run.resume_loads(args), 'frozen')

    def test_final_numeric_records_survive_attempt_names_and_overlap(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            raw = root/'results/wk-sample'
            build = root/'.build/wk-whole-kernel/sample'
            for p in [raw/'rows', raw/'load-objects', raw/'kvm', build/'original']:
                p.mkdir(parents=True, exist_ok=True)
            identity = dict(source_key='frozen', lowering_stages=[], compiler={})
            (raw/'identity.json.gz').write_bytes(gzip.compress(json.dumps(identity).encode()))
            table = 'id\tfunction\n1\tf\n2\tg\n3\tcached\n4\trefused\n5\tmissing_callee\n'
            (raw/'functions.tsv.gz').write_bytes(gzip.compress(table.encode()))
            (build/'original/functions-0.tsv').write_text(table)
            row = dict(id=1, function='f', compiled=True, admitted=False)
            (raw/'rows/1.json.gz').write_bytes(gzip.compress(json.dumps(row).encode()))
            (raw/'load-objects/1.o.gz').write_bytes(gzip.compress(b'prepared object'))
            row2 = dict(id=2, function='g', compiled=True, admitted=False)
            (raw/'rows/2.json.gz').write_bytes(gzip.compress(json.dumps(row2).encode()))
            (raw/'load-objects/2.o.gz').write_bytes(gzip.compress(b'other prepared object'))
            for index,name,compiled in [(3,'cached',True),(4,'refused',True),(5,'missing_callee',False)]:
                (raw/'rows'/f'{index}.json.gz').write_bytes(gzip.compress(json.dumps(dict(id=index,function=name,compiled=compiled,admitted=False)).encode()))
            (raw/'load-objects/3.o.gz').write_bytes(gzip.compress(b'cached object'))
            from cache import content, verdict_key
            protocol=dict(verifier_log_level=1)
            object_protocol=dict(verifier_log_level=2,section_layout='ordinary BPF sections')
            cache_inputs=dict(objects={'3':content(b'cached object')},image='same image',btf='same btf',loader='same loader',protocol=protocol,object_protocols={'3':object_protocol})
            (raw/'verdict-cache-inputs.json.gz').write_bytes(gzip.compress(json.dumps(cache_inputs).encode()))
            (raw/'load-dependency-refusals.json.gz').write_bytes(gzip.compress(json.dumps(dict(functions=1,rows=[dict(id=4,function='refused',callees=['missing_callee'])])).encode()))
            cached_records={'3.json':json.dumps(dict(rc=0,stage='load')).encode(),
                            '3.verifier':b"Func#1 ('cached') is safe for any args that match its prototype\n",
                            '3.libbpf':b'loaded\n'}
            with tarfile.open(raw/'kvm/cached.tar.gz','w:gz')as archive:
                for name,data in cached_records.items():
                    entry=tarfile.TarInfo(name);entry.size=len(data);archive.addfile(entry,io.BytesIO(data))
            cached_inode=(raw/'kvm/cached.tar.gz').stat().st_ino
            payload = io.BytesIO()
            with tarfile.open(fileobj=payload, mode='w') as archive:
                records = {
                    '1.json': json.dumps(dict(rc=0, stage='load')).encode(),
                    '1.verifier': b"Func#1 ('f') is safe for any args that match its prototype\n",
                    '1.libbpf': b'loaded\n',
                    '1.log-33554432.json': b'{"rc":-28,"stage":"load"}',
                    '1.log-33554432.verifier': b'earlier capacity attempt\n',
                }
                for name, data in records.items():
                    entry = tarfile.TarInfo(name); entry.size = len(data)
                    archive.addfile(entry, io.BytesIO(data))
            serial = ('WK_RESULTS_BEGIN\n' + base64.b64encode(gzip.compress(payload.getvalue())).decode()
                      + '\nWK_RESULTS_END\nWK_COMPLETE\n')
            (raw/'kvm/0.serial.gz').write_bytes(gzip.compress(serial.encode()))
            records.update({'2.json': json.dumps(dict(rc=0, stage='load')).encode(),
                            '2.verifier': b"Func#1 ('g') is safe for any args that match its prototype\n",
                            '2.libbpf': b'loaded\n'})
            overlap = io.BytesIO()
            with tarfile.open(fileobj=overlap, mode='w') as archive:
                for name, data in records.items():
                    entry = tarfile.TarInfo(name); entry.size = len(data)
                    archive.addfile(entry, io.BytesIO(data))
            serial2 = ('WK_RESULTS_BEGIN\n' + base64.b64encode(gzip.compress(overlap.getvalue())).decode()
                       + '\nWK_RESULTS_END\nWK_COMPLETE\n')
            (raw/'kvm/1.serial.gz').write_bytes(gzip.compress(serial2.encode()))
            args = argparse.Namespace(resume_verification=raw, limit=5, jobs=4,
                                      batch_size=128, watch=False, publish=False)
            with patch.object(run, 'ROOT', root), patch.object(run, 'CACHE', None), \
                 patch.object(run, 'configure_image'), patch('pipeline.recorded_stages', return_value=[]), \
                 patch.object(run, 'verify_all') as verify, patch('report.publish') as publish:
                self.assertEqual(run.resume_verification(args), 'frozen')
                self.assertEqual(verify.call_args.args[2], [])
                results = publish.call_args.args[1];result=results[0]
                refused=next(r for r in results if r['id']==4)
                self.assertEqual(refused['verification'],'dependency_not_compiled')
                self.assertFalse(refused['stock_verifier_attempted'])
                self.assertEqual(refused['emitted_uncompiled_callees'],['missing_callee'])
                cached=next(r for r in results if r['id']==3)
                self.assertTrue(cached['admitted'])
                self.assertTrue(cached['verdict_cached'])
                self.assertEqual(cached['verdict_cache_key'],verdict_key(b'cached object','same image','same btf','same loader',object_protocol))
            self.assertTrue(result['admitted'])
            self.assertEqual(result['own_body_verdict'], 'admitted')
            self.assertTrue((raw/'kvm/recovered-0.tar.gz').exists())
            from retention import load_records
            ids = [i for p in (raw/'kvm').glob('recovered-*.tar.gz') for i, _ in load_records(p)]
            self.assertEqual(sorted(ids), [1, 2])
            saved=list((raw/'kvm').glob('saved-*.tar.gz'));self.assertEqual(len(saved),1)
            self.assertEqual(saved[0].stat().st_ino,cached_inode)
            self.assertEqual([i for i,_ in load_records(saved[0])],[3])


class ReportOnlyRecovery(unittest.TestCase):
    def test_saved_report_cannot_compile_or_load(self):
        with tempfile.TemporaryDirectory() as tmp:
            raw = Path(tmp)
            for name, data in [('identity.json.gz', json.dumps({'source_key':'frozen'})),
                               ('functions.tsv.gz', 'id\tfunction\n1\tf\n'),
                               ('per-function.jsonl.gz', json.dumps({'id':1,'function':'f'})+'\n')]:
                (raw/name).write_bytes(gzip.compress(data.encode()))
            args = argparse.Namespace(resume_report=raw, watch=False, publish=False)
            with patch('report.publish') as publish, patch.object(run,'audit_results') as audit, \
                 patch.object(run,'compile_all',side_effect=AssertionError('unexpected compile')), \
                 patch.object(run,'verify_all',side_effect=AssertionError('unexpected KVM')):
                self.assertEqual(run.resume_report(args),'frozen')
                audit.assert_called_once_with(raw)
                self.assertEqual(publish.call_args.args[1],[{'id':1,'function':'f'}])


class NativeAuxiliaryRecovery(unittest.TestCase):
    def test_native_declaration_has_no_compiled_row_file(self):
        from report import recover_auxiliary
        with tempfile.TemporaryDirectory() as tmp:
            raw = Path(tmp)
            (raw/'rows').mkdir()
            auxiliary = recover_auxiliary(raw, [],
                [dict(id='7',function='apic_alias',native_entry='__SCT__apic_call_read')],
                refresh=False)
        self.assertEqual(len(auxiliary),1)
        self.assertFalse(auxiliary[0]['compiled'])
        self.assertFalse(auxiliary[0]['admitted'])
        self.assertEqual(auxiliary[0]['own_body_verdict'],'native')


class PreparationInputRecovery(unittest.TestCase):
    class RestartObserved(Exception):
        pass

    def test_missing_selected_input_before_key_preserves_requested_resume(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); missing=root/'native-set.def'; checkpoint=root/'saved-run'
            def restore(seconds):
                self.assertEqual(seconds,30)
                missing.write_bytes(b'restored definition')
            with patch('sys.argv',['run.py','--watch','--resume',str(checkpoint)]), \
                 patch.object(run,'ROOT',root), patch.object(run.os,'chdir'), \
                 patch.object(run,'configure_image'), patch.object(run,'CACHE',None), \
                 patch.object(run,'_source_key',side_effect=FileNotFoundError(2,'missing',str(missing))), \
                 patch.object(run,'resume_loads') as resume, \
                 patch.object(run.time,'sleep',side_effect=restore), \
                 patch.object(run.os,'execv',side_effect=self.RestartObserved) as restart:
                with self.assertRaises(self.RestartObserved):run.main()
                resume.assert_not_called()
                self.assertIn('--resume',restart.call_args.args[1])
                self.assertIn(str(checkpoint),restart.call_args.args[1])
                self.assertFalse((root/'results').exists())

    def test_input_disappearing_while_watching_waits_for_restoration(self):
        import single_pass_benchmark
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); missing=root/'bzImage'
            def restore(seconds):missing.write_bytes(b'restored image')
            with patch('sys.argv',['run.py','--watch']), \
                 patch.object(run,'ROOT',root), patch.object(run.os,'chdir'), \
                 patch.object(run,'configure_image'), patch.object(run,'CACHE',None), \
                 patch.object(run,'_source_key',side_effect=['frozen',FileNotFoundError(2,'missing',str(missing))]), \
                 patch.object(run,'run_once',return_value='frozen') as batch, \
                 patch.object(single_pass_benchmark,'pending'), \
                 patch.object(run.time,'sleep',side_effect=restore), \
                 patch.object(run.os,'execv',side_effect=self.RestartObserved):
                with self.assertRaises(self.RestartObserved):run.main()
                batch.assert_called_once()
                self.assertTrue(missing.is_file())

    def test_selected_image_loss_during_resume_keeps_the_checkpoint(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); btf=root/'vmlinux'; image=root/'bzImage'; library=root/'libbpf.a'
            library.write_bytes(b'library'); checkpoint=root/'saved-run'
            def restore(seconds):
                btf.write_bytes(b'BTF');image.write_bytes(b'image')
            with patch('sys.argv',['run.py','--watch','--resume',str(checkpoint)]), \
                 patch.object(run,'ROOT',root), patch.object(run.os,'chdir'), \
                 patch.object(run,'configure_image'), patch.object(run,'CACHE',None), \
                 patch.object(run,'NATIVE_SET',None), patch.object(run,'source_key',return_value='frozen'), \
                 patch.object(run,'image_btf',return_value=btf), \
                 patch.object(run,'image_binary',return_value=image), \
                 patch.object(run,'libbpf_archive',return_value=library), \
                 patch.object(run,'resume_loads',side_effect=FileNotFoundError(2,'missing',str(btf))), \
                 patch.object(run.time,'sleep',side_effect=restore), \
                 patch.object(run.os,'execv',side_effect=self.RestartObserved) as restart:
                with self.assertRaises(self.RestartObserved):run.main()
                self.assertIn(str(checkpoint),restart.call_args.args[1])
                self.assertTrue(btf.is_file() and image.is_file())

    def test_mismatching_restored_image_never_discards_requested_resume(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); checkpoint=root/'saved-run'
            with patch('sys.argv',['run.py','--watch','--resume',str(checkpoint)]), \
                 patch.object(run,'ROOT',root), patch.object(run.os,'chdir'), \
                 patch.object(run,'configure_image'), patch.object(run,'CACHE',None), \
                 patch.object(run,'source_key',side_effect=['candidate','changed']), \
                 patch.object(run,'resume_loads',side_effect=RuntimeError(
                     'resume requires the recorded descriptor BTF and image; recompile for a different kernel')), \
                 patch.object(run,'run_once') as fresh, \
                 patch.object(run.os,'execv',side_effect=self.RestartObserved) as restart:
                with self.assertRaises(self.RestartObserved):run.main()
                fresh.assert_not_called()
                self.assertIn(str(checkpoint),restart.call_args.args[1])

    def test_failed_verdict_recovery_keeps_saved_cohort_after_source_change(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); checkpoint=root/'saved-run'
            with patch('sys.argv',['run.py','--watch','--resume-verification',str(checkpoint)]), \
                 patch.object(run,'ROOT',root), patch.object(run.os,'chdir'), \
                 patch.object(run,'configure_image'), patch.object(run,'CACHE',None), \
                 patch.object(run,'source_key',side_effect=['candidate','changed']), \
                 patch.object(run,'resume_verification',side_effect=RuntimeError('missing preparation record')), \
                 patch.object(run,'run_once') as fresh, \
                 patch.object(run.os,'execv',side_effect=self.RestartObserved) as restart:
                with self.assertRaises(self.RestartObserved):run.main()
                fresh.assert_not_called()
                self.assertIn('--resume-verification',restart.call_args.args[1])
                self.assertIn(str(checkpoint),restart.call_args.args[1])

    def test_missing_historical_inputs_stop_before_allocating_a_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            args = argparse.Namespace(compiler_snapshot=None)
            with patch.object(run,'ROOT',root), patch.object(run,'CANONICAL',root/'canonical'), \
                 patch.object(run,'configure_image'), \
                 patch.object(run,'source_key',side_effect=AssertionError('new run key allocated')), \
                 patch.object(run,'build_all',side_effect=AssertionError('unexpected build')):
                with self.assertRaises(run.PreparationInputsMissing) as raised:
                    run.run_once(args)
                self.assertEqual(len(raised.exception.paths),3)
                self.assertFalse((root/'results').exists())
                for path in raised.exception.paths:
                    path.parent.mkdir(parents=True,exist_ok=True); path.write_bytes(b'restored input')
                run.require_preparation_inputs()


if __name__ == '__main__':
    unittest.main()
