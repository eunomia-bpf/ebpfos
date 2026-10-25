#!/usr/bin/env python3
"""Observed batch hazards: closure propagation, diagnostic attribution, extraction."""
import argparse
import base64
import csv
import gzip
import json
from pathlib import Path
import subprocess
import io
import tarfile
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch
from report import complete_functions, recover_auxiliary, refresh_failure_diagnostics, cause, owner
from run import verifier_failure, classify, global_root_verified, apply_verdict, decode_results
import run
import report
import audit as batch_audit
from subprograms import verdicts, collect_evidence, configure_names, source_name
from retention import RawDirectory, bundle_raw, prune
from report import compiler_cause, dependency_rank, compiled_binding_rank, previous_reports, comparison_inputs, enrich_compiler_failures, gradient_delta, previous_gradients


class RawAuditReader(unittest.TestCase):
    def archive(self,items):
        stream=io.BytesIO()
        with tarfile.open(fileobj=stream,mode='w') as archive:
            for name,data in items:
                entry=tarfile.TarInfo(name);entry.size=len(data);archive.addfile(entry,io.BytesIO(data))
        return stream.getvalue()
    def test_interleaved_triplets_and_incomplete_killed_record(self):
        items=[('./1.json',b'{"rc":0}'),('./2.verifier',b'reject'),('./1.verifier',b'safe'),('./3.libbpf',b'Killed\n'),('./2.json',b'{"rc":-13}'),('./1.libbpf',b'load'),('./2.libbpf',b'error')]
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'raw.tar.gz';p.write_bytes(gzip.compress(self.archive(items)))
            self.assertEqual(dict(batch_audit.load_records(p)),{1:dict(json=b'{"rc":0}',verifier=b'safe',libbpf=b'load'),2:dict(json=b'{"rc":-13}',verifier=b'reject',libbpf=b'error'),3:dict(libbpf=b'Killed\n')})
    def test_concatenated_gzip_members_split_tar_headers_and_bodies(self):
        decoded=self.archive([('1.json',b'{}'),('1.verifier',b'safe'*700),('1.libbpf',b'load')])
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'packed.tar.gz';p.write_bytes(b''.join(gzip.compress(decoded[i:i+137]) for i in range(0,len(decoded),137)))
            self.assertEqual(dict(batch_audit.load_records(p)),{1:dict(json=b'{}',verifier=b'safe'*700,libbpf=b'load')})
    def test_footer_damage_after_tar_end_is_not_silently_accepted(self):
        encoded=gzip.compress(self.archive([('1.json',b'{}'),('1.verifier',b'safe'),('1.libbpf',b'load')]))
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'bad.tar.gz'
            for damaged in [encoded[:-4],encoded[:-8]+b'\x00'*8,encoded+gzip.compress(b'trailing stream')[:-4]]:
                p.write_bytes(damaged)
                with self.assertRaises((EOFError,gzip.BadGzipFile)):list(batch_audit.load_records(p))

    def test_report_stream_preserves_named_success_in_failed_interleaved_load(self):
        raw=b"Func#1 ('callee') is safe for any args that match its prototype\nValidating caller() func#2...\n35: (05) goto pc-1\ninfinite loop detected at insn 35\n"
        items=[('1.json',b'{"rc":-13,"stage":"load"}'),('2.libbpf',b'Killed\n'),
               ('1.verifier',raw),('1.libbpf',b'libbpf: prog: BPF program load failed\n')]
        decoded=self.archive(items)
        with tempfile.TemporaryDirectory() as tmp:
            tmp=Path(tmp);(tmp/'kvm').mkdir()
            (tmp/'kvm/0.tar.gz').write_bytes(b''.join(gzip.compress(decoded[i:i+137]) for i in range(0,len(decoded),137)))
            rows=[dict(id=1,function='caller',compiled=True),dict(id=2,function='callee',compiled=True)]
            refresh_failure_diagnostics(tmp,rows)
            with gzip.open(tmp/'subprogram-verdicts.jsonl.gz','rt') as stream:
                evidence=[json.loads(line) for line in stream]
        self.assertFalse(rows[0]['admitted'])
        self.assertEqual(rows[0]['own_body_verdict'],'rejected')
        self.assertTrue(rows[1]['admitted'])
        self.assertEqual(rows[1]['own_body_evidence']['load_id'],1)
        self.assertEqual([(e['function'],e['verdict']) for e in evidence], [('callee','admitted'),('caller','rejected')])

    def test_report_rejects_damaged_stream_after_tar_end(self):
        encoded=gzip.compress(self.archive([('1.json',b'{"rc":0}'),('1.verifier',b''),('1.libbpf',b'')]))
        with tempfile.TemporaryDirectory() as tmp:
            tmp=Path(tmp);(tmp/'kvm').mkdir()
            (tmp/'kvm/0.tar.gz').write_bytes(encoded+gzip.compress(b'trailing stream')[:-4])
            with self.assertRaises(EOFError):
                refresh_failure_diagnostics(tmp,[dict(id=1,function='caller',compiled=True)])
            self.assertFalse((tmp/'subprogram-verdicts.jsonl.gz').exists())

class Results(unittest.TestCase):
    def test_partial_compilation_keeps_completed_success_and_failure(self):
        for jobs in (1,16):
            with self.subTest(jobs=jobs), tempfile.TemporaryDirectory() as tmp:
                root=Path(tmp); build=root/'build'; build.mkdir()
                work=build/'source-units'; work.mkdir()
                for index in [0,1,519]: (work/f'{index}.bc').write_bytes(b'extracted unit')
                completed={0:dict(id=0,function='compiled',compiled=True,instructions=4),
                           1:dict(id=1,function='failed',compiled=False,compiler_message='saved failure')}
                inventory=[dict(id=index,function=str(index)) for index in range(520)]
                inventory[0]['function']='compiled'; inventory[1]['function']='failed'
                inventory[519]['function']='interrupted'
                class Extractor:
                    def __init__(self,text): self.stdout=io.StringIO(text)
                    def wait(self): return 0
                def extract(argv,**kwargs):
                    shard=int(argv[argv.index('--shard')+1]);shards=int(argv[argv.index('--shards')+1])
                    start=int(argv[argv.index('--start')+1]);count=int(argv[argv.index('--count')+1])
                    return Extractor(''.join(f'{index}\n' for index in (0,1,519)
                        if start<=index<start+count and index%shards==shard))
                with patch.object(run.subprocess,'Popen',side_effect=extract) as reader, \
                     patch.object(run,'lower',return_value=('codegen','LLVM ERROR: retry rejected',None)) as lower:
                    rows=run.compile_all(build,root/'results',build/'prepared.bc',inventory,jobs,0,completed)
                self.assertEqual(set(rows),{0,1,519})
                self.assertEqual(rows[0],completed[0])
                self.assertEqual(rows[1],completed[1])
                self.assertFalse(rows[519]['compiled'])
                self.assertIn('retry rejected',rows[519]['compiler_message'])
                self.assertEqual(lower.call_count,1)
                self.assertEqual(lower.call_args.args[1],work/'519.bc')
                # 16 readers cover this inventory in one global range; the
                # earlier 512-global window needlessly parsed it 32 times.
                self.assertEqual(reader.call_count,2 if jobs==1 else 16)
                self.assertFalse(any(work.glob('*.bc')))

    def test_failed_evidence_audit_preserves_raw_run_without_completed_baseline(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); results=root/'results'; results.mkdir()
            folder=results/'wk-20261009T000001Z'; folder.mkdir()
            (folder/'load-objects').mkdir()
            (folder/'load-objects/0.o.gz').write_bytes(gzip.compress(b'real compiled object'))
            (root/'STATUS.md').write_text('previous audited counts\n')
            (root/'STATUS.csv').write_text('scope,metric,value\nprevious,admitted,0\n')
            identity=dict(input={'linked-ir.bc':'ir','vmlinux.btf':'btf','image.bzImage':'stock'})
            with gzip.open(folder/'identity.json.gz','wt') as f:json.dump(identity,f)
            rows=[dict(id=0,function='body',compiled=True,admitted=True,
                       verification='admitted',own_body_verdict='admitted',shared_state_external=True)]
            inventory=[dict(id='0',function='body',callees='',indirect='0')]
            with patch.object(report,'ROOT',root), patch.object(report,'HERE',root), \
                 patch.object(report,'idioms',return_value={}), \
                 patch.object(report,'recover_auxiliary',return_value=[]), \
                 patch.object(report,'refresh_failure_diagnostics'), \
                 patch.object(report,'enrich_compiler_failures'):
                summary=report.publish(folder,rows,inventory,0)
            self.assertEqual((root/'STATUS.md').read_text(),'previous audited counts\n')
            self.assertEqual((root/'STATUS.csv').read_text(),'scope,metric,value\nprevious,admitted,0\n')
            self.assertTrue((folder/'STATUS.md.gz').exists())
            self.assertTrue((folder/'STATUS.csv.gz').exists())
            with patch('run.invoke',return_value=(1,'own-body verdicts differ from named stock successes')):
                with self.assertRaisesRegex(RuntimeError,'saved compiler/KVM result audit'):
                    run.audit_results(folder)
            self.assertEqual(previous_reports(results,'wk-20261009T000002Z'),[])
            prune(results,publisher=lambda *args:None)
            self.assertTrue((folder/'per-function.jsonl.gz').exists())
            self.assertEqual(gzip.decompress((folder/'load-objects/0.o.gz').read_bytes()),b'real compiled object')
            with gzip.open(folder/'unverified-summary.json.gz','rt') as f:
                self.assertEqual(json.load(f),summary)

    def test_alternate_image_report_does_not_replace_canonical_status(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); folder=root/'results/wk-20261009T000001Z'; folder.mkdir(parents=True)
            status=root/'STATUS.md'; status.write_text('completed canonical report\n')
            identity=dict(kernel_build='alternate-build', input={
                'linked-ir.bc':'ir','vmlinux.btf':'alternate-btf','image.bzImage':'alternate-image'})
            with gzip.open(folder/'identity.json.gz','wt') as f:json.dump(identity,f)
            rows=[dict(id=0,function='body',compiled=True,admitted=True,
                       verification='admitted',own_body_verdict='admitted',shared_state_external=True)]
            inventory=[dict(id='0',function='body',callees='',indirect='0')]
            with patch.object(report,'ROOT',root), patch.object(report,'HERE',root), \
                 patch.object(report,'idioms',return_value={}), \
                 patch.object(report,'recover_auxiliary',return_value=[]), \
                 patch.object(report,'refresh_failure_diagnostics'), \
                 patch.object(report,'enrich_compiler_failures'):
                report.publish(folder,rows,inventory,0)
            self.assertEqual(status.read_text(),'completed canonical report\n')
            with gzip.open(folder/'STATUS.md.gz','rt') as f:saved=f.read()
            self.assertIn('alternate-im',saved)
            self.assertIn('own-body admitted **1/20,965**',saved)
            self.assertIn('no comparable prior delta',saved)

    def test_report_keeps_completed_retry_when_later_archive_has_only_killed_output(self):
        row=dict(id=1,function='body',compiled=True,admitted=False,rc=-999)
        raw=b'0: (79) r1 = *(u64 *)(r2 +0)\nR2 invalid mem access \'scalar\'\n'
        libbpf=b'libbpf: prog: BPF program load failed\n'
        with tempfile.TemporaryDirectory() as tmp:
            tmp=Path(tmp); (tmp/'kvm').mkdir()
            for name, contents in [('0.tar.gz',{'1.json':b'{"rc":-13,"errno":13,"stage":"load"}',
                    '1.verifier':raw,'1.libbpf':libbpf}),('recovered-0.tar.gz',{'1.libbpf':b'Killed\n'})]:
                with tarfile.open(tmp/'kvm'/name,'w:gz') as archive:
                    for member,data in contents.items():
                        entry=tarfile.TarInfo('./'+member); entry.size=len(data)
                        archive.addfile(entry,io.BytesIO(data))
            refresh_failure_diagnostics(tmp,[row])
        self.assertEqual(row['rc'],-13)
        self.assertEqual(row['errno'],13)
        self.assertTrue(row['stock_verifier_attempted'])
        self.assertEqual(row['load_verifier_message'],"R2 invalid mem access 'scalar'")
        self.assertFalse(row['admitted'])
        self.assertEqual(row['own_body_verdict'],'not_checked')

    def test_killed_loader_does_not_discard_other_stock_records(self):
        contents = {'1.json':b'{"rc":0}', '1.verifier':b'actual named success',
                    '1.libbpf':b'actual loader output', '2.libbpf':b'Killed\n',
                    '3.json':b'{"rc":0}', '3.libbpf':b'Killed\n'}
        records = run.completed_load_records(contents,[1,2,3])
        self.assertEqual(set(records),{1})
        self.assertEqual(records[1]['verifier_log'],'actual named success')
        self.assertEqual(contents['2.libbpf'],b'Killed\n')

    def test_missing_loader_is_retried_alone_without_repeating_completed_body(self):
        rows = {i:dict(id=i,function=name,compiled=True,admitted=False,verification='ready')
                for i,name in [(1,'one'),(2,'two')]}
        def measured(name):
            return dict(rc=0,errno=0,stage='load',load_instructions=2,global_functions=1,
                verifier_log=f"Validating {name}() func#1...\nFunc#1 ('{name}') is safe for any args that match its prototype\n",
                libbpf_log='')
        calls=[]
        def partial_guest(build,folder,indices,number,cpus):
            calls.append((list(indices),number,cpus))
            return {1:measured('one')} if len(calls)==1 else {2:measured('two')}
        with patch('run.guest',side_effect=partial_guest), redirect_stdout(io.StringIO()):
            run.verify_all(None,None,[1,2],rows,16,128)
        self.assertEqual(calls,[([1,2],0,4),([2],'retry-1-0',4)])
        self.assertTrue(all(row['admitted'] for row in rows.values()))

    def test_still_missing_individual_loader_never_becomes_a_verifier_rejection(self):
        row=dict(id=2,function='two',compiled=True,admitted=False,verification='ready')
        with patch('run.guest',return_value={}), redirect_stdout(io.StringIO()):
            with self.assertRaisesRegex(RuntimeError,'still missing records'):
                run.verify_all(None,None,[2],{2:row},16,128)
        self.assertFalse(row['admitted'])
        self.assertEqual(row['verification'],'ready')
        self.assertNotIn('verifier_class',row)

    def test_completed_bundles_preserve_raw_compiler_diagnostic_and_auxiliary_row(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            diagnostic = gzip.compress(b'{"rc": 1}\nerror: invalid register/token name\n')
            path = folder/'compile/1/codegen.gz'; path.parent.mkdir(parents=True)
            path.write_bytes(diagnostic)
            aux = dict(id=1,function='lifted',compiled=False,compiler_stage='codegen',
                       compiler_message='short summary')
            row = gzip.compress(json.dumps(aux).encode())
            (folder/'rows').mkdir(); (folder/'rows/1.json.gz').write_bytes(row)
            before = [dict(aux)]; enrich_compiler_failures(folder,before)
            bundle_raw(folder/'compile'); bundle_raw(folder/'rows')
            self.assertFalse((folder/'compile').exists())
            with RawDirectory(folder/'compile') as raw:
                self.assertEqual(raw.read('1/codegen.gz'),diagnostic)
            with RawDirectory(folder/'rows') as raw:
                self.assertEqual(raw.read('1.json.gz'),row)
            recovered = recover_auxiliary(folder,[],[dict(id=1,function='lifted')])
            enrich_compiler_failures(folder,recovered)
            for field in ['compiler_cause','compiler_diagnostic']:
                self.assertEqual(recovered[0][field],before[0][field])
            self.assertEqual(owner(cause(recovered[0]),[]),'P')

    def test_failed_bundle_validation_retains_source_logs(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'compile'; path.mkdir()
            (path/'raw.gz').write_bytes(gzip.compress(b'actual compiler failure'))
            with patch('retention.ZipFile.testzip',return_value='raw.gz'):
                with self.assertRaisesRegex(RuntimeError,'CRC failure'): bundle_raw(path)
            self.assertTrue((path/'raw.gz').exists())
            self.assertFalse(path.with_name('compile.zip').exists())
            self.assertFalse(path.with_name('compile.zip.tmp').exists())

    def test_interrupted_directory_removal_does_not_replace_complete_bundle(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'compile'; path.mkdir()
            first, second = gzip.compress(b'first failure'), gzip.compress(b'second failure')
            (path/'first.gz').write_bytes(first); (path/'second.gz').write_bytes(second)
            bundle_raw(path)
            path.mkdir(); (path/'second.gz').write_bytes(second)
            bundle_raw(path)
            with RawDirectory(path) as raw:
                self.assertEqual(raw.read('first.gz'),first)
                self.assertEqual(raw.read('second.gz'),second)

    def test_resume_reuses_prepared_objects_and_real_failure_diagnostics(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp); (folder/'load-objects').mkdir()
            with gzip.open(folder/'load-objects/1.o.gz','wb') as stream: stream.write(b'saved compiled object')
            row=dict(id=1,verification='pending')
            self.assertTrue(run.recover_preparation(folder,row))
            self.assertEqual(row['verification'],'ready')
            logs=folder/'link/2'; logs.mkdir(parents=True)
            with gzip.open(logs/'types.gz','wt') as stream:
                stream.write(json.dumps(dict(rc=1))+'\nLLVM ERROR: unresolved indirect call target set\n')
            row=dict(id=2,verification='pending')
            self.assertTrue(run.recover_preparation(folder,row))
            self.assertEqual(row['verification'],'link_failure')
            self.assertEqual(row['verifier_class'],'linked_types')
            self.assertIn('unresolved indirect call',row['verifier_message'])
            damaged=folder/'load-objects/3.o.gz'; damaged.write_bytes(gzip.compress(b'object')[:-5])
            row=dict(id=3,verification='pending')
            self.assertFalse(run.recover_preparation(folder,row))
            self.assertFalse(damaged.exists())
            self.assertEqual(row['verification'],'pending')
            # Completed preparation logs may be packed to reclaim small-file
            # allocation before the final table is serialized.
            (logs/'driver.gz').write_bytes(b'')
            dependency=folder/'link/4'; dependency.mkdir()
            refusal=gzip.compress(b'{"rc":1}\nmissing compiled callee body\n')
            (dependency/'compiled-dependencies.gz').write_bytes(refusal)
            from retention import bundle_raw, RawDirectory
            bundle_raw(folder/'link')
            with RawDirectory(folder/'link') as saved:
                self.assertEqual(saved.read('2/driver.gz'),b'')
                self.assertEqual(saved.read('4/compiled-dependencies.gz'),refusal)
            recovered=[dict(id=i,compiled=True,verification='pending') for i in [2,3,4]]
            self.assertEqual(run.recover_preparations(folder,recovered),2)
            self.assertEqual([r['verification'] for r in recovered],['link_failure','pending','link_failure'])
            self.assertEqual(recovered[0]['verifier_class'],'linked_types')
            self.assertEqual(recovered[2]['verifier_class'],'component_link')
            self.assertIn('missing compiled callee',recovered[2]['verifier_message'])

    def test_preparation_retry_preserves_killed_logs_and_keeps_compiler_failures(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp); rows={}
            for index,rc,text in [(1,-9,''),(2,124,'BATCH_TIMEOUT'),(3,1,'LLVM ERROR: nonnull memory ABI')]:
                logs=folder/'link'/str(index); logs.mkdir(parents=True)
                with gzip.open(logs/'source.gz','wt') as stream:
                    stream.write(json.dumps(dict(rc=rc))+'\n'+text)
                with gzip.open(logs/'native-source-graph.json.gz','wt') as stream:
                    json.dump(dict(function='real_source',callees='',indirect='0'),stream)
                rows[index]=dict(id=index,verification='link_failure',verifier_message=text)
            failed=run.preparation_resource_failures(folder,rows)
            self.assertEqual(set(failed),{1,2})
            original=(folder/'link/1/source.gz').read_bytes()
            with patch.object(run,'assemble_all') as retry, redirect_stdout(io.StringIO()):
                run.retry_preparations(folder,folder,folder/'prepared.bc',[],rows,failed)
            retry.assert_called_once_with(folder,folder,folder/'prepared.bc',[],rows,1,
                                          indices=[1,2],retry_resources=False)
            self.assertEqual(rows[1]['verification'],'pending')
            self.assertEqual(rows[3]['verification'],'link_failure')
            self.assertEqual(next((folder/'preparation-retries').glob('*/1/source.gz')).read_bytes(),original)
            self.assertTrue((folder/'link/3/source.gz').exists())

    def test_preparation_process_exits_are_batch_failures_without_body_verdicts(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp); rows=[]
            for index,rc,text in [(1,-9,''),(2,124,'BATCH_TIMEOUT'),(3,1,'LLVM ERROR: nonnull memory ABI')]:
                logs=folder/'link'/str(index); logs.mkdir(parents=True)
                with gzip.open(logs/'source.gz','wt') as stream:
                    stream.write(json.dumps(dict(rc=rc))+'\n'+text)
                rows.append(dict(id=index,compiled=True,admitted=False,verification='link_failure',
                                 verifier_class='component_link',verifier_message='',own_body_verdict='not_checked'))
            report.refresh_preparation_failures(folder,rows)
            self.assertEqual([row['verifier_class'] for row in rows],['batch_process','batch_timeout','component_link'])
            self.assertEqual(owner(cause(rows[0]),[]),'WK')
            self.assertEqual(owner(cause(rows[1]),[]),'WK')
            self.assertIn('signal 9',rows[0]['verifier_message'])
            self.assertEqual(rows[2]['verifier_message'],'LLVM ERROR: nonnull memory ABI')
            self.assertTrue(all(not row['admitted'] and row['own_body_verdict']=='not_checked' for row in rows))

    def test_watch_survives_preparation_failure_and_reloads_changed_compiler(self):
        class Reload(Exception): pass
        with patch('sys.argv',['run.py','--watch','--jobs','1']), \
             patch.object(run.os,'chdir'), \
             patch.object(run,'source_key',side_effect=['bad','bad','fixed']), \
             patch.object(run,'run_once',side_effect=RuntimeError('whole-image assembly crash')) as attempt, \
             patch.object(run.time,'sleep') as sleep, \
             patch.object(run.os,'execv',side_effect=Reload) as reload, \
             redirect_stdout(io.StringIO()) as output:
            with self.assertRaises(Reload): run.main()
        self.assertEqual(attempt.call_count,1)
        sleep.assert_called_once_with(30)
        self.assertIn('whole-image assembly crash',output.getvalue())
        self.assertIn('--watch',reload.call_args.args[1])

    def test_failed_alternate_image_waits_for_a_real_input_change(self):
        class Waiting(Exception): pass
        image = Path('/tmp/wk-unchanged-alternate-image')
        def failed_attempt(args):
            run.configure_image(args)
            raise RuntimeError('required source objects absent')
        with patch('sys.argv', ['run.py', '--watch', '--jobs', '1', '--kernel-build', str(image)]), \
             patch.object(run, 'KERNEL_BUILD', None), patch.object(run, 'CACHE', None), \
             patch.object(run.os, 'chdir'), \
             patch.object(run, 'source_key', side_effect=lambda: str(run.KERNEL_BUILD)), \
             patch.object(run, 'run_once', side_effect=failed_attempt) as attempt, \
             patch.object(run.time, 'sleep', side_effect=Waiting) as sleep, \
             patch.object(run.os, 'execv', side_effect=AssertionError('unchanged image retried')), \
             redirect_stdout(io.StringIO()):
            with self.assertRaises(Waiting): run.main()
        self.assertEqual(attempt.call_count, 1)
        sleep.assert_called_once_with(30)

    def test_watch_resumes_completed_compilation_after_checkpoint_failure(self):
        from types import SimpleNamespace
        class Reload(Exception): pass
        with tempfile.TemporaryDirectory() as tmp:
            raw = Path(tmp)/'wk-complete-compile'; raw.mkdir()
            run.packed(raw/'load-dependency-refusals.json.gz', b'{"functions":1}')
            lease = SimpleNamespace(run=raw, close=lambda complete: None)
            with patch('sys.argv', ['run.py','--watch','--jobs','1']), \
                 patch.object(run, 'CACHE', lease), patch.object(run.os, 'chdir'), \
                 patch.object(run, 'source_key', side_effect=['before','fixed']), \
                 patch.object(run, 'run_once', side_effect=ValueError('incomplete retained summary')), \
                 patch('evidence.publish'), \
                 patch.object(run.os, 'execv', side_effect=Reload) as reload, \
                 redirect_stdout(io.StringIO()):
                with self.assertRaises(Reload): run.main()
            argv = reload.call_args.args[1]
            self.assertIn('--resume', argv)
            self.assertEqual(argv[argv.index('--resume')+1], str(raw))
            self.assertNotIn('--resume-report', argv)
            self.assertTrue((raw/'batch-failure.json.gz').is_file())

    def test_default_measurement_uses_canonical_guest(self):
        selected = run.KERNEL_BUILD
        try:
            run.configure_image(argparse.Namespace(kernel_build=None))
            self.assertEqual(run.image_btf(),run.CANONICAL/'vmlinux.btf')
            self.assertEqual(run.image_binary(),run.CANONICAL/'image.bzImage')
        finally: run.KERNEL_BUILD = selected

    def test_btf_source_name_collision_does_not_admit_another_body(self):
        configure_names([('set_is_seen','set_is_seen'),('set_is_seen.4661','set_is_seen')])
        try:
            raw="Func#1 ('set_is_seen') is safe for any args that match its prototype\n"
            row=dict(id=0,function='set_is_seen',compiled=True)
            apply_verdict(row,dict(rc=0),raw,'')
            self.assertFalse(row['admitted'])
            self.assertEqual(row['verifier_class'],'btf_name_ambiguous')
            first='__wk_btf_'+b'set_is_seen'.hex()
            second='__wk_btf_'+b'set_is_seen.4661'.hex()
            raw=f"Func#1 ('{first}') is safe for any args that match its prototype\nValidating {second}() func#2...\n25: (79) r0 = *(u64 *)(r1 +8)\nR1 invalid mem access 'scalar'\n"
            apply_verdict(row,dict(rc=-13),raw,'libbpf: prog: BPF program load failed')
            self.assertTrue(row['admitted'])
            self.assertEqual(row['failed_subprogram'],'set_is_seen.4661')
            self.assertEqual(len(row['subprogram_verdicts']),2)
        finally: configure_names([])

    def test_silent_store_rejection_is_not_verifier_limit_or_prior_warning(self):
        # Recorded amd_put_event_constraints_f17h, 248.verifier.
        raw = """Validating source() func#1...
arg#0 reference type('UNKNOWN ') size cannot be determined: -22
10: (61) r2 = *(u32 *)(r1 +6704)
11: (04) w2 += -1
12: (63) *(u32 *)(r1 +6704) = r2
processed 11 insns (limit 1000000) max_states_per_insn 0 total_states 1
"""
        message,pc=verifier_failure(raw)
        self.assertEqual(pc,12)
        self.assertEqual(classify(message),'no_diagnostic_store')
        row=dict(function='source',id=0,compiled=True)
        apply_verdict(row,dict(rc=-13),raw,'libbpf: prog: BPF program load failed')
        self.assertEqual(row['verifier_message'],'')
        self.assertEqual(row['verifier_class'],'no_diagnostic_store')
        self.assertEqual(owner(cause(row),[]),'U')
        raw="Validating source() func#1...\n14: (79) r2 = *(u64 *)(r2 +0)\naccess beyond struct device_attribute at off 48 size 8\nprocessed 12 insns (limit 1000000)\n"
        message,pc=verifier_failure(raw)
        self.assertEqual(message,'access beyond struct device_attribute at off 48 size 8')
        self.assertEqual(pc,14)
        self.assertEqual(classify(message),'memory_bounds')
        for text, category in [('The sequence of 8193 jumps is too complex.','verifier_limit'),
                               ('value -16 makes map_value pointer be out of bounds','offset_bounds'),
                               ('At subprogram exit the register R0 is not a scalar value (rdonly_untrusted_mem)','return_abi')]:
            raw='4: (95) exit\n'+text+'\nprocessed 6 insns (limit 1000000)\n'
            self.assertEqual(verifier_failure(raw),(text,4))
            self.assertEqual(classify(text),category)

    def test_native_call_readonly_map_write_has_a_terminal_diagnostic(self):
        # Actual scheduler receipts: rate_limit_us_show at 49 and
        # update_sched_domain_debugfs at 64, both calling vsnprintf.
        for pc, size in [(49, 4), (64, 15)]:
            message = f'write into map forbidden, value_size={size} off=0 size=1'
            raw = (f'Validating source() func#1...\n{pc}: (85) call vsnprintf#66165\n'
                   + message + '\nprocessed 45 insns (limit 1000000)\n')
            self.assertEqual(verifier_failure(raw), (message, pc))
            self.assertEqual(classify(message), 'memory_write_authority')
            row = dict(function='source', id=0, compiled=True)
            apply_verdict(row, dict(rc=-13), raw, '')
            self.assertEqual(row['own_body_verdict'], 'rejected')
            self.assertEqual(row['verifier_message'], message)
            self.assertEqual(row['verifier_class'], 'memory_write_authority')
            continued = raw + f'{pc+1}: (95) exit\n'
            self.assertEqual(classify(verifier_failure(continued)[0]), 'no_diagnostic')

    def test_nullable_trusted_argument_has_a_terminal_diagnostic(self):
        # Retained real nofault receipt: wk-hubs-20261012T121333212466Z,
        # load 11038, instruction 36. Its message follows the kfunc call.
        for index in (0, 3):
            text = f'Possibly NULL pointer passed to trusted arg{index}'
            raw = ('Validating source() func#1...\n'
                   '35: (bf) r2 = r3\n36: (85) call fault_load#28283\n' +
                   text + '\nprocessed 34 insns (limit 1000000)\n')
            self.assertEqual(verifier_failure(raw), (text, 36))
            self.assertEqual(classify(text), 'pointer_provenance')
            row = dict(function='source', id=0, compiled=True)
            apply_verdict(row, dict(rc=-13), raw, '')
            self.assertEqual(row['own_body_verdict'], 'rejected')
            self.assertEqual(row['verifier_message'], text)
            self.assertEqual(row['verifier_class'], 'pointer_provenance')
            # A prior note is not terminal if instruction analysis continues.
            self.assertEqual(verifier_failure(raw + '37: (95) exit\n')[1], 37)
            self.assertEqual(classify(verifier_failure(raw + '37: (95) exit\n')[0]),
                             'no_diagnostic')

    def test_native_pointee_and_buffer_contract_diagnostics(self):
        # Open-boundary KVM: __d_free 13300 and memdup_user. These are
        # terminating call failures, although the older whitelist missed them.
        messages = [
            ('arg#0 pointer type STRUCT kmem_cache must point to scalar, or struct with scalar', 'btf_prototype'),
            ('arg#1 nonzero byte count requires a non-NULL buffer', 'pointer_provenance'),
        ]
        for message, category in messages:
            raw = ('Validating source() func#1...\n10: (85) call native#45685\n' +
                   message + '\nprocessed 9 insns (limit 1000000)\n')
            self.assertEqual(verifier_failure(raw), (message, 10))
            self.assertEqual(classify(message), category)
            row = dict(function='source', id=0, compiled=True)
            apply_verdict(row, dict(rc=-22), raw, '')
            self.assertEqual(row['own_body_verdict'], 'rejected')
            self.assertEqual(row['verifier_message'], message)
            self.assertEqual(owner(cause(row), []), 'V')
            continued = raw + '11: (95) exit\n'
            self.assertEqual(classify(verifier_failure(continued)[0]), 'no_diagnostic')

    def test_callback_linkage_diagnostic_retains_named_body_and_instruction(self):
        # Real stricter-image receipt: prepared 103220Z, __hrtimer_setup 6345.
        raw = ("Func#1 ('safe') is safe for any args that match its prototype\n"
               "Validating source() func#2...\n48: (18) r2 = 0x19\n"
               "callback function not static\nprocessed 39 insns (limit 1000000)\n")
        self.assertEqual(verifier_failure(raw), ('callback function not static', 48))
        row = dict(function='source', id=0, compiled=True)
        apply_verdict(row, dict(rc=-22), raw, '')
        self.assertEqual(row['own_body_verdict'], 'rejected')
        self.assertEqual(row['verifier_class'], 'global_linkage')
        self.assertEqual(row['verifier_instruction'], 48)
        self.assertEqual(row['subprogram_verdicts'][0]['verdict'], 'admitted')
        self.assertEqual(owner(cause(row), []), 'V')
        # A message followed by more instructions is not a terminal stop.
        continued = raw + '50: (95) exit\n'
        self.assertEqual(classify(verifier_failure(continued)[0]), 'no_diagnostic')

    def test_native_pointee_cause_does_not_split_by_record_spelling(self):
        keys = set()
        for index, kind, name in [(0, 'STRUCT', 'kmem_cache'), (1, 'STRUCT', 'dentry'), (2, 'UNKNOWN', '')]:
            text = f'arg#{index} pointer type {kind} {name} must point to scalar, or struct with scalar'
            row = dict(compiled=True, verification='verifier_failure',
                       verifier_class=classify(text), verifier_message=text)
            keys.add(cause(row))
        self.assertEqual(keys, {'btf_prototype: native argument pointee must be scalar or a scalar-only struct'})

    def test_unregistered_koperation_is_not_a_budget_or_body_rejection(self):
        # Actual wk-20261011T081925Z loads 1256/1309/1606/1611.
        diagnostic = 'kfunc btf_id 28090 is not registered as a KOperation'
        raw = diagnostic+'\nprocessed 0 insns (limit 1000000) max_states_per_insn 0\n'
        self.assertEqual(verifier_failure(raw), (diagnostic, None))
        row = dict(id=1256, function='native_calibrate_tsc', compiled=True)
        apply_verdict(row, dict(rc=-2, errno=2), raw, 'BPF program load failed: -ENOENT')
        self.assertEqual(row['own_body_verdict'], 'not_checked')
        self.assertFalse(row['admitted'])
        self.assertEqual(row['load_verifier_class'], 'koperation_registration')
        self.assertEqual(cause(row), 'koperation_registration: kfunc btf_id # is not registered as a KOperation')
        self.assertEqual(owner(cause(row), []), 'U')

    def test_global_caller_success_survives_failing_callee(self):
        raw = """Validating caller() func#1...
Func#1 ('caller') is safe for any args that match its prototype
Validating callee() func#2...
25: (79) r0 = *(u64 *)(r1 +8)
R1 invalid access to memory, mem_size=8 off=8 size=8
processed 12 insns (limit 1000000)
"""
        row = dict(id=0,function='caller',compiled=True)
        apply_verdict(row,dict(rc=-13),raw,'libbpf: prog: BPF program load failed')
        self.assertTrue(row['admitted'])
        self.assertEqual(row['own_body_verdict'],'admitted')
        self.assertEqual(row['load_verification'],'verifier_failure')
        self.assertEqual(row['failed_subprogram'],'callee')
        other = dict(id=1,function='callee',compiled=True,admitted=False,subprogram_verdicts=[])
        collect_evidence([row,other])
        self.assertFalse(other['admitted'])
        self.assertEqual(other['verifier_instruction'],25)
        graph = dict(caller=dict(callees='callee',indirect=0),callee=dict(callees='',indirect=0))
        self.assertEqual(complete_functions([row,other],graph),set())
        unchecked = dict(id=2,function='later',compiled=True)
        apply_verdict(unchecked,dict(rc=-13),raw,'libbpf: prog: BPF program load failed')
        self.assertEqual(unchecked['own_body_verdict'],'not_checked')
        self.assertEqual(unchecked['verification'],'not_checked')

    def test_page_preserves_required_low_frequency_causes_in_rank_order(self):
        clusters=[dict(cause=f'other {n}',functions=100-n) for n in range(24)]
        required=['assembly: required instruction lowering', 'codegen: unimplemented opcode',
                  'dependency not compiled']
        clusters.extend(dict(cause=cause,functions=3-n) for n,cause in enumerate(required))
        selected=report.page_clusters(clusters)
        self.assertEqual(len(selected),20)
        self.assertTrue(set(required)<=set(c['cause'] for c in selected))
        self.assertEqual([c['functions'] for c in selected],sorted((c['functions'] for c in selected),reverse=True))
        self.assertEqual(selected[:17],clusters[:17])

    def test_page_displays_resolved_opcode_without_inventing_failures(self):
        clusters=[dict(cause='dependency not compiled',functions=100),
                  dict(cause='assembly: CPU binding',functions=90)]
        clusters.extend(dict(cause=f'other {n}',functions=80-n) for n in range(24))
        original=[dict(c) for c in clusters]
        selected=report.page_clusters(clusters)
        self.assertEqual(len(selected),20)
        self.assertEqual(selected[:-1],clusters[:19])
        self.assertEqual(selected[-1],dict(cause='codegen: unimplemented opcode',functions=0,owner='U'))
        self.assertEqual(clusters,original)
        self.assertEqual([c['functions'] for c in selected],sorted((c['functions'] for c in selected),reverse=True))
        empty=report.page_clusters([])
        self.assertEqual(len(empty),3)
        self.assertTrue(all(c['functions']==0 for c in empty))

    def test_mc_assembly_requirements_keep_fault_and_cpu_causes_distinct(self):
        row=dict(compiled=False,compiler_stage='assembly-requirements')
        for opcode,kind in [('MOV8rm',3),('MOV16rm',3),('MOV32rm',3),('MOV64rm',3),('MOV64rm',20)]:
            text=f'error: unlowered x86 assembly: exception opcode={opcode} type={kind} data={kind} fixup=.text:9 in caller'
            normalized,_=compiler_cause(row,text)
            self.assertEqual(normalized,f'assembly: Linux exception recovery ({opcode}, type {kind})')
            self.assertEqual(owner(normalized,[]),'P')
        text='error: unlowered x86 assembly: segmented opcode=MOV32rm; typed CPU/context storage binding required in caller'
        normalized,_=compiler_cause(row,text)
        self.assertEqual(owner(normalized,[]),'U')
        self.assertEqual(owner('blocked_subprogram: '+normalized,[]),'U')
        combined=text+'\nunlowered x86 assembly: exception opcode=MOV64rm type=3 data=3 in caller'
        normalized,_=compiler_cause(row,combined)
        self.assertEqual(normalized,'assembly: typed CPU/context storage binding required')
        self.assertEqual(owner(normalized,[]),'U')
        reverse='\n'.join(reversed(combined.splitlines()))
        normalized,_=compiler_cause(row,reverse)
        self.assertEqual(normalized,'assembly: Linux exception recovery (MOV64rm, type 3)')
        self.assertEqual(owner(normalized,[]),'P')

    def test_mc_memory_requirements_route_actual_missing_contract(self):
        row=dict(compiled=False,compiler_stage='assembly-requirements')
        for opcode,binding in [('INC64m','local_add64'),('CMPXCHG64rm','local_cmpxchg64')]:
            text=f'error: unlowered x86 assembly: opcode={opcode}; KOperation binding missing: {binding} in caller'
            normalized,_=compiler_cause(row,text)
            self.assertIn(binding,normalized)
            self.assertEqual(owner(normalized,[]),'P')
        text='error: unlowered x86 assembly: opcode=CMPXCHG64rm; pointer exchange requires source alignment and typed pointer storage in caller'
        normalized,_=compiler_cause(row,text)
        self.assertEqual(owner(normalized,[]),'V')
        self.assertEqual(owner('blocked_subprogram: '+normalized,[]),'V')

    def test_locked_logical_requirement_keeps_the_effect_owner(self):
        row=dict(compiled=False,compiler_stage='assembly-requirements')
        for operation in ('AND','OR','XOR'):
            for bits in (8,16,32,64):
                text=f'error: unlowered x86 assembly: locked opcode={operation}{bits}mi; atomic memory update requires typed storage or instruction-result binding in caller'
                normalized,diagnostic=compiler_cause(row,text)
                self.assertIn('locked opcode=',normalized)
                self.assertEqual(owner(normalized,[]),'U')
                self.assertEqual(owner('blocked_subprogram: '+normalized,[]),'U')
        normalized,_=compiler_cause(row,'error: unlowered x86 assembly: opcode=XOR8mi; instruction or operand lowering required in caller')
        self.assertEqual(owner(normalized,[]),'P')

    def test_function_error_suffix_is_context_not_a_compiler_diagnostic(self):
        row = dict(compiled=False, compiler_stage='types')
        fatal = 'LLVM ERROR: unresolved indirect call target set before BPF code generation'
        for name, signature in [('acpi_ds_method_error', 'i32 (i32, i32, i16, i32, ptr)'),
                                ('handle_zstd_error', 'void (ptr)')]:
            text = f'unresolved indirect call in {name}: {signature} missing_btf_prototype no_function_targets line=213\n{fatal}\n'
            normalized, diagnostic = compiler_cause(row, text)
            self.assertEqual(normalized, 'types: '+fatal)
            self.assertEqual(diagnostic, fatal)
            self.assertEqual(owner(normalized, []), 'SC')
            self.assertEqual(run.message(text), fatal)
            with tempfile.TemporaryDirectory() as tmp:
                folder = Path(tmp)
                log = folder/'compile/1/types.gz'
                log.parent.mkdir(parents=True)
                log.write_bytes(gzip.compress((json.dumps(dict(rc=1))+'\n'+text).encode()))
                saved = dict(row, id=1, compiler_message=text.splitlines()[0])
                enrich_compiler_failures(folder, [saved])
                self.assertEqual(saved['compiler_message'], fatal)
                self.assertEqual(saved['compiler_cause'], normalized)

    def test_assembly_pool_and_opcode_owner(self):
        row = dict(compiled=False,compiler_stage='codegen')
        for text in ["error: invalid register/token name", "error: constraint '{@cce}'",
                     "error: couldn't allocate output register for constraint '{ax}'"]:
            normalized, _ = compiler_cause(row,text)
            self.assertEqual(normalized,'codegen: x86 inline assembly reached BPF backend')
            self.assertEqual(owner(normalized,[]),'P')
        normalized, _ = compiler_cause(row,'LLVM ERROR: unimplemented opcode')
        self.assertEqual(normalized,'codegen: unimplemented opcode')
        self.assertEqual(owner(normalized,[]),'U')

        self.assertEqual(owner('codegen: LLVM ERROR: Named registers not implemented for this target',[]),'P')
        self.assertEqual(owner('unresolved_indirect_call: unknown opcode 8d',[]),'SC')
        row=dict(compiled=True,verification='not_checked',verifier_class='load_entry',
                 load_verifier_class='unresolved_indirect_call',load_verifier_message='unknown opcode 8d')
        self.assertEqual(cause(row),'unresolved_indirect_call: CALLX opcode 8d')
        self.assertEqual(owner(cause(row),[]),'SC')
        row=dict(compiled=False,compiler_stage='codegen')
        for name in ['parse_early_options','parse_early_param']:
            text='error: kernel-src/init/main.c:738:2: in function '+name+' void (ptr): 0x123: i64 = GlobalAddress<ptr @__ebpfos_callback_0> 0, kernel-src/init/main.c:738:2 too many arguments'
            normalized,_=compiler_cause(row,text)
            self.assertEqual(normalized,'codegen: unsupported argument ABI')
            self.assertEqual(owner(normalized,[]),'V')
        normalized,_=compiler_cause(row,'error: kernel-src/lib/string_helpers.c:989:9: in function initcall_blacklisted i1 (ptr): Looks like the BPF stack limit is exceeded.')
        self.assertEqual(normalized,'codegen: BPF stack limit exceeded')
        self.assertEqual(owner(normalized,[]),'U')

    def test_by_value_abi_failures_do_not_split_on_callee_or_source_context(self):
        row=dict(compiled=False,compiler_stage='codegen')
        for name,callee,path,location,address in [
                ('zstd_create_ddict_byreference','ZSTD_createDDict_advanced',
                 'kernel-src/lib/zstd/zstd_decompress_module.c','62:9','0x61391e611030'),
                ('ZSTD_createDCtx','ZSTD_createDCtx_advanced',
                 'kernel-src/lib/zstd/decompress/zstd_decompress.c','227:4','0x9876543210')]:
            raw=(f'error: {path}:{location}: in function {name} ptr (ptr, i64, ptr): '
                 f'{address}: i64 = GlobalAddress<ptr @{callee}> 0, '
                 f'{path}:{location} pass by value not supported\n')
            normalized,diagnostic=compiler_cause(row,raw)
            self.assertEqual(normalized,'codegen: unsupported argument ABI')
            self.assertEqual(diagnostic,'pass by value not supported')
            self.assertEqual(owner(normalized,[]),'V')

    def test_first_body_failure_keeps_its_instruction_and_evidence(self):
        first = dict(function='source',raw_function='source',subprogram=2,
                     verdict='rejected',message="R1 invalid mem access 'mem_or_null'",instruction=14)
        later = dict(first,instruction=119)
        target = dict(id=20,function='source',compiled=True,admitted=False,
                      subprogram_verdicts=[later])
        context = dict(id=3,function='caller',compiled=True,admitted=False,
                       subprogram_verdicts=[first])
        collect_evidence([target,context])
        self.assertEqual(target['verifier_instruction'],14)
        self.assertEqual(target['own_body_evidence']['load_id'],3)
        self.assertEqual(target['own_body_evidence']['instruction'],14)
        # An independent global success supersedes the rejection and supplies
        # positive evidence, even when it occurs in another real load.
        success = dict(id=30,function='other',compiled=True,admitted=False,
                       subprogram_verdicts=[dict(first,verdict='admitted')])
        collect_evidence([target,context,success])
        self.assertTrue(target['admitted'])
        self.assertIsNone(target['verifier_instruction'])
        self.assertEqual(target['own_body_evidence']['verdict'],'admitted')
        self.assertEqual(target['own_body_evidence']['load_id'],30)

    def test_subset_dependency_ranking_keeps_full_callee_context(self):
        root = dict(function='root',compiled=True,admitted=False,blocking_callees=['missing'],
                    verifier_class='unresolved_symbol')
        bound = dict(function='bound',compiled=True,admitted=False,blocking_callees=[],
                     verifier_class='unresolved_symbol',
                     load_verifier_message="libbpf: failed to find BTF for extern 'available'")
        other = dict(function='other',compiled=True,admitted=False,blocking_callees=['missing'],
                     dependency_status='unchanged outside cohort')
        rows = [root,bound,other,dict(function='available',compiled=True,admitted=False),
                dict(function='missing',compiled=False,admitted=False,
                     compiler_cause='codegen: unimplemented opcode')]
        ranked = dependency_rank(rows,{},root_names={'root','bound'})
        self.assertEqual([(r['callee'],r['functions'],r['state']) for r in ranked],
                         [('missing',1,'not compiled')])
        self.assertEqual(root['dependency_status'],'dependency not compiled')
        self.assertEqual(bound['dependency_status'],'dependency binding unresolved')
        self.assertEqual(bound['unresolved_compiled_callees'],['available'])
        self.assertEqual(other['dependency_status'],'unchanged outside cohort')
        self.assertNotIn('blocking_dependencies',rows[3])

    def test_unavailable_assembly_dependency_keeps_its_failure_owner(self):
        def caller(name, blockers):
            return dict(function=name,compiled=True,admitted=False,
                        blocking_callees=blockers,verifier_class='unresolved_symbol')
        rows = [caller('a',['saved_stack','bad_abi','bad_decode','typed_cpu','bound','lifted','no_failure','ir']),
                caller('b',['saved_stack']),
                dict(function='ir',compiled=False,admitted=False,
                     compiler_cause='codegen: unimplemented opcode')]
        assembly = [dict(function=name,status='unavailable',lifted=False,**failure)
                    for name,failure in [
                        ('saved_stack',dict(failure='function reads incoming state not bound by its caller ABI: unbound.register.4')),
                        ('bad_abi',dict(abi_failure='physical result disagrees',failure='later failure')),
                        ('bad_decode',dict(decode_failure='unknown encoding',failure='later failure')),
                        ('typed_cpu',dict(failure='typed CPU/context storage binding required')),
                        ('no_failure',dict()),
                        ('ir',dict(failure='an assembly failure cannot replace the IR compiler failure'))]]
        assembly.append(dict(function='lifted',status='lifted',lifted=True,failure='stale'))
        control = dependency_rank(rows,{})
        candidate = dependency_rank(rows,{},assembly=assembly)
        self.assertEqual([(r['callee'],r['functions'],r['examples']) for r in control],
                         [(r['callee'],r['functions'],r['examples']) for r in candidate])
        ranked = {r['callee']:r for r in candidate}
        self.assertEqual(ranked['saved_stack']['owner'],'P')
        self.assertEqual(ranked['saved_stack']['state'],'unavailable assembly body')
        self.assertEqual(ranked['saved_stack']['compiler_cause'],
                         'assembly_lifting: '+assembly[0]['failure'])
        self.assertEqual(ranked['bad_abi']['owner'],'V')
        self.assertEqual(ranked['bad_decode']['owner'],'P')
        self.assertEqual(ranked['typed_cpu']['owner'],'U')
        self.assertEqual(ranked['ir']['owner'],'U')
        self.assertEqual(ranked['ir']['compiler_cause'],'codegen: unimplemented opcode')
        for name in ['bound','lifted','no_failure']:
            self.assertEqual(ranked[name]['state'],'unavailable body or binding')
            self.assertEqual(ranked[name]['owner'],'SC')
            self.assertIsNone(ranked[name]['compiler_cause'])

    def test_named_uncompiled_callee_ranking(self):
        rows = [dict(function=n,compiled=True,admitted=False,blocking_callees=['bad'],
                     verifier_class='unresolved_symbol',verification='libbpf_failure',
                     load_verifier_message="libbpf: failed to find BTF for extern 'bad'") for n in ['a','b']]
        rows += [dict(function='bad',compiled=False,admitted=False,compiler_cause='codegen: unimplemented opcode')]
        ranked = dependency_rank(rows,{})
        self.assertEqual(ranked[0]['callee'],'bad')
        self.assertEqual(ranked[0]['functions'],2)
        self.assertEqual(ranked[0]['owner'],'U')
        self.assertEqual(rows[0]['unresolved_load_symbols'],['bad'])
        self.assertEqual(rows[0]['blocking_callees'],['bad'])
        self.assertEqual(cause(rows[0]),'dependency not compiled')
        # The missing ELF symbol can be a compiled function omitted because its
        # real closure cannot be loaded. Name the uncompiled graph member.
        rows[0]['load_verifier_message']="libbpf: failed to find BTF for extern 'b'"
        ranked = dependency_rank(rows,{})
        self.assertEqual([r['callee'] for r in ranked],['bad'])
        self.assertEqual(rows[0]['unresolved_load_symbols'],['b'])
        rows[0]['own_body_verdict']='rejected'
        rows[0]['verifier_class']='pointer_provenance'
        rows[0]['verifier_message']='R1 invalid mem access scalar'
        dependency_rank(rows,{})
        self.assertNotIn('dependency_status',rows[0])
        self.assertTrue(cause(rows[0]).startswith('pointer_provenance:'))

    def test_unavailable_extern_bindings_are_named_dependencies(self):
        # Real saved loads failed on these externs without any uncompiled
        # function in their recorded call closure. Storage is a binding,
        # never a function body invented to complete the load.
        rows = [dict(function=name,compiled=True,admitted=False,
                     blocking_callees=[],own_body_verdict='not_checked',
                     verifier_class='unresolved_symbol',verification='libbpf_failure',
                     load_verifier_message="libbpf: failed to find BTF for extern 'phys_base' [79] section: -2")
                for name in ['vdso_fault','other']]
        rows.append(dict(function='x86_pmu_filter',compiled=True,admitted=False,
                         blocking_callees=['__ebpfos_bound_x86_pmu_filter'],
                         own_body_verdict='not_checked',verifier_class='unresolved_symbol',
                         verification='libbpf_failure',
                         load_verifier_message="libbpf: failed to find BTF for extern '__ebpfos_bound_x86_pmu_filter': -2"))
        original_message=rows[0]['load_verifier_message']
        ranked=dependency_rank(rows,{})
        self.assertEqual([(r['callee'],r['functions']) for r in ranked],
                         [('phys_base',2),('__ebpfos_bound_x86_pmu_filter',1)])
        self.assertEqual(rows[0]['blocking_dependencies'],['phys_base'])
        self.assertEqual(rows[0]['blocking_callees'],[])
        self.assertEqual(rows[0]['load_verifier_message'],original_message)
        self.assertTrue(all(cause(row)=='dependency not compiled' for row in rows))
        # A named own-body verdict is kept even when another load or callee
        # lacks an extern. Stale dependency classifications are removed.
        rows[0].update(admitted=True,own_body_verdict='admitted')
        rows[1].update(own_body_verdict='rejected',verifier_class='pointer_provenance',
                       verifier_message='R1 invalid mem access scalar')
        dependency_rank(rows,{})
        self.assertNotIn('dependency_status',rows[0])
        self.assertNotIn('dependency_status',rows[1])
        self.assertTrue(cause(rows[1]).startswith('pointer_provenance:'))

    def test_compiled_callee_imports_keep_their_compilation_and_named_rank(self):
        rows=[dict(function=name,compiled=True,admitted=False,blocking_callees=[],
                   own_body_verdict='not_checked',verifier_class='unresolved_symbol',
                   verification='libbpf_failure',
                   load_verifier_message="libbpf: failed to find BTF for extern 'gate_vma_name': -2")
              for name in ['get_gate_vma','in_gate_area']]
        rows.append(dict(function='gate_vma_name',compiled=True,admitted=True))
        self.assertEqual(dependency_rank(rows,{}),[])
        self.assertEqual(cause(rows[0]),'dependency binding unresolved')
        self.assertEqual(compiled_binding_rank(rows),[
            dict(callee='gate_vma_name',functions=2,examples=['get_gate_vma','in_gate_area'],owner='SC')])
        self.assertTrue(all(row['compiled'] for row in rows))
        self.assertTrue(rows[2]['admitted'])
        rows[0].update(own_body_verdict='rejected',verifier_class='pointer_provenance',
                       verifier_message='R1 invalid mem access scalar')
        dependency_rank(rows,{})
        self.assertEqual(compiled_binding_rank(rows)[0]['functions'],1)
        self.assertTrue(cause(rows[0]).startswith('pointer_provenance:'))

    def test_native_extern_sections_are_elf_metadata_failures(self):
        failure="libbpf: unrecognized extern section '.init.text'"
        self.assertEqual(classify(failure),'elf_section')
        self.assertEqual(owner('elf_section: '+failure,[]),'V')

    def test_retention_retires_published_raw_and_preserves_active_units(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            for stamp in ['000001','000002','000003','000004']:
                folder=root/('wk-20261008T'+stamp+'Z');folder.mkdir()
                for artifact in ['units','objects','load-objects']:(folder/artifact).mkdir()
                partial=folder/'interrupted-load-preparation-123456';partial.mkdir()
                (partial/'load-objects').mkdir()
                with gzip.open(partial/'driver.gz','wb') as f:f.write(b'saved old driver')
                if stamp=='000004':continue
                with gzip.open(folder/'summary.json.gz','wt') as f:json.dump(dict(diagnostic=False,compiled=int(stamp)),f)
                with gzip.open(folder/'per-function.jsonl.gz','wt') as f:f.write('{}\n')
                with gzip.open(folder/'function-debug-names.tsv.gz','wt') as f:f.write('source.1\tsource\n')
                with gzip.open(folder/'function-delta.json.gz','wt') as f:json.dump(dict(gained=['source.1'],lost=['source.0']),f)
                with gzip.open(folder/'whole-run-audit.json.gz','wt') as f:json.dump(dict(kvm_loads=17),f)
            prune(root,publisher=lambda *args:None)
            self.assertFalse((root/'wk-20261008T000001Z').exists())
            self.assertTrue((root/'wk-history/wk-20261008T000001Z.tar.gz').exists())
            with tarfile.open(root/'wk-history/wk-20261008T000001Z.tar.gz') as archive:
                with gzip.GzipFile(fileobj=archive.extractfile('function-debug-names.tsv.gz')) as census:
                    self.assertEqual(census.read(), b'source.1\tsource\n')
                with gzip.open(archive.extractfile('function-delta.json.gz'),'rt') as f:
                    self.assertEqual(json.load(f),dict(gained=['source.1'],lost=['source.0']))
                with gzip.open(archive.extractfile('whole-run-audit.json.gz'),'rt') as f:
                    self.assertEqual(json.load(f),dict(kvm_loads=17))
            for stamp in ['000002','000003']:
                self.assertFalse((root/('wk-20261008T'+stamp+'Z')).exists())
                self.assertFalse((root/('wk-20261008T'+stamp+'Z')/'units').exists())
                self.assertFalse((root/('wk-20261008T'+stamp+'Z')/'interrupted-load-preparation-123456/load-objects').exists())
                self.assertFalse((root/('wk-20261008T'+stamp+'Z')/'interrupted-load-preparation-123456/driver.gz').exists())
            self.assertTrue((root/'wk-20261008T000004Z/units').exists())
            self.assertTrue((root/'wk-20261008T000004Z/interrupted-load-preparation-123456/load-objects').exists())
            self.assertEqual([r['compiled'] for r in previous_reports(root,'wk-20261008T000002Z')],[1])
            self.assertEqual([r['compiled'] for r in previous_reports(root,'wk-20261008T000004Z')],[1,2,3])

    def test_retirement_keeps_legacy_guest_settings_and_named_gradients(self):
        from report import previous_gradients
        with tempfile.TemporaryDirectory() as tmp:
            results = Path(tmp); folder = results/'wk-20261008T000001Z'
            (folder/'kvm').mkdir(parents=True)
            command = b'{"argv":["qemu","-smp","4","-m","4096"]}\n'
            serial = gzip.compress(command + b'redundant published boot log\n')
            (folder/'kvm/0.serial.gz').write_bytes(serial)
            (folder/'kvm/0.tar.gz').write_bytes(b'published redundant triplets')
            (folder/'summary.json.gz').write_bytes(gzip.compress(b'{"diagnostic":false}'))
            rows = [dict(function='root',compiled=True,admitted=True,closure_complete=False,
                         dependency_closure=['uncompiled']*1000),
                    dict(function='uncompiled',compiled=False,admitted=False,closure_complete=False)]
            (folder/'per-function.jsonl.gz').write_bytes(gzip.compress(
                ''.join(json.dumps(row)+'\n' for row in rows).encode()))
            before = previous_gradients(folder)
            prune(results,publisher=lambda *args:None)
            self.assertEqual(previous_gradients(folder),before)
            self.assertEqual(gzip.decompress((folder/'kvm/0.serial.gz').read_bytes()),command)
            self.assertFalse((folder/'kvm/0.tar.gz').exists())
            self.assertFalse((folder/'per-function.jsonl.gz').exists())
            with tarfile.open(results/'wk-history'/f'{folder.name}.tar.gz') as archive:
                data = gzip.decompress(archive.extractfile('per-function.jsonl.gz').read())
            self.assertNotIn(b'dependency_closure',data)

    def test_current_boundary_retains_replay_and_pair_inputs_only(self):
        import sys
        from types import SimpleNamespace
        with tempfile.TemporaryDirectory() as tmp:
            results = Path(tmp); folder = results/'wk-20261008T000001Z';folder.mkdir()
            (folder/'compiler').mkdir();(folder/'compiler/real.so.gz').write_bytes(b'compiler snapshot')
            (folder/'compile').mkdir();(folder/'compile/unneeded.gz').write_bytes(b'published log')
            (folder/'summary.json.gz').write_bytes(gzip.compress(b'{"diagnostic":false}'))
            (folder/'whole-run-audit.json.gz').write_bytes(gzip.compress(b'{"complete":true}'))
            row=dict(function='root',compiled=True,admitted=False,closure_complete=False,
                     own_body_verdict='rejected',verifier_message='nullable argument',dependency_closure=['dep']*1000)
            (folder/'per-function.jsonl.gz').write_bytes(gzip.compress((json.dumps(row)+'\n').encode()))
            with patch.object(sys.modules['__main__'],'CACHE',SimpleNamespace(run=folder),create=True):
                prune(results,publisher=lambda *args:None)
            self.assertTrue((folder/'compiler/real.so.gz').exists())
            self.assertTrue((folder/'whole-run-audit.json.gz').exists())
            self.assertFalse((folder/'compile').exists())
            retained = json.loads(gzip.decompress((folder/'per-function.jsonl.gz').read_bytes()))
            self.assertEqual(retained['verifier_message'],row['verifier_message'])
            self.assertNotIn('dependency_closure',retained)

    def test_retention_counts_external_raw_archives_and_recovers_their_tables(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for stamp in ['000001','000002','000003']:
                folder = root/('wk-20261008T'+stamp+'Z'); folder.mkdir()
                with gzip.open(folder/'summary.json.gz','wt') as stream:
                    json.dump(dict(diagnostic=False,compiled=int(stamp)),stream)
                with gzip.open(folder/'per-function.jsonl.gz','wt') as stream:
                    stream.write('{}\n')
            oldest = root/'wk-20261008T000001Z'
            saved = (oldest/'per-function.jsonl.gz').read_bytes()
            raw = root/(oldest.name+'.tar.gz')
            with tarfile.open(raw, 'w:gz') as archive:
                archive.add(oldest, arcname=oldest.name)
            import shutil
            shutil.rmtree(oldest)
            active = root/'wk-20261008T000004Z/units'; active.mkdir(parents=True)
            self.assertIn(str(raw), prune(root,publisher=lambda *args:None))
            self.assertFalse(raw.exists())
            self.assertTrue(active.is_dir())
            for stamp in ['000002','000003']:
                self.assertFalse((root/('wk-20261008T'+stamp+'Z')).exists())
            with tarfile.open(root/'wk-history/wk-20261008T000001Z.tar.gz') as archive:
                self.assertEqual(gzip.decompress(archive.extractfile('per-function.jsonl.gz').read()), gzip.decompress(saved))
            self.assertEqual([r['compiled'] for r in previous_reports(root,'wk-20261008T000004Z')],[1,2,3])

    def test_positive_gradient_delta_retains_losses_after_baseline_archival(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); previous = root/'wk-20261008T000001Z'; previous.mkdir()
            def body(name, compiled, admitted, complete):
                return dict(function=name, compiled=compiled, admitted=admitted, closure_complete=complete)
            before = [body('a',True,True,True), body('b',True,True,False),
                      body('c',False,False,False), body('d',False,False,False)]
            after = [body('a',False,False,False), body('b',True,True,False),
                     body('c',True,True,True), body('d',True,True,True)]
            with gzip.open(previous/'summary.json.gz','wt') as stream:
                json.dump(dict(diagnostic=False, compiled=2),stream)
            with gzip.open(previous/'per-function.jsonl.gz','wt') as stream:
                for row in before: stream.write(json.dumps(row)+'\n')
            expected = {key:dict(net=1, gained=2, lost=1)
                        for key in ['compiled','admitted','closure_complete']}
            expected_names = dict(compiled={'a','b'}, admitted={'a','b'}, closure_complete={'a'})
            self.assertEqual(gradient_delta(iter(after),previous),expected)
            self.assertEqual(previous_gradients(previous),expected_names)
            prune(root,publisher=lambda *args:None)
            import shutil
            if previous.exists():
                shutil.rmtree(previous)
            self.assertEqual(gradient_delta(iter(after),previous),expected)
            self.assertEqual(previous_gradients(previous),expected_names)

            # Shared disk cleanup can bundle the entire compact history too.
            history = root/'wk-history'
            with tarfile.open(root/'wk-history.tar.gz','w:gz') as archive:
                archive.add(history,arcname='wk-history')
            shutil.rmtree(history)
            self.assertEqual([r['compiled'] for r in previous_reports(root,'wk-20261008T000002Z')],[2])
            self.assertEqual(gradient_delta(iter(after),previous),expected)
            self.assertEqual(previous_gradients(previous),expected_names)
            self.assertFalse(history.exists())
            self.assertEqual(batch_audit.previous_value(previous,'summary.json.gz')['compiled'],2)
            self.assertEqual(batch_audit.previous_value(previous,'per-function.jsonl.gz',True),before)

    def test_gradient_projection_checks_footer_after_selected_name(self):
        with tempfile.TemporaryDirectory() as tmp:
            previous = Path(tmp)
            row = dict(function='root', compiled=True, admitted=True, closure_complete=True,
                       blocking_callees=['unused'] * 1000)
            encoded = gzip.compress((json.dumps(row)+'\n').encode())
            (previous/'per-function.jsonl.gz').write_bytes(encoded + gzip.compress(b'trailing')[:-4])
            with self.assertRaises(EOFError): previous_gradients(previous, {'root'})

    def test_cohort_delta_uses_source_names_when_prepared_ids_move(self):
        with tempfile.TemporaryDirectory() as tmp:
            previous = Path(tmp)
            before = [dict(id=1, function='root', compiled=True, admitted=True, closure_complete=True),
                      dict(id=2, function='outside', compiled=True, admitted=True, closure_complete=True)]
            after = [dict(id=2, function='root', compiled=True, admitted=False, closure_complete=False),
                     dict(id=1, function='auxiliary', compiled=True, admitted=True, closure_complete=True)]
            with gzip.open(previous/'per-function.jsonl.gz', 'wt') as stream:
                for row in before: stream.write(json.dumps(row)+'\n')
            self.assertEqual(gradient_delta(iter(after), previous, {'root'}), {
                'compiled': dict(net=0, gained=0, lost=0),
                'admitted': dict(net=-1, gained=0, lost=1),
                'closure_complete': dict(net=-1, gained=0, lost=1)})

    def test_delta_does_not_mix_guest_images_in_live_or_retired_runs(self):
        canonical = dict(input={'linked-ir.bc':'ir', 'vmlinux.btf':'btf', 'image.bzImage':'stock'})
        alternate = dict(input={'linked-ir.bc':'ir', 'vmlinux.btf':'l1-btf', 'image.bzImage':'l1'})
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for stamp, identity in [('000001',canonical), ('000002',alternate),
                                    ('000003',canonical), ('000004',alternate)]:
                folder = root/('wk-20261008T'+stamp+'Z'); folder.mkdir()
                summary = dict(diagnostic=False,compiled=int(stamp))
                # Older reports have identity only; new reports carry inputs
                # in the first archive member, without scanning the table.
                if stamp == '000004': summary['comparison_inputs'] = comparison_inputs(identity)
                with gzip.open(folder/'summary.json.gz','wt') as stream: json.dump(summary,stream)
                with gzip.open(folder/'identity.json.gz','wt') as stream: json.dump(identity,stream)
                with gzip.open(folder/'per-function.jsonl.gz','wt') as stream: stream.write('{}\n')
            prune(root,publisher=lambda *args:None)
            before = 'wk-20261008T000005Z'
            self.assertEqual([r['compiled'] for r in previous_reports(root,before,comparison_inputs(canonical))],[1,3])
            self.assertEqual([r['compiled'] for r in previous_reports(root,before,comparison_inputs(alternate))],[2,4])
            changed_ir = dict(input=dict(canonical['input'], **{'linked-ir.bc':'new-ir'}))
            self.assertEqual(previous_reports(root,before,comparison_inputs(changed_ir)),[])
            changed_btf = dict(input=dict(canonical['input'], **{'vmlinux.btf':'new-btf'}))
            self.assertEqual(previous_reports(root,before,comparison_inputs(changed_btf)),[])

    def test_poweroff_console_interleaving_is_transport_only(self):
        data = gzip.compress(b'actual recorded loader output')
        encoded = base64.b64encode(data).decode()
        text = 'WK_RESULTS_BEGIN\n'+encoded[:19]+'reboot: Power off not available: System halted instead'+encoded[19:]+'\nWK_RESULTS_END\nWK_COMPLETE\n'
        self.assertEqual(decode_results(text),data)

    def test_compiler_families_do_not_split_on_function_names(self):
        row = dict(compiled=False, compiler_stage='codegen',
            compiler_message="error: couldn't allocate output register for constraint '{@cce}' at line 2149787862")
        self.assertEqual(cause(row),'codegen: unsupported assembly register constraint {@cce}')
        self.assertEqual(owner(cause(row),['loop']),'P')
        row['compiler_message'] = 'error: in function verbose void (ptr, ptr, ...): variadic functions are not supported'
        self.assertEqual(cause(row),'codegen: unsupported variadic function ABI')
        self.assertEqual(owner("pointer_provenance: # invalid mem access '<symbol>'",[]),'V')
        self.assertEqual(owner("btf_prototype: arg## reference type('<symbol>') size cannot be determined",[]),'V')

    def test_prototype_clusters_do_not_split_on_measurement_or_legacy_names(self):
        rows=[]
        for name, candidates in [('number',['write']),('string',['pointer']),('legacy',['write'])]:
            debug=name if name=='legacy' else '__wk_btf_'+name.encode().hex()
            rows.append(dict(function=name,compiled=True,admitted=False,verification='verifier_failure',
                verifier_class='btf_prototype',idiom_candidates=candidates,
                verifier_message=f'Arg#0 type STRUCT in {debug}() is not supported yet.'))
        cluster,=report.failure_clusters(rows)
        self.assertEqual(cluster['functions'],3)
        self.assertEqual(cluster['owner'],'V')
        self.assertEqual(cluster['cause'],'btf_prototype: Arg## type STRUCT in <function>() is not supported yet.')
        self.assertEqual(cluster['examples'],['legacy','number','string'])
        self.assertEqual(len(cluster['idiom_breakdown']),2)
        self.assertEqual(len(cluster['diagnostic_breakdown']),3)
        self.assertIn('__wk_btf_',rows[0]['verifier_message'])
        for row in rows:
            row['verifier_class']='return_abi'
            debug=row['function'] if row['function']=='legacy' else '__wk_btf_'+row['function'].encode().hex()
            row['verifier_message']=f'Global function {debug}() return value not void or scalar. Only those are supported.'
        cluster,=report.failure_clusters(rows)
        self.assertEqual(cluster['functions'],3)
        self.assertEqual(cluster['owner'],'V')
        self.assertTrue(cluster['cause'].startswith('return_abi: Global function <function>() return value not void or scalar.'))

    def test_raw_checkpoint_clusters_recover_actual_idiom_breakdowns(self):
        # The three-entry stock checkpoint failed after loading because raw
        # compile rows had not yet received normal report annotations.
        rows=[dict(function=name, compiled=True, admitted=False,
                   verification='verifier_failure', verifier_class='return_abi',
                   verifier_message=f'Global function {name}() return value not void or scalar. Only those are supported.')
              for name in ['raw', 'annotated', 'unknown']]
        rows[1]['idiom_candidates']=[]
        before=json.loads(json.dumps(rows))
        with patch.object(report,'idioms',return_value={'raw':('lock','per_cpu'),
                                                     'annotated':('pointer',)}) as census:
            cluster,=report.failure_clusters(rows)
        census.assert_called_once_with()
        self.assertEqual(rows,before)
        self.assertEqual(cluster['functions'],3)
        self.assertEqual(cluster['idiom_breakdown'],[
            dict(annotation_status='available',idioms=['lock','per_cpu'],functions=1),
            dict(annotation_status='available',idioms=[],functions=1),
            dict(annotation_status='unavailable',idioms=[],functions=1)])
        # Already annotated reports and admitted-only rows need no archive.
        rows[0]['idiom_candidates']=['lock','per_cpu']
        rows[2]['idiom_candidates']=[]
        rows[2]['idiom_annotation_status']='unavailable'
        with patch.object(report,'idioms',side_effect=AssertionError('unnecessary census read')):
            self.assertEqual(report.failure_clusters(rows),[cluster])
            self.assertEqual(report.failure_clusters([
                dict(function='admitted',compiled=True,admitted=True)]),[])

    def test_auxiliary_callee_is_in_the_conjunction(self):
        graph = {'source':dict(id='0', function='source',callees='generated',indirect='0'),
                 'generated':dict(id='1',function='generated',callees='',indirect='0')}
        original = [dict(function='source',admitted=True)]
        self.assertEqual(complete_functions(original,graph),set())
        with tempfile.TemporaryDirectory(prefix='wk-aux-') as tmp:
            tmp = Path(tmp); (tmp/'rows').mkdir(); (tmp/'kvm').mkdir()
            with gzip.open(tmp/'rows/1.json.gz','wt') as stream:
                json.dump(dict(id=1,function='generated',compiled=True,admitted=False),stream)
            with tarfile.open(tmp/'kvm/0.tar.gz','w:gz') as archive:
                data = json.dumps(dict(rc=0,global_functions=2,stage='load')).encode()
                entry = tarfile.TarInfo('./1.json'); entry.size=len(data)
                archive.addfile(entry,io.BytesIO(data))
                data = b"Func#1 ('generated') is safe for any args that match its prototype\n"
                entry = tarfile.TarInfo('./1.verifier'); entry.size=len(data)
                archive.addfile(entry,io.BytesIO(data))
                entry = tarfile.TarInfo('./1.libbpf'); entry.size=0
                archive.addfile(entry,io.BytesIO(b''))
                data = b'{"rc":-2,"stage":"load"}'
                entry = tarfile.TarInfo('./0.json'); entry.size=len(data)
                archive.addfile(entry,io.BytesIO(data))
                entry = tarfile.TarInfo('./0.verifier'); entry.size=0
                archive.addfile(entry,io.BytesIO(b''))
                data = b"libbpf: bad relo against undefined symbol 'callee'\nlibbpf: failed to load object\n"
                entry = tarfile.TarInfo('./0.libbpf'); entry.size=len(data)
                archive.addfile(entry,io.BytesIO(data))
            aux = recover_auxiliary(tmp,original,list(graph.values()))
            self.assertEqual(complete_functions(original+aux,graph)&{'source'},{'source'})
            failed = [dict(id=0,function='source',rc=-2,admitted=False,verifier_message='failed to load object')]
            refresh_failure_diagnostics(tmp,failed)
            self.assertEqual(failed[0]['verifier_class'],'unresolved_symbol')
            self.assertIn("undefined symbol 'callee'",failed[0]['verifier_message'])

    def test_cycles_external_edges_and_indirect(self):
        graph = {n: dict(callees=c, indirect=i) for n,c,i in [
            ('leaf','',0), ('a','b,leaf',0), ('b','a',0), ('missing','outside',0),
            ('unknown','leaf',1), ('upstream','unknown',0), ('caller','rejected',0), ('rejected','',0)]}
        rows = [dict(function=n, admitted=n!='rejected') for n in graph]
        self.assertEqual(complete_functions(rows, graph), {'leaf','a','b'})
        rows = [r for r in rows if r['function']!='leaf']
        self.assertEqual(complete_functions(rows, graph), set())

    def test_first_failure_precedes_statistics(self):
        raw = "Validating f() func#1...\n8: (79) r2 = *(u64 *)(r1 +0)\nR2 invalid mem access 'scalar'\nprocessed 10 insns (limit 1000000)\n"
        failure, instruction = verifier_failure(raw)
        self.assertEqual(instruction, 8)
        self.assertEqual(classify(failure), 'pointer_provenance')
        self.assertEqual(verifier_failure('R1 type=scalar expected=fp\n')[0], 'R1 type=scalar expected=fp')
        raw = "libbpf: elf: skipping unrecognized section\nlibbpf: bad relo against undefined symbol 'callee'\nlibbpf: failed to load object\n"
        failure, _ = verifier_failure(raw)
        self.assertIn("undefined symbol 'callee'", failure)
        self.assertEqual(classify(failure),'unresolved_symbol')
        self.assertEqual(classify("libbpf: failed to find BTF for extern 'trace_func': -2"),'unresolved_symbol')
        self.assertEqual(classify('unknown opcode 8d'),'unresolved_indirect_call')

    def test_recursive_call_graph_failure_precedes_zero_work_statistics(self):
        name = '__wk_btf_4653455f726561644e436f756e745f626d6932'
        failure = f'recursive call from {name}() to {name}()'
        raw = (f'func#0 @0\nfunc#1 @11\n{failure}\n'
               'processed 0 insns (limit 1000000) max_states_per_insn 0 '
               'total_states 0 peak_states 0 mark_read 0\n')
        self.assertEqual(verifier_failure(raw), (failure, None))
        self.assertEqual(classify(failure), 'call_structure')
        row = dict(function='ZSTD_decodeSeqHeaders', compiled=True)
        apply_verdict(row, dict(rc=-22, stage='load', global_functions=0), raw,
                      "libbpf: prog '__wk_load_test': BPF program load failed: -EINVAL\n")
        self.assertFalse(row['admitted'])
        self.assertEqual(row['own_body_verdict'], 'not_checked')
        self.assertEqual(row['verifier_message'], failure)
        self.assertEqual(row['verifier_class'], 'load_entry')
        self.assertEqual(row['load_verifier_class'], 'call_structure')
        self.assertEqual(cause(row), 'call_structure: recursive call')
        other = dict(row, load_verifier_message='recursive call from other() to third()')
        self.assertEqual(cause(other), cause(row))

    def test_named_global_root_is_required(self):
        raw = "Func#1 ('other') is safe for any args that match its prototype\n"
        row = dict(function='source')
        apply_verdict(row,dict(rc=0,global_functions=2),raw,'')
        self.assertFalse(row['admitted'])
        self.assertEqual(row['verification'],'not_global')
        raw = "Func#2 ('source') is safe for any args that match its prototype\n"
        apply_verdict(row,dict(rc=0,global_functions=2),raw,'')
        self.assertTrue(row['admitted'])

    def test_unreadable_register_is_a_terminal_diagnostic(self):
        # Actual map_lsapic_id failure in frozen wk-20261010T001808Z.
        # The optional BTF diagnostic did not stop the load; the EXIT did.
        name = '__wk_btf_' + 'map_lsapic_id'.encode().hex()
        raw = ("arg#0 reference type('UNKNOWN ') size cannot be determined: -22\n"
               "0: (18) r1 = 0xffff8881005a1550\n"
               f"Validating {name}() func#1...\n"
               "16: (55) if r4 != 0x0 goto pc+1\n"
               "17: (95) exit\nR0 !read_ok\n"
               "processed 14 insns (limit 1000000)\n")
        failure, pc = verifier_failure(raw)
        self.assertEqual((failure, pc), ('R0 !read_ok', 17))
        self.assertEqual(classify(failure), 'register_initialization')
        checks = verdicts(raw, True, verifier_failure)
        self.assertEqual(checks[-1]['message'], 'R0 !read_ok')
        self.assertEqual(checks[-1]['verdict'], 'rejected')
        self.assertNotIn('diagnostic_note', checks[-1])
        # The same stock diagnostic can identify an uninitialized call input.
        self.assertEqual(verifier_failure('8: (85) call pc+3\nR3 !read_ok\n'),
                         ('R3 !read_ok', 8))

    def test_optional_btf_diagnostic_does_not_hide_terminal_failure(self):
        # Recorded rcu_segcblist_advance failure, WK run 20261007T223250Z,
        # kvm/2.tar.gz, 5955.verifier. Both earlier diagnostics were nonfatal.
        raw = """arg#0 reference type('UNKNOWN ') size cannot be determined: -22
0: (18) r1 = 0xffff888005ebc350
3: (85) call pc+2
arg#0 type tag is not supported in static functions
6: (71) r3 = *(u8 *)(r1 +112)
7: (79) r3 = *(u64 *)(r1 +8)
8: (79) r3 = *(u64 *)(r3 +0)
R3 invalid mem access 'scalar'
processed 6 insns (limit 1000000)
"""
        failure, pc = verifier_failure(raw)
        self.assertEqual(failure, "R3 invalid mem access 'scalar'")
        self.assertEqual(pc, 8)
        self.assertEqual(classify(failure), 'pointer_provenance')
        # Recorded get_work_pool failure, same run, recovered-7.tar.gz.
        raw = """arg#0 reference type('UNKNOWN ') size cannot be determined: -22
0: (18) r1 = 0xffff88800255c550
2: (85) call pc+1
Global function get_work_pool() return value not void or scalar. Only those are supported.
Caller passes invalid args into func#1 ('get_work_pool')
processed 2 insns (limit 1000000)
"""
        failure, pc = verifier_failure(raw)
        self.assertIn('return value not void or scalar', failure)
        self.assertEqual(pc, 2)
        self.assertEqual(classify(failure), 'return_abi')
        self.assertEqual(verifier_failure("arg#0 reference type('UNKNOWN ') size cannot be determined: -22\n")[1], None)

    def test_quoted_pointer_type_does_not_assign_symbol_owner(self):
        for category, message in [
            ('btf_prototype', "arg#0 reference type('UNKNOWN ') size cannot be determined: -22"),
            ('pointer_provenance', "R1 invalid mem access 'mem_or_null'"),
            ('return_abi', 'Global function get_work_pool() return value not void or scalar. Only those are supported.'),
        ]:
            row = dict(compiled=True, verification='verifier_failure',
                       verifier_class=category, verifier_message=message)
            self.assertEqual(owner(cause(row), []), 'V')

    def test_measurement_names_do_not_choose_the_verifier_error_class(self):
        for name in ['source', '__wk_btf_'+b'source'.hex()]:
            self.assertEqual(classify("Caller passes invalid args into func#2 ('"+name+"')"), 'btf_prototype')
            self.assertEqual(classify("unexpected failure in '"+name+"'"), 'other')
        self.assertEqual(classify('invalid BTF metadata'), 'btf_metadata')

    def test_native_section_relocation_is_not_a_missing_callee(self):
        for message in [
            "libbpf: prog '__wk_load_test': bad call relo against 'set_reset_devices' in section '.init.text'",
            "libbpf: prog 'rdinit_setup': bad map relo against 'ramdisk_execute_command_set' in section '.init.data'",
        ]:
            self.assertEqual(classify(message),'elf_section')
            row=dict(compiled=True,verification='libbpf_failure',verifier_class=classify(message),verifier_message=message)
            self.assertEqual(cause(row),'elf_section: function or data section cannot be linked by libbpf')
            self.assertEqual(owner(cause(row),[]),'V')
        self.assertEqual(classify("libbpf: failed to find BTF for extern 'wk_missing_source': -2"),'unresolved_symbol')

    def test_prohibited_pointer_operation_is_the_terminal_failure(self):
        # Recorded is_free_buddy_page, WK 20261007T223250Z, 12445.verifier.
        raw = """arg#0 reference type('UNKNOWN ') size cannot be determined: -22
0: (18) r1 = 0xffff888000363550
2: (85) call pc+1
4: (b4) w0 = 1
5: (b7) r2 = 0
6: (bf) r3 = r1
7: (77) r3 >>= 6
R3 pointer arithmetic with >>= operator prohibited
processed 6 insns (limit 1000000)
"""
        failure, pc = verifier_failure(raw)
        self.assertEqual(failure, 'R3 pointer arithmetic with >>= operator prohibited')
        self.assertEqual(pc, 7)
        self.assertEqual(classify(failure), 'pointer_provenance')
        self.assertEqual(owner("unresolved_symbol: failed to find BTF for extern '<symbol>'", []), 'P')


def extraction(tool):
    with tempfile.TemporaryDirectory(prefix='wk-extract-') as tmp:
        tmp = Path(tmp)
        source = tmp/'source.c'
        source.write_text('''struct item { long value; }; long shared = 11;
__attribute__((noinline)) long leaf(struct item *p, long n) { return p->value + n + shared; }
extern long alias(struct item *, long) __attribute__((alias("leaf")));
long caller(struct item *p) { return alias(p, 7); }
long unrelated(long x) { return x * 2; }
long read_shared(void) { return shared; }
void write_shared(long n) { shared = n; }
''')
        subprocess.run(['clang-18','-g','-O1','-emit-llvm','-c',source,'-o',tmp/'source.bc'],check=True)
        subprocess.run([tool,'--input',tmp/'source.bc','--out',tmp/'units'],check=True,stdout=subprocess.DEVNULL)
        table = (tmp/'units/functions-0.tsv').read_text()
        assert 'caller\tleaf\t' in table, table
        for unit in (tmp/'units').glob('*.bc'):
            symbols = subprocess.check_output(['llvm-nm-18',unit],text=True)
            assert sum(' T ' in line for line in symbols.splitlines()) == 1, symbols
            assert unit.stat().st_size < 100000, unit.stat().st_size
        text = subprocess.check_output(['llvm-dis-18',tmp/'units/0.bc','-o','-'],text=True)
        assert 'i64 11' in text and 'noinline' in text
        assert '!DISubroutineType' in text and 'DW_TAG_pointer_type' in text
        # Standalone diagnostics retain original initialized data; actual
        # multi-function loads use the existing linker on one shared source.
        subprocess.run(['opt-18','-passes=verify',tmp/'units/0.bc','-disable-output'],check=True)
        extracted = []
        for start in (0, 2):
            for shard in (0, 1):
                data = subprocess.check_output([tool,'--input',tmp/'source.bc','--out',tmp/f'range-{start}-{shard}',
                    '--start',str(start),'--count','2','--shard',str(shard),'--shards','2'],text=True)
                extracted.extend(map(int,data.split()))
        # Also cover the final short range.
        for shard in (0,1):
            data = subprocess.check_output([tool,'--input',tmp/'source.bc','--out',tmp/f'range-4-{shard}',
                '--start','4','--count','2','--shard',str(shard),'--shards','2'],text=True)
            extracted.extend(map(int,data.split()))
        assert sorted(extracted) == [0,1,2,3,4], extracted
        for index, opcode in [(3,'load i64'),(4,'store i64')]:
            subprocess.run(['opt-18','-passes=default<O2>',tmp/'units'/f'{index}.bc','-o',tmp/f'optimized-{index}.bc'],check=True)
            text = subprocess.check_output(['llvm-dis-18',tmp/f'optimized-{index}.bc','-o','-'],text=True)
            assert opcode in text and '@shared' in text, text


def guest_controls(build, out):
    """Real admission/rejection controls; no program execution claim."""
    build = build.resolve(); out = out.resolve(); out.mkdir(parents=True, exist_ok=True)
    work = build/'controls'; work.mkdir(exist_ok=True)
    source = work/'controls.c'
    source.write_text('''struct wk_item { long value; };
__attribute__((noinline)) long wk_good(struct wk_item *p, long n) { return p ? p->value + n : 0; }
__attribute__((noinline)) long wk_bad(long address) { *(volatile long *)address = 1; return 0; }
extern long wk_missing_source(long);
__attribute__((noinline)) long wk_open(long n) { return wk_missing_source(n) + 1; }
__attribute__((noinline)) void wk_empty(void) { }
''')
    subprocess.run(['clang-18','-g','-O1','-emit-llvm','-c',source,'-o',work/'source.bc'],check=True)
    subprocess.run([build/'units','--input',work/'source.bc','--out',work/'units'],check=True,stdout=subprocess.DEVNULL)
    rows = {}
    for index, name in enumerate(['wk_good','wk_bad','wk_open','wk_empty']):
        folder = work/str(index); folder.mkdir(exist_ok=True)
        stage, text, obj = run.lower(build,work/'units'/f'{index}.bc',folder,out/'compile'/str(index))
        assert obj, (name,stage,text)
        run.packed(out/'objects'/f'{index}.o.gz',obj.read_bytes())
        run.packed(out/'units'/f'{index}.bc.gz',
                   run.final_lowered_unit(folder, run.stages(build, None, None)).read_bytes())
        rows[index] = dict(id=index,function=name,compiled=True,admitted=False,
                           verification='pending')
    inventory = list(csv.DictReader((work/'units/functions-0.tsv').open(),delimiter='\t'))
    indices = run.assemble_all(build,out,work/'source.bc',inventory,rows,4)
    assert sorted(indices) == [0,1,2,3], rows
    # Stock load succeeds for a static root using caller facts, with another
    # global subprogram admitted independently. Aggregate global counts cannot
    # establish independent admission of this named root.
    hidden = work/'hidden'; hidden.mkdir(exist_ok=True)
    (hidden/'source.c').write_text('''__attribute__((noinline)) long wk_control_global(long n) { return n + 1; }
__attribute__((noinline)) static long wk_hidden(long n) { return wk_control_global(n); }
long wk_hidden_anchor(long n) { return wk_hidden(n); }
''')
    subprocess.run(['clang-18','-g','-O1','-emit-llvm','-c',hidden/'source.c','-o',hidden/'source.bc'],check=True)
    subprocess.run([build/'driver','--input',hidden/'source.bc','--entry','wk_hidden',
        '--btf',run.CANONICAL/'vmlinux.btf','--out',hidden/'driver.bc'],check=True)
    subprocess.run(['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',hidden/'driver.bc','-o',hidden/'test.o'],check=True)
    run.packed(out/'load-objects/4.o.gz',(hidden/'test.o').read_bytes())
    pair = work/'pair'; pair.mkdir(exist_ok=True)
    (pair/'source.c').write_text('''__attribute__((noinline)) long wk_failing_callee(long n) { *(volatile long *)n = n; return n; }
__attribute__((noinline)) long wk_passing_caller(long n) { return wk_failing_callee(n) + 1; }
''')
    subprocess.run(['clang-18','-g','-O1','-emit-llvm','-c',pair/'source.c','-o',pair/'source.bc'],check=True)
    subprocess.run([build/'driver','--input',pair/'source.bc','--entry','wk_passing_caller',
        '--btf',run.CANONICAL/'vmlinux.btf','--out',pair/'driver.bc'],check=True)
    stage, text, obj = run.lower(build,pair/'driver.bc',pair,out/'compile/5')
    assert obj, (stage,text)
    run.packed(out/'load-objects/5.o.gz',obj.read_bytes())
    # LTO gives distinct IR names to identical C static function names. Keep
    # duplicate debug names while constructing this observed naming hazard.
    text = subprocess.check_output(['llvm-dis-18',pair/'source.bc','-o','-'],text=True)
    text = text.replace('@wk_failing_callee','@"wk_duplicate.1"').replace('@wk_passing_caller','@wk_duplicate')
    text = text.replace('name: "wk_failing_callee"','name: "wk_duplicate"').replace('name: "wk_passing_caller"','name: "wk_duplicate"')
    duplicate=work/'duplicate';duplicate.mkdir(exist_ok=True)
    (duplicate/'source.ll').write_text(text)
    subprocess.run(['llvm-as-18',duplicate/'source.ll','-o',duplicate/'source.bc'],check=True)
    subprocess.run([build/'driver','--input',duplicate/'source.bc','--entry','wk_duplicate',
        '--btf',run.CANONICAL/'vmlinux.btf','--out',duplicate/'driver.bc'],check=True)
    stage,text,obj=run.lower(build,duplicate/'driver.bc',duplicate,out/'compile/6')
    assert obj,(stage,text)
    run.packed(out/'load-objects/6.o.gz',obj.read_bytes())
    # A libc-named body must remain a real subprogram. The old zero scalar
    # input let SelectionDAG fold memcmp(..., 0) to an empty two-insn entry.
    builtin=work/'builtin';builtin.mkdir(exist_ok=True)
    (builtin/'source.c').write_text('''__attribute__((noinline)) int memcmp(const unsigned char *a, const unsigned char *b, unsigned long n) {
    return n && a && b ? *a - *b : 0;
}
''')
    subprocess.run(['clang-18','-g','-O1','-fno-builtin','-emit-llvm','-c',builtin/'source.c','-o',builtin/'source.bc'],check=True)
    subprocess.run([build/'driver','--input',builtin/'source.bc','--entry','memcmp',
        '--btf',run.CANONICAL/'vmlinux.btf','--out',builtin/'driver.bc'],check=True)
    text=subprocess.check_output(['llvm-dis-18',builtin/'driver.bc','-o','-'],text=True)
    assert 'load volatile i64' in text and 'nobuiltin' in text, text
    subprocess.run(['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',builtin/'driver.bc','-o',builtin/'test.o'],check=True)
    run.packed(out/'load-objects/7.o.gz',(builtin/'test.o').read_bytes())
    # Compiled native init sections are real bodies/data, not absent externs.
    # libbpf needs their ordinary BPF section placement to resolve calls/maps.
    sections=work/'sections';sections.mkdir(exist_ok=True)
    (sections/'source.c').write_text('''__attribute__((section(".init.data"))) long wk_init_state = 7;
__attribute__((noinline,section(".meminit.text"))) long wk_init_callee(long n) { return wk_init_state + n; }
__attribute__((noinline,cold,section(".init.text"))) long wk_init_root(long n) { return wk_init_callee(n) + 1; }
''')
    subprocess.run(['clang-18','-g','-O1','-emit-llvm','-c',sections/'source.c','-o',sections/'source.bc'],check=True)
    subprocess.run([build/'driver','--input',sections/'source.bc','--entry','wk_init_root',
        '--btf',run.CANONICAL/'vmlinux.btf','--out',sections/'driver.bc'],check=True)
    text=subprocess.check_output(['llvm-dis-18',sections/'driver.bc','-o','-'],text=True)
    assert 'section ".init.' not in text and 'section ".meminit.' not in text,text
    stage,text,obj=run.lower(build,sections/'driver.bc',sections,out/'compile/8')
    assert obj,(stage,text)
    run.packed(out/'load-objects/8.o.gz',obj.read_bytes())
    measured = run.guest(build,out,[0,1,2,3,4,5,6,7,8],999,4)
    assert measured[8]['rc'] == 0,measured[8]
    assert global_root_verified(measured[8]['verifier_log'],'wk_init_root'),measured[8]
    assert global_root_verified(measured[8]['verifier_log'],'wk_init_callee'),measured[8]
    assert measured[7]['load_instructions'] > 2, measured[7]
    assert global_root_verified(measured[7]['verifier_log'],'memcmp'), measured[7]
    collision=dict(id=7,function='wk_duplicate',compiled=True)
    apply_verdict(collision,{k:v for k,v in measured[6].items() if not k.endswith('_log')},measured[6]['verifier_log'],measured[6]['libbpf_log'])
    assert collision['admitted'] and collision['failed_subprogram']=='wk_duplicate.1',collision
    assert all(c['raw_function'].startswith('__wk_btf_') for c in collision['subprogram_verdicts']),collision
    run.packed(out/'duplicate-verdicts.json.gz',json.dumps(collision).encode())
    assert measured[0]['rc'] == 0 and measured[0]['global_functions'] > 1, measured[0]
    assert measured[1]['rc'] != 0 and ('invalid' in measured[1]['verifier_log'] or
                                     'cannot write' in measured[1]['verifier_log']), measured[1]
    assert measured[2]['rc'] != 0 and 'wk_missing_source' in measured[2]['libbpf_log'], measured[2]
    assert measured[3]['rc'] == 0 and measured[3]['global_functions'] > 1, measured[3]
    assert global_root_verified(measured[0]['verifier_log'],'wk_good'), measured[0]
    assert global_root_verified(measured[3]['verifier_log'],'wk_empty'), measured[3]
    assert measured[4]['rc'] == 0 and measured[4]['global_functions'] > 1, measured[4]
    verdict = dict(function='wk_hidden')
    apply_verdict(verdict, {k:v for k,v in measured[4].items() if not k.endswith('_log')},
        measured[4]['verifier_log'],measured[4]['libbpf_log'])
    assert not verdict['admitted'] and verdict['verification'] == 'not_global', verdict
    caller = dict(id=5,function='wk_passing_caller',compiled=True)
    apply_verdict(caller,{k:v for k,v in measured[5].items() if not k.endswith('_log')},
                  measured[5]['verifier_log'],measured[5]['libbpf_log'])
    assert measured[5]['rc'] != 0 and caller['admitted'], (caller,measured[5])
    assert caller['failed_subprogram'] == 'wk_failing_callee', caller
    callee = dict(id=6,function='wk_failing_callee',compiled=True,admitted=False)
    evidence = collect_evidence([caller,callee])
    assert not callee['admitted'] and callee['own_body_verdict'] == 'rejected', callee
    assert callee['verifier_class'] == 'pointer_provenance', callee
    graph = dict(wk_passing_caller=dict(callees='wk_failing_callee',indirect=0),
                 wk_failing_callee=dict(callees='',indirect=0))
    assert not complete_functions([caller,callee],graph)
    run.packed(out/'pair-verdicts.json.gz',json.dumps(dict(caller=caller,callee=callee,evidence=evidence)).encode())
    run.packed(out/'controls.json.gz',json.dumps(measured).encode())
    print('Canonical KVM controls: global admission, forbidden scalar-address write rejection, unresolved callee rejection, pure void retained, static root withheld, caller admitted despite failing real global callee, libc-named body retained with unknown scalar input, original init sections placed for libbpf; closure withheld.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(); parser.add_argument('--units',type=Path,required=True)
    parser.add_argument('--guest-build',type=Path); parser.add_argument('--out',type=Path)
    args = parser.parse_args(); extraction(args.units.resolve())
    if args.guest_build:
        if not args.out: parser.error('--out required with --guest-build')
        guest_controls(args.guest_build,args.out)
    unittest.main(argv=['test_batch.py'])
