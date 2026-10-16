"""Cache invalidation and reuse must preserve real compiler/stock evidence."""
import gzip
import io
import json
from pathlib import Path
import tempfile
import tarfile
import shutil
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from concurrent.futures import ThreadPoolExecutor
from threading import Event

from cache import Cache, content, key, verdict_key, write_packed_records, write_records
import run


class Caching(unittest.TestCase):
    def setUp(self):
        publication=patch('evidence.publish')
        publication.start();self.addCleanup(publication.stop)
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.cache = Cache(self.root/'cache',self.root/'run')
        self.cache.context = {'kernel':'fixed'}
        self.addCleanup(self.tmp.cleanup)
        self.addCleanup(self.cache.close)

    def test_watcher_detects_linker_sources_outside_componentizer(self):
        tools = self.root/'tools/componentizer'; tools.mkdir(parents=True)
        ownership = self.root/'tools/ownership'; ownership.mkdir()
        (tools/'pass.cpp').write_bytes(b'compiler pass')
        files = [ownership/name for name in ('btf_model.cpp', 'btf_model.h')]
        files.append(tools/'field_authority_load.c')
        for path in files: path.write_bytes(b'original linker dependency')
        scripts = self.root/'scripts'; scripts.mkdir()
        assembly = self.root/'experiments/p-asm-files'; assembly.mkdir(parents=True)
        for name in ('prepare-batch.py', 'rebind-objects.cpp', 'image_input.py'):
            (assembly/name).write_bytes(b'fixed assembly preparation input')
        catalog=assembly/'canonical-catalog.csv';catalog.write_bytes(b'original linker dependency');files.append(catalog)
        with patch.object(run, 'ROOT', self.root), patch.object(run, 'TOOLS', tools), \
             patch.object(run, 'HERE', scripts), patch.object(run, 'digest', return_value='fixed canonical input'):
            original = run.source_key()
            for path in files:
                with self.subTest(path=path.name):
                    path.write_bytes(b'changed linker dependency')
                    self.assertNotEqual(run.source_key(), original)
                    path.write_bytes(b'original linker dependency')
                    self.assertEqual(run.source_key(), original)
            (ownership/'notes.md').write_bytes(b'unrelated prose')
            self.assertEqual(run.source_key(), original)

    def test_independent_unit_hashes_do_not_wait_for_another_file_read(self):
        first = self.root/'first-unit'; first.write_bytes(b'first actual input')
        second = self.root/'second-unit'; second.write_bytes(b'second actual input')
        started, independent = Event(), Event()
        read_bytes = Path.read_bytes
        def delayed(path):
            if path == first:
                started.set()
                if not independent.wait(1):
                    raise AssertionError('independent hash serialized behind the first file read')
            elif path == second:
                independent.set()
            return read_bytes(path)
        with patch.object(Path, 'read_bytes', delayed), ThreadPoolExecutor(max_workers=2) as pool:
            a = pool.submit(self.cache.file, first)
            self.assertTrue(started.wait(1))
            b = pool.submit(self.cache.file, second)
            self.assertEqual(a.result(timeout=2), content(b'first actual input'))
            self.assertEqual(b.result(timeout=2), content(b'second actual input'))
        with patch.object(Path, 'read_bytes', side_effect=AssertionError('cached hash read again')):
            self.assertEqual(self.cache.file(first), content(b'first actual input'))
            self.assertEqual(self.cache.file(second), content(b'second actual input'))

    def test_changed_pass_reuses_upstream_and_unchanged_downstream(self):
        source = self.root/'input'; source.write_bytes(b'body')
        calls = []
        def invoke(argv,log,env,timeout,input_bytes):
            calls.append(argv[0]); output=Path(argv[1]);output.write_bytes(source.read_bytes())
            Path(log).write_bytes(gzip.compress(b'{"rc":0}\nactual diagnostic'))
            return 0,'actual diagnostic'
        def stage(pass_hash):
            return self.cache.command(dict(kind='pass',input=content(source.read_bytes()),binary=pass_hash),
                ['opt',str(self.root/'output')],self.root/'log.gz',{'unit':self.root/'output'},invoke)
        stage('old');stage('old');stage('new');stage('new')
        self.assertEqual(calls,['opt','opt'])
        self.assertEqual(len(list((self.root/'cache/blobs').glob('*/*.gz'))),1)
        source.write_bytes(b'changed body');stage('new')
        self.assertEqual(len(calls),3)
        self.assertEqual((self.root/'output').read_bytes(),b'changed body')

    def test_lowering_image_and_loader_library_are_not_consumed_inputs(self):
        source = self.root/'input'; source.write_bytes(b'actual unit fixture')
        compiler = self.root/'opt'; compiler.write_bytes(b'actual compiler fixture')
        descriptor = self.root/'btf'; descriptor.write_bytes(b'actual descriptor fixture')
        output = self.root/'output'; calls = []
        def invoke(argv, log, *args):
            calls.append(1)
            output.write_bytes(source.read_bytes())
            log.write_bytes(gzip.compress(b'{"rc":0}\nactual lowering fixture log'))
            return 0, 'actual lowering fixture log'
        def lower():
            return run.cached_command('lower/types', [compiler, source, output],
                self.root/'log.gz', {'unit':source}, {'unit':output},
                {'EBPFOS_TYPE_BTF':str(descriptor)})
        self.cache.context.update(image='before', libbpf='before', btf='fixed', llvm='fixed')
        with patch.object(run, 'CACHE', self.cache), patch.object(run, 'invoke', invoke):
            lower()
            output.unlink()
            self.cache.context.update(image='after', libbpf='after')
            lower()
            self.assertEqual(len(calls), 1)
            self.assertEqual(output.read_bytes(), source.read_bytes())
            descriptor.write_bytes(b'changed consumed descriptor')
            lower()
            self.assertEqual(len(calls), 2)
            self.cache.context['llvm'] = 'changed shared LLVM'
            lower()
            self.assertEqual(len(calls), 3)
            compiler.write_bytes(b'changed reached compiler')
            lower()
            self.assertEqual(len(calls), 4)
            source.write_bytes(b'changed consumed unit')
            lower()
            self.assertEqual(len(calls), 5)

    def test_old_stage_receipt_migrates_before_cross_image_reuse(self):
        source = self.root/'input'; source.write_bytes(b'unit fixture')
        compiler = self.root/'opt'; compiler.write_bytes(b'compiler fixture')
        output = self.root/'output'; calls = []
        self.cache.context.update(image='current image', libbpf='current loader library')
        def invoke(argv, log, *args):
            calls.append(1); output.write_bytes(source.read_bytes())
            log.write_bytes(gzip.compress(b'{"rc":0}\nactual fixture output'))
            return 0, 'actual fixture output'
        command = self.cache.command
        def old_recipe(recipe, *args, **kwargs):
            return command(dict(recipe, context=self.cache.context), *args, **kwargs)
        def lower():
            return run.cached_command('lower/codegen', [compiler, source, output],
                self.root/'log.gz', {'unit':source}, {'object':output})
        with patch.object(run, 'CACHE', self.cache), patch.object(run, 'invoke', invoke):
            with patch.object(self.cache, 'command', old_recipe): lower()
            original_log = (self.root/'log.gz').read_bytes()
            lower()
            self.cache.context.update(image='next image', libbpf='next loader library')
            output.unlink(); lower()
        self.assertEqual(calls, [1])
        self.assertEqual(output.read_bytes(), source.read_bytes())
        self.assertEqual((self.root/'log.gz').read_bytes(), original_log)

    def test_link_source_and_driver_migrate_then_reuse_only_unconsumed_context(self):
        source = self.root/'input'; source.write_bytes(b'actual linked input fixture')
        compiler = self.root/'linker'; compiler.write_bytes(b'actual reached tool fixture')
        output = self.root/'output'
        command = self.cache.command
        for kind in ('link/source', 'link/driver'):
            with self.subTest(kind=kind):
                calls = []
                self.cache.context.update(image='current', libbpf='current', btf='fixed', llvm='fixed')
                def invoke(argv, log, *args):
                    calls.append(1); output.write_bytes(source.read_bytes())
                    log.write_bytes(gzip.compress(b'{"rc":0}\nactual link fixture log'))
                    return 0, 'actual link fixture log'
                def old_recipe(recipe, *args, **kwargs):
                    return command(dict(recipe, context=self.cache.context), *args, **kwargs)
                def link():
                    return run.cached_command(kind, [compiler, source, output],
                        self.root/'log.gz', {'unit':source}, {'unit':output})
                with patch.object(run, 'CACHE', self.cache), patch.object(run, 'invoke', invoke):
                    with patch.object(self.cache, 'command', old_recipe): link()
                    saved_log = (self.root/'log.gz').read_bytes()
                    link()
                    self.cache.context.update(image='changed', libbpf='changed')
                    output.unlink(); link()
                    self.assertEqual(calls, [1])
                    self.assertEqual(output.read_bytes(), source.read_bytes())
                    self.assertEqual((self.root/'log.gz').read_bytes(), saved_log)
                    self.cache.context['btf'] = 'changed consumed descriptor'; link()
                    self.assertEqual(len(calls), 2)

    def test_failed_and_killed_compilation_are_distinct(self):
        calls=[]
        def invoke(argv,log,env,timeout,input_bytes):
            calls.append(1);Path(log).write_bytes(gzip.compress(b'{"rc":-6}\nLLVM ERROR: actual error'))
            return argv[0],'LLVM ERROR: actual error'
        for rc,expected in [(-6,1),(-9,2),(124,2)]:
            with self.subTest(rc=rc):
                calls.clear()
                for _ in range(2):self.cache.command(dict(kind='failed',rc=rc),[rc],self.root/'log.gz',{},invoke)
                self.assertEqual(len(calls),expected)

    def test_empty_cached_output_reexecutes_its_producer_and_repairs_blob(self):
        output=self.root/'output';log=self.root/'log.gz';calls=[]
        recipe=dict(kind='pass',input='actual source')
        def invoke(*args):
            calls.append(1);output.write_bytes(b'actual compiled unit')
            log.write_bytes(gzip.compress(b'{"rc":0}\nactual compiler output'))
            return 0,'actual compiler output'
        self.cache.command(recipe,[],log,{'unit':output},invoke)
        blob=self.cache.path('blobs',content(output.read_bytes()),'.gz');blob.write_bytes(b'')
        output.unlink()
        self.cache.command(recipe,[],log,{'unit':output},invoke)
        self.assertEqual(calls,[1,1])
        self.assertEqual(output.read_bytes(),b'actual compiled unit')
        self.assertEqual(self.cache.read_blob(content(output.read_bytes())),output.read_bytes())
        self.assertEqual(self.cache.counts['invalid_cached_output'],1)
        evidence=self.root/'run/invalid-cache-outputs'/content(output.read_bytes())/'bytes.gz'
        self.assertEqual(gzip.decompress(evidence.read_bytes()),b'')
        self.cache.command(recipe,[],log,{'unit':output},invoke)
        self.assertEqual(calls,[1,1])

    def test_cached_executable_keeps_its_mode_including_legacy_clang_records(self):
        output=self.root/'driver';log=self.root/'log.gz'
        recipe=dict(kind='build/driver')
        def invoke(*args):
            output.write_text('#!/bin/sh\nprintf "cached driver\\n"\n');output.chmod(0o750)
            log.write_bytes(gzip.compress(b'{"rc":0}\nhost build'))
            return 0,'host build'
        self.cache.command(recipe,[],log,{'binary':output},invoke)
        output.unlink()
        self.cache.command(recipe,[],log,{'binary':output},invoke)
        self.assertEqual(output.stat().st_mode & 0o777,0o750)
        self.assertEqual(run.subprocess.check_output([output]),b'cached driver\n')
        record,payload=self.cache.read(key(recipe));record.pop('output_modes')
        self.cache.put(key(recipe),record,payload);output.unlink()
        self.cache.command(recipe,[],log,{'binary':output},invoke)
        self.assertEqual(output.stat().st_mode & 0o777,0o755)
        self.assertEqual(run.subprocess.check_output([output]),b'cached driver\n')

    def test_binding_reports_follow_preparation_and_cache_reuse(self):
        calls = []
        source_elf = self.root/'vmlinux'
        source_elf.write_bytes(b'source linker registrations')
        reports = {'static-bindings': b'{"bindings":[{"key":"source-key","complete":false}]}',
                   'field-bindings': b'{"unresolved_calls":[{"function":"source-caller"}]}',
                   'checked-requests': b'{"checked_status":true,"dispatch":[],"references":[{"symbol":"pollwake","prototype":17100}]}'}
        def invoke(argv, log, env, timeout, input_bytes):
            calls.append(argv)
            Path(argv[-1]).write_bytes(b'unchanged prepared IR')
            for name, variable in [('static-bindings', 'EBPFOS_STATIC_BINDINGS_OUT'),
                                   ('field-bindings', 'EBPFOS_FIELD_BINDINGS_OUT'),
                                   ('checked-requests', 'EBPFOS_CHECKED_REQUESTS_OUT')]:
                if variable in env: Path(env[variable]).write_bytes(reports[name])
            run.packed(log, b'{"rc":0}\nsource binding diagnostics')
            return 0, 'source binding diagnostics'
        with patch.object(run, 'CACHE', self.cache), patch.object(run, 'invoke', side_effect=invoke), \
             patch.object(run, 'environment', return_value={}), patch.object(run, 'CANONICAL', self.root):
            # The prior two-report recipe must miss when a fresh checked
            # request output is required, with identical compiler/IR inputs.
            old = self.root/'legacy'; old.mkdir()
            (old/'assembly.bc').write_bytes(b'source IR')
            (old/'bindings.so').write_bytes(b'same compiler')
            (old/'loop-counts.so').write_bytes(b'finite loop compiler')
            old_reports={name:old/(name+'.json') for name in reports if name!='checked-requests'}
            run.cached_command('image/bindings',
                ['opt-18', '-load-pass-plugin='+str(old/'bindings.so'),
                 '-load-pass-plugin='+str(old/'loop-counts.so'),
                 '-passes=ebpfos-static-call-lower,ebpfos-indirect-lower,ebpfos-finite-loop-calls,verify',
                 old/'assembly.bc', '-o', old/'bindings.bc'],
                old/'bindings.gz', {'unit': old/'assembly.bc','source_elf':source_elf},
                {'unit': old/'bindings.bc',**old_reports},
                {'EBPFOS_SOURCE_ELF':str(source_elf),
                 'EBPFOS_STATIC_BINDINGS_OUT':str(old_reports['static-bindings']),
                 'EBPFOS_FIELD_BINDINGS_OUT':str(old_reports['field-bindings'])})
            for number in range(2):
                build = self.root/f'build-{number}'; build.mkdir()
                (build/'assembly.bc').write_bytes(b'source IR')
                (build/'bindings.so').write_bytes(b'same compiler')
                (build/'loop-counts.so').write_bytes(b'finite loop compiler')
                result = self.root/f'result-{number}'
                prepared = run.prepare_call_bindings(build, result)
                self.assertEqual(prepared.read_bytes(), b'unchanged prepared IR')
                for name, expected in reports.items():
                    self.assertEqual(gzip.decompress((result/(name+'.json.gz')).read_bytes()), expected)
                    self.assertFalse((build/(name+'.json')).exists())
            source_elf.write_bytes(b'changed source linker registrations')
            run.prepare_call_bindings(build, self.root/'result-changed-registration')
            (build/'loop-counts.so').write_bytes(b'changed finite loop compiler')
            run.prepare_call_bindings(build, self.root/'result-changed-loop-compiler')
        self.assertEqual(len(calls), 4)
        self.assertEqual(self.cache.counts['image/bindings_executed'], 4)
        self.assertEqual(self.cache.counts['image/bindings_reused'], 1)

    def test_loaded_callee_body_prototype_storage_and_kernel_invalidate(self):
        original=b'ELF:entry;callee body;BTF prototype;storage'
        baseline=verdict_key(original,'image','btf','loader',{'level':2})
        for change in [b'ELF:entry;changed callee body;BTF prototype;storage',
                       b'ELF:entry;callee body;changed BTF prototype;storage',
                       b'ELF:entry;callee body;BTF prototype;changed storage']:
            self.assertNotEqual(baseline,verdict_key(change,'image','btf','loader',{'level':2}))
        self.assertNotEqual(baseline,verdict_key(original,'new image','btf','loader',{'level':2}))
        self.assertNotEqual(baseline,verdict_key(original,'image','btf','new loader',{'level':2}))

    def test_complete_rejected_load_reuses_named_caller_proof(self):
        build=self.root/'build';build.mkdir();(build/'loader').write_bytes(b'loader')
        result=self.root/'run';(result/'load-objects').mkdir(parents=True)
        obj=b'ELF including actual callee';(result/'load-objects/7.o.gz').write_bytes(gzip.compress(obj))
        self.cache.context={'image':'kernel','btf':'btf'}
        protocol=run.load_protocol(result)
        identity=verdict_key(obj,'kernel','btf',content(b'loader'),protocol)
        raw=("Validating __wk_btf_726f6f74() func#1...\n"
             "Func#1 ('__wk_btf_726f6f74') is safe for any args that match its prototype\n"
             "Validating __wk_btf_63616c6c6565() func#2...\n12: (79) r0 = *(u64 *)(r1 +0)\nR1 invalid mem access 'scalar'\n").encode()
        payload={'json':b'{"rc":-13,"errno":13,"stage":"load"}', 'verifier':raw,
                 'libbpf':b'BPF program load failed'}
        self.cache.save_verdict(identity,payload,dict(run='real-source',load_id=7))
        rows={7:dict(id=7,function='root',compiled=True,verification='ready',admitted=False)}
        with patch.object(run,'CACHE',self.cache),patch.object(run,'guest',side_effect=AssertionError('must reuse')):
            run.verify_all(build,result,[7],rows,1,128)
        self.assertTrue(rows[7]['admitted'])
        self.assertEqual(rows[7]['rc'],-13)
        self.assertTrue(rows[7]['verdict_cached'])
        self.assertTrue((result/'kvm/cached.tar.gz').exists())
        with tarfile.open(result/'kvm/cached.tar.gz') as archive:
            self.assertEqual({member.name:archive.extractfile(member).read() for member in archive},
                             {f'7.{kind}':data for kind,data in payload.items()})
        # A new compiler recipe and inventory ID do not change this ELF's load.
        self.cache.context['compiler_revision'] = 'changed compiler recipe'
        (result/'load-objects/701.o.gz').write_bytes(gzip.compress(obj))
        next_rows = {701:dict(id=701,function='root',compiled=True,verification='ready',admitted=False)}
        with patch.object(run,'CACHE',self.cache),patch.object(run,'guest',side_effect=AssertionError('unchanged object must reuse')):
            run.verify_all(build,result,[701],next_rows,1,128)
        self.assertTrue(next_rows[701]['admitted'])
        self.assertEqual(next_rows[701]['verdict_cache_origin']['load_id'],7)

    def test_packed_verdict_archive_preserves_empty_binary_and_saturated_logs(self):
        from zipfile import ZipFile, ZIP_STORED
        payload = {'json':b'{"rc":-28,"errno":28,"stage":"load"}',
                   'verifier':bytes(range(256)) * 32768 + b'\x00', 'libbpf':b''}
        self.cache.put('archive',dict(kind='verdict'),payload)
        record, saved, packed = self.cache.read_packed_record('archive')
        self.assertEqual(saved,payload)
        compressed = self.root/'packed.tar.gz'; original = self.root/'original.tar.gz'
        # A validated deflate member needs no second decode or compression.
        with patch.object(ZipFile,'read',side_effect=AssertionError('repeated decode')):
            write_packed_records(compressed,{17:packed})
        write_records(original,{17:payload})
        self.assertEqual(gzip.decompress(compressed.read_bytes()),gzip.decompress(original.read_bytes()))
        with tarfile.open(compressed) as archive:
            self.assertEqual({m.name:archive.extractfile(m).read() for m in archive},
                             {f'17.{kind}':data for kind,data in payload.items()})
        stored = io.BytesIO()
        with ZipFile(stored,'w',compression=ZIP_STORED) as archive:
            archive.writestr('record.json','{}')
            for name,data in payload.items():archive.writestr(name,data)
        write_packed_records(compressed,{17:stored.getvalue()})
        self.assertEqual(gzip.decompress(compressed.read_bytes()),gzip.decompress(original.read_bytes()))

    def test_no_complete_verdict_on_allocation_failure(self):
        payload={'json':b'{"rc":-12,"errno":12}', 'verifier':b'', 'libbpf':b'allocation failed'}
        self.cache.save_verdict('bad',payload,{'run':'old'})
        self.assertIsNone(self.cache.read('bad'))

    def test_saturated_log_reuses_limited_observation_without_inventing_verdict(self):
        raw=b'Validating root() func#1...\n'.ljust(8*1024*1024-1,b' ')
        payload={'json':b'{"rc":-28,"errno":28,"stage":"load"}',
                 'verifier':raw,'libbpf':b'verifier log buffer too small'}
        self.cache.save_verdict('limited',payload,{'run':'actual-source'})
        record,saved=self.cache.read('limited')
        self.assertEqual(record['measurement_limit'],'verifier log capacity (ENOSPC)')
        self.assertEqual(saved,payload)
        self.assertNotIn('admitted',record)
        payload['verifier']=b'short ENOSPC diagnostic'
        self.cache.save_verdict('resource',payload,{'run':'actual-source'})
        self.assertIsNone(self.cache.read('resource'))

    def test_reported_saturated_capacity_and_byte_count_control_reuse(self):
        measured=dict(rc=-28,errno=28,stage='load',verifier_log_capacity=128,
                      verifier_log_bytes=127,verifier_log_full=True)
        payload=dict(json=json.dumps(measured).encode(),verifier=b'x'*127,libbpf=b'log full')
        self.cache.save_verdict('reported-capacity',payload,{'run':'host control'})
        self.assertEqual(self.cache.read('reported-capacity')[1],payload)
        measured['verifier_log_bytes']=126;payload['json']=json.dumps(measured).encode()
        self.cache.save_verdict('wrong-byte-count',payload,{'run':'host control'})
        self.assertIsNone(self.cache.read('wrong-byte-count'))
        measured.update(verifier_log_bytes=127,verifier_log_full=False)
        payload['json']=json.dumps(measured).encode()
        self.cache.save_verdict('not-full',payload,{'run':'host control'})
        self.assertIsNone(self.cache.read('not-full'))

    def test_sources_changed_during_compilation_are_not_cached(self):
        def invoke(argv,log,env,timeout,input_bytes):
            Path(log).write_bytes(gzip.compress(b'{"rc":0}\n'))
            return 0,''
        recipe={'kind':'build','headers':'old'}
        self.cache.command(recipe,[],self.root/'log.gz',{},invoke,validate=lambda:False)
        self.assertIsNone(self.cache.read(key(recipe)))

    def test_missing_scratch_outputs_recompute_without_losing_raw_verdicts(self):
        blob=self.cache.blob(b'generated IR')
        for field in ('outputs','units'):
            self.cache.put(key(field),{field:{'unit':blob}})
        self.cache.put(key('raw'),{'kind':'verdict'},{'verifier':b'actual raw proof'})
        self.cache.path('blobs',blob,'.gz').unlink()
        self.assertIsNone(self.cache.read(key('outputs')))
        self.assertIsNone(self.cache.read(key('units')))
        self.assertEqual(self.cache.read(key('raw'))[1]['verifier'],b'actual raw proof')
        self.cache.close()
        shutil.rmtree(self.root/'cache/blobs')
        (self.root/'cache/blobs').symlink_to(self.root/'absent-host-scratch',target_is_directory=True)
        rebuilt=Cache(self.root/'cache',self.root/'new-run')
        self.addCleanup(rebuilt.close)
        self.assertEqual(rebuilt.read_blob(rebuilt.blob(b'new generated IR')),b'new generated IR')

    def test_missing_record_backing_recomputes_instead_of_failing_publication(self):
        self.cache.put(key('old'), {'kind':'verdict'}, {'verifier':b'raw'})
        self.cache.close()
        shutil.rmtree(self.root/'cache/records')
        (self.root/'cache/records').symlink_to(self.root/'missing-record-scratch', target_is_directory=True)
        rebuilt = Cache(self.root/'cache', self.root/'new-run')
        self.addCleanup(rebuilt.close)
        self.assertIsNone(rebuilt.read(key('old')))
        rebuilt.put(key('fresh'), {'kind':'verdict'}, {'verifier':b'measured again'})
        self.assertEqual(rebuilt.read(key('fresh'))[1]['verifier'], b'measured again')

    def test_missing_record_shard_is_a_miss_and_can_save_new_measurement(self):
        identity = key('missing-shard')
        shard = self.cache.path('records', identity, '.zip').parent
        shard.parent.mkdir(exist_ok=True)
        shard.symlink_to(self.root/'missing-shard', target_is_directory=True)
        self.assertIsNone(self.cache.read(identity))
        self.cache.put(identity, {'kind':'verdict'}, {'verifier':b'new real result'})
        self.assertEqual(self.cache.read(identity)[1]['verifier'],b'new real result')

    def test_resume_accounting_does_not_pin_retired_intermediates(self):
        import os
        from cache import ActivePins, collect
        obsolete=self.cache.blob(os.urandom(128*1024))
        needed=self.cache.blob(b'actual compiled body')
        self.cache.put(key('obsolete-stage'),dict(outputs={'unit':obsolete}))
        metrics=self.cache.snapshot()
        self.cache.close()
        resumed=Cache(self.root/'cache',self.root/'resumed')
        self.addCleanup(resumed.close)
        resumed.restore_accounting(metrics)
        self.assertEqual(resumed.blobs,set(metrics['blobs']))
        self.assertEqual(resumed.used,set(metrics['records']))
        self.assertEqual(resumed.read_blob(needed),b'actual compiled body')
        self.assertEqual(ActivePins(resumed.root).refresh(),{needed})
        result=collect(resumed.root,max_bytes=16384)
        self.assertTrue(result['bounded'])
        self.assertFalse(resumed.path('blobs',obsolete,'.gz').exists())
        self.assertIsNone(resumed.read(key('obsolete-stage')))
        self.assertEqual(resumed.read_blob(needed),b'actual compiled body')

    def test_completed_phase_preserves_links_and_reclaims_fresh_read_pins(self):
        import os
        from cache import ActivePins, collect
        old=self.cache.blob(os.urandom(128*1024))
        linked=self.cache.blob(b'actual next-phase input')
        raw=self.root/'linked-inputs';raw.mkdir()
        (raw/'unit.gz').symlink_to(self.cache.path('blobs',linked,'.gz'))
        old_journal=self.cache.pin_path
        self.cache.release_completed_phase()
        self.assertNotEqual(self.cache.pin_path,old_journal)
        self.assertFalse(old_journal.exists())
        self.assertFalse(ActivePins(self.cache.root).refresh())
        result=collect(self.cache.root,trees=[raw],max_bytes=16384)
        self.assertTrue(result['bounded'])
        self.assertFalse(self.cache.path('blobs',old,'.gz').exists())
        self.assertEqual(self.cache.read_blob(linked),b'actual next-phase input')
        self.assertEqual(ActivePins(self.cache.root).refresh(),{linked})
        self.assertEqual(gzip.decompress((raw/'unit.gz').read_bytes()),b'actual next-phase input')

    def test_under_bound_collection_preserves_reusable_records(self):
        self.cache.close(True)
        for name in ['zzz-old-diagnostic','aaa-baseline','bbb-replay']:
            cache=Cache(self.root/'cache',self.root/name)
            cache.put(key(name),{'kind':'observed-output'})
            cache.close(True)
        cache.prune()
        self.assertTrue(self.cache.path('records',key('zzz-old-diagnostic'),'.zip').exists())
        self.assertTrue(self.cache.path('records',key('aaa-baseline'),'.zip').exists())
        self.assertTrue(self.cache.path('records',key('bbb-replay'),'.zip').exists())

    def test_snapshot_restores_only_requested_plugin_change(self):
        from single_pass_benchmark import restore
        snapshot=self.root/'snapshot';(snapshot/'compiler').mkdir(parents=True)
        expected={'reader':b'reader','loop-counts.so':b'old loops','types.so':b'types'}
        for name,data in expected.items():
            (snapshot/'compiler'/(name+'.gz')).write_bytes(gzip.compress(data))
        recipe=[['optimize',['loop-counts'],'existing-recipe']]
        (snapshot/'identity.json.gz').write_bytes(gzip.compress(json.dumps(dict(
            compiler={name:content(data) for name,data in expected.items()},lowering_stages=recipe)).encode()))
        replacement=self.root/'replacement.so';replacement.write_bytes(b'new loops')
        build=self.root/'build';build.mkdir()
        self.assertEqual(restore(build,snapshot,{'loop-counts.so':replacement}),recipe)
        self.assertEqual((build/'reader').read_bytes(),expected['reader'])
        self.assertEqual((build/'types.so').read_bytes(),expected['types.so'])
        self.assertEqual((build/'loop-counts.so').read_bytes(),b'new loops')

    def test_snapshot_restores_derived_input_without_live_catalog_preparation(self):
        from single_pass_benchmark import restore_prepared
        snapshot=self.root/'snapshot';snapshot.mkdir()
        body=b'prepared original bodies plus frozen assembly-derived helpers'
        metadata=dict(sha256=self.cache.blob(body),context=self.cache.context)
        (snapshot/'prepared-image.json.gz').write_bytes(gzip.compress(json.dumps(metadata).encode()))
        report=gzip.compress(b'{"catalog_sha256":"baseline catalog"}')
        (snapshot/'assembly-inputs.json.gz').write_bytes(report)
        build=self.root/'build';result=self.root/'result';result.mkdir()
        with patch.object(run,'invoke',side_effect=AssertionError('live producer must not run')):
            prepared=restore_prepared(build,result,snapshot,self.cache)
        self.assertEqual(prepared.read_bytes(),body)
        self.assertEqual((result/'assembly-inputs.json.gz').read_bytes(),report)
        self.assertEqual(self.cache.counts['image/prepared_snapshot_reused'],1)
        self.assertIn(metadata['sha256'],self.cache.blobs)

    def test_snapshot_changed_canonical_context_does_not_use_old_derived_input(self):
        from single_pass_benchmark import restore_prepared
        snapshot=self.root/'snapshot';snapshot.mkdir()
        metadata=dict(sha256=self.cache.blob(b'old prepared input'),context={'kernel':'old'})
        (snapshot/'prepared-image.json.gz').write_bytes(gzip.compress(json.dumps(metadata).encode()))
        with self.assertRaisesRegex(RuntimeError,'canonical inputs changed'):
            restore_prepared(self.root/'build',self.root/'result',snapshot,self.cache)
        self.assertFalse((self.root/'build/prepared/linked.bc').exists())

    def test_snapshot_missing_derived_input_does_not_fall_back_to_live_catalog(self):
        from single_pass_benchmark import restore_prepared
        snapshot=self.root/'snapshot';snapshot.mkdir()
        metadata=dict(sha256='missing-output',context=self.cache.context)
        (snapshot/'prepared-image.json.gz').write_bytes(gzip.compress(json.dumps(metadata).encode()))
        with self.assertRaises(FileNotFoundError):
            restore_prepared(self.root/'build',self.root/'result',snapshot,self.cache)
        self.assertFalse((self.root/'build/prepared/linked.bc').exists())

    def test_single_pass_replay_is_not_a_production_delta_baseline(self):
        from report import previous_reports
        results=self.root/'results';history=results/'wk-history';history.mkdir(parents=True)
        for number,benchmark in [(1,False),(2,True)]:
            name=f'wk-20261009T00000{number}Z'
            summary=gzip.compress(json.dumps(dict(diagnostic=False,benchmark=benchmark,raw=name)).encode())
            folder=results/name;folder.mkdir();(folder/'summary.json.gz').write_bytes(summary)
            with tarfile.open(history/(name+'.tar.gz'),'w:gz') as archive:
                member=tarfile.TarInfo('summary.json.gz');member.size=len(summary)
                archive.addfile(member,io.BytesIO(summary))
        self.assertEqual([r['raw'] for r in previous_reports(results,'wk-20261009T000003Z')],
                         ['wk-20261009T000001Z'])

    def test_stalled_guest_retries_only_its_missing_records(self):
        calls=[]
        rows={index:dict(id=index,function=name,compiled=True,verification='ready',admitted=False)
              for index,name in [(0,'first'),(1,'second')]}
        def guest(build,result,indices,number,cpus):
            calls.append(tuple(indices))
            if number==1:raise run.GuestIncomplete('observed pre-Linux boot stall')
            return {index:dict(rc=0,errno=0,stage='load',libbpf_log='',verifier_log=
                f"Func#1 ('__wk_btf_{rows[index]['function'].encode().hex()}') is safe for any args that match its prototype\n")
                for index in indices}
        with patch.object(run,'CACHE',None),patch.object(run,'guest',side_effect=guest):
            run.verify_all(self.root,self.root,[0,1],rows,1,1)
        self.assertEqual(calls,[(0,),(1,),(1,)])
        self.assertTrue(all(row['admitted'] for row in rows.values()))

    def test_timing_keeps_canonical_report_after_concurrent_retention(self):
        from single_pass_benchmark import pending
        baseline=self.root/'results/baseline';baseline.mkdir(parents=True)
        measured=self.root/'results/replay';measured.mkdir()
        (baseline/'identity.json.gz').write_bytes(gzip.compress(json.dumps(dict(
            compiler={'loop-counts.so':'old'},input={'linked-ir.bc':'ir','vmlinux.btf':'btf','image.bzImage':'image'})).encode()))
        (baseline/'STATUS.md.gz').write_bytes(gzip.compress(b'canonical counts\n'))
        (measured/'STATUS.md.gz').write_bytes(gzip.compress(b'replay counts\n'))
        replacement=self.root/'replacement.so';replacement.write_bytes(b'changed rule')
        marker=self.root/'.build/wk-whole-kernel/single-pass-benchmark.json'
        marker.parent.mkdir(parents=True);marker.write_text(json.dumps(dict(plugin='loop-counts.so',replacement=str(replacement))))
        def replay(args):
            shutil.rmtree(baseline)
            latest=self.root/'experiments/wk-whole-kernel/STATUS.md'
            latest.parent.mkdir(parents=True)
            latest.write_text('canonical counts\n\nNamed losses: 393 map-ownership stops; '
                              'verified replacement image queued.\n')
            run.CACHE=SimpleNamespace(run=measured)
            (measured/'cache-metrics.json.gz').write_bytes(gzip.compress(json.dumps(dict(operations={})).encode()))
            (measured/'summary.json.gz').write_bytes(gzip.compress(json.dumps(dict(
                delta={'compiled':0,'admitted':-1,'closure_complete':0})).encode()))
        def refresh(args, runner):
            self.assertTrue(marker.with_suffix('.running.done.json').exists())
            self.assertTrue((measured/'single-pass-timing.json.gz').exists())
            publish.assert_called_once_with(measured/'canonical-publication')
            self.assertIs(runner.CACHE.run, measured)
        with patch.object(run,'ROOT',self.root),patch.object(run,'HERE',self.root), \
             patch.object(run,'CACHE',SimpleNamespace(run=baseline)), \
             patch.object(run,'run_once',side_effect=replay),patch.object(run,'publish_status') as publish, \
             patch('kernel_transition.refresh',side_effect=refresh) as refreshed:
            pending(SimpleNamespace(limit=0))
        publish.assert_called_once_with(measured/'canonical-publication')
        refreshed.assert_called_once()
        self.assertFalse(baseline.exists())
        self.assertEqual(gzip.decompress((measured/'STATUS.md.gz').read_bytes()),b'replay counts\n')
        self.assertIn(b'canonical counts',gzip.decompress((measured/'canonical-publication/STATUS.md.gz').read_bytes()))
        self.assertIn(b'Named losses: 393 map-ownership stops; verified replacement image queued.',
                      gzip.decompress((measured/'canonical-publication/STATUS.md.gz').read_bytes()))

    def test_cli_benchmark_uses_live_main_cache_instead_of_second_import(self):
        from single_pass_benchmark import pending
        baseline=self.root/'results/baseline';baseline.mkdir(parents=True)
        measured=self.root/'results/replay';measured.mkdir()
        (baseline/'identity.json.gz').write_bytes(gzip.compress(json.dumps(dict(
            compiler={'loop-counts.so':'old'},input={'linked-ir.bc':'ir'})).encode()))
        (baseline/'STATUS.md.gz').write_bytes(gzip.compress(b'canonical counts\n'))
        replacement=self.root/'replacement.so';replacement.write_bytes(b'changed rule')
        marker=self.root/'.build/wk-whole-kernel/single-pass-benchmark.json'
        marker.parent.mkdir(parents=True);marker.write_text(json.dumps(dict(plugin='loop-counts.so',replacement=str(replacement))))
        entry=SimpleNamespace(__file__=run.__file__,ROOT=self.root,CACHE=SimpleNamespace(run=baseline),
            digest=run.digest,packed=run.packed)
        def replay(args):
            entry.CACHE=SimpleNamespace(run=measured)
            (measured/'cache-metrics.json.gz').write_bytes(gzip.compress(json.dumps(dict(operations={})).encode()))
            (measured/'summary.json.gz').write_bytes(gzip.compress(json.dumps(dict(
                delta={'compiled':0,'admitted':0,'closure_complete':0})).encode()))
        entry.run_once=replay
        with patch.object(run,'CACHE',None),patch.dict(sys.modules,{'__main__':entry}), \
             patch.object(entry,'publish_status',create=True) as publish:
            # This is the one-argument call in an already-running CLI watcher.
            pending(SimpleNamespace(limit=0))
        publish.assert_called_once_with(measured/'canonical-publication')
        self.assertTrue((measured/'single-pass-timing.json.gz').exists())
        self.assertFalse(marker.exists())

    def test_completed_cli_hands_snapshot_to_fresh_runner_and_recovers_its_state(self):
        from single_pass_benchmark import pending
        baseline=self.root/'results/baseline';baseline.mkdir(parents=True)
        measured=self.root/'results/replay';measured.mkdir()
        (baseline/'identity.json.gz').write_bytes(gzip.compress(json.dumps(dict(
            compiler={'loop-counts.so':'old'},input={'linked-ir.bc':'ir'})).encode()))
        (baseline/'STATUS.md.gz').write_bytes(gzip.compress(b'canonical counts\n'))
        replacement=self.root/'replacement.so';replacement.write_bytes(b'changed rule')
        marker=self.root/'.build/wk-whole-kernel/single-pass-benchmark.json'
        marker.parent.mkdir(parents=True);marker.write_text(json.dumps(dict(plugin='loop-counts.so',replacement=str(replacement))))
        original=SimpleNamespace(__name__='__main__',CACHE=SimpleNamespace(run=baseline))
        fresh=SimpleNamespace(__name__='run',ROOT=self.root,CACHE=None,digest=run.digest,
                              packed=run.packed,publish_status=lambda *_:None)
        def replay(args):
            self.assertIs(fresh.CACHE,original.CACHE)
            fresh.CACHE=SimpleNamespace(run=measured)
            (measured/'cache-metrics.json.gz').write_bytes(gzip.compress(json.dumps(dict(operations={})).encode()))
            (measured/'summary.json.gz').write_bytes(gzip.compress(json.dumps(dict(
                delta={'compiled':0,'admitted':0,'closure_complete':0})).encode()))
        fresh.run_once=replay
        import single_pass_benchmark as benchmark
        with patch.object(benchmark.importlib,'import_module',return_value=fresh), \
             patch.object(benchmark.importlib,'reload',return_value=fresh):
            pending(SimpleNamespace(limit=0),original)
        self.assertIs(original.CACHE,fresh.CACHE)
        self.assertEqual(original.CACHE.run,measured)
        self.assertTrue((measured/'single-pass-timing.json.gz').exists())

    def test_cli_reload_refreshes_cache_policy_before_new_runner(self):
        import importlib
        import single_pass_benchmark as benchmark
        directory=self.root/'policy';directory.mkdir()
        fixture=directory/'cache.py'
        fixture.write_text('class Cache: pass\n')
        current_source=Path(__file__).with_name('cache.py').read_text()
        original=SimpleNamespace(__name__='__main__',CACHE=object())
        fresh=SimpleNamespace(__name__='run',ROOT=self.root,CACHE=None)
        real_reload=importlib.reload
        with patch.dict(sys.modules), patch.object(sys,'path',[str(directory),*sys.path]):
            sys.modules.pop('cache',None)
            stale=importlib.import_module('cache').Cache
            fixture.write_text(current_source)
            def refresh(module):
                if module.__name__=='cache':return real_reload(module)
                self.assertEqual(module.__name__,'run')
                return fresh
            with patch.object(benchmark.importlib,'reload',side_effect=refresh):
                benchmark.pending(SimpleNamespace(limit=1),original)
            updated=importlib.import_module('cache').Cache
            self.assertIsNot(updated,stale)
            policy=updated(self.root/'fresh-cache',self.root/'fresh-run')
            try:
                payload={'json':json.dumps(dict(rc=1,errno=28,stage='load')).encode(),
                         'verifier':b'x'*(8*1024*1024-1),'libbpf':b''}
                policy.save_verdict('saturated',payload,{'run':'host fixture'})
                record,saved=policy.read('saturated')
                self.assertEqual(record['measurement_limit'],'verifier log capacity (ENOSPC)')
                self.assertEqual(saved,payload)
            finally:policy.close(False)
        self.assertIs(original.CACHE,fresh.CACHE)

    def test_timing_fits_existing_full_page_without_dropping_causes(self):
        from single_pass_benchmark import timed_status
        lines=['# Whole-image batch','', 'compiled / own-body admitted / closure-complete', '',
               'Initial compile-cache population: actual baseline duration', '',
               '| Normalized cause | Functions | Owner |', '|---|---:|---|']
        lines.extend(f'| cause {n} | {100-n} | U |' for n in range(20))
        lines.extend(['', 'Missing callees: real callee ranking', '', 'Full raw evidence remains linked'])
        lines.extend(['']*(39-len(lines)))
        lines.append('Rerun command. Single-pass loop-rule timing queued after initial cache population.')
        lines[-1]+=' Single-plugin replay is queued.'
        status='\n'.join(lines)+'\n'
        data=dict(plugin='loop-counts.so',elapsed_seconds=180,operations={},
                  delta={'compiled':0,'admitted':0,'closure_complete':0})
        updated=timed_status(status,data)
        self.assertEqual(len(updated.splitlines()),40)
        self.assertIn('3.00 minutes',updated)
        self.assertNotIn('queued',updated)
        for line in lines[6:28]:self.assertIn(line,updated)
        self.assertIn('Missing callees: real callee ranking',updated)

    def test_interrupted_replay_retains_partial_timing_and_fails_its_marker(self):
        from single_pass_benchmark import pending
        baseline=self.root/'results/baseline';baseline.mkdir(parents=True)
        measured=self.root/'results/interrupted';measured.mkdir()
        (baseline/'identity.json.gz').write_bytes(gzip.compress(json.dumps(dict(
            compiler={'loop-counts.so':'old'},input={'linked-ir.bc':'ir'})).encode()))
        (baseline/'STATUS.md.gz').write_bytes(gzip.compress(b'canonical counts\n'))
        replacement=self.root/'replacement.so';replacement.write_bytes(b'changed rule')
        marker=self.root/'.build/wk-whole-kernel/single-pass-benchmark.json'
        marker.parent.mkdir(parents=True);marker.write_text(json.dumps(dict(plugin='loop-counts.so',replacement=str(replacement))))
        def replay(args):
            run.CACHE=SimpleNamespace(run=measured)
            raise RuntimeError('observed damaged output')
        with patch.object(run,'ROOT',self.root),patch.object(run,'CACHE',SimpleNamespace(run=baseline)), \
             patch.object(run,'run_once',side_effect=replay),patch.object(run,'publish_status') as publish:
            with self.assertRaisesRegex(RuntimeError,'observed damaged output'):pending(SimpleNamespace(limit=0))
        saved=json.loads(gzip.decompress((measured/'single-pass-interrupted.json.gz').read_bytes()))
        self.assertFalse(saved['complete'])
        self.assertEqual(saved['failure']['message'],'observed damaged output')
        self.assertFalse(marker.exists())
        self.assertFalse(marker.with_suffix('.running.json').exists())
        self.assertTrue(marker.with_suffix('.running.failed.json').exists())
        publish.assert_not_called()

    def test_condensed_cache_paragraph_keeps_timing_on_one_page(self):
        from single_pass_benchmark import timed_status
        status=('# Whole-image batch\n\nInitial cache population: recorded duration.\n\n'
                '| Normalized cause | Functions | Owner |\n|---|---:|---|\n'
                '| dependency not compiled | 9 | SC |\n')
        data=dict(plugin='loop-counts.so',elapsed_seconds=180,operations={},
                  delta={'compiled':0,'admitted':0,'closure_complete':0})
        updated=timed_status(status,data)
        self.assertEqual(len(updated.splitlines()),len(status.splitlines()))
        self.assertIn('recorded duration. Single-pass',updated)

    def test_new_replay_replaces_inherited_timing_without_removing_canonical_evidence(self):
        from single_pass_benchmark import timed_status, timing_line
        old=dict(plugin='old.so',elapsed_seconds=240,operations={'stock_load_executed':17},
                 delta={'compiled':0,'admitted':2,'closure_complete':1})
        new=dict(plugin='new.so',elapsed_seconds=180,operations={'stock_load_executed':9},
                 delta={'compiled':0,'admitted':1,'closure_complete':0})
        status=('# Whole-image batch\n\ncompiled / own-body admitted / closure-complete\n\n'
                'Content-addressed rerun: canonical measurements. '+timing_line(old)+' Other saved evidence.\n\n'
                '| Normalized cause | Functions | Owner |\n|---|---:|---|\n'
                '| dependency not compiled | 9 | SC |\n')
        updated=timed_status(status,new)
        self.assertNotIn(timing_line(old),updated)
        self.assertEqual(updated.count('Single-pass whole-image replay'),1)
        self.assertEqual(updated.count(timing_line(new)),1)
        self.assertIn('canonical measurements. Other saved evidence.',updated)
        self.assertIn('| dependency not compiled | 9 | SC |',updated)
        self.assertEqual(len(updated.splitlines()),len(status.splitlines()))
        self.assertEqual(timed_status(updated,new),updated)

    def test_replay_phase_timing_preserves_results_and_restores_after_failure(self):
        from single_pass_benchmark import measured_phases
        def compile_units(value):return value
        def prepare_loads():raise RuntimeError('actual preparation failure')
        runner=SimpleNamespace(compile_all=compile_units,assemble_all=prepare_loads)
        with patch('single_pass_benchmark.time.monotonic',side_effect=[10,13,20,25]):
            with self.assertRaisesRegex(RuntimeError,'actual preparation failure'):
                with measured_phases(runner) as phases:
                    self.assertEqual(runner.compile_all('compiled result'),'compiled result')
                    runner.assemble_all()
        self.assertEqual(phases,dict(compilation=3,load_preparation=5))
        self.assertIs(runner.compile_all,compile_units)
        self.assertIs(runner.assemble_all,prepare_loads)

    def test_timing_compacts_soft_wrapped_prose_without_changing_tables(self):
        from single_pass_benchmark import timed_status
        status=('# Whole-image batch\n\nCanonical counts and\nunchanged real bodies.\n\n'
                'Initial compile-cache population: actual duration\nwith complete raw evidence.\n\n'
                '| Normalized cause | Functions | Owner |\n|---|---:|---|\n'
                '| dependency not compiled | 9 | SC |\n'
                '| inline assembly: typed storage | 3 | U |\n'
                '| codegen: unimplemented opcode | 2 | U |\n\n'
                'Named blockers and\nlinked evidence remain.\n')
        data=dict(plugin='loop-counts.so',elapsed_seconds=180,operations={},
                  delta={'compiled':0,'admitted':0,'closure_complete':0})
        updated=timed_status(status,data)
        self.assertIn('Canonical counts and unchanged real bodies.',updated)
        self.assertIn('Named blockers and linked evidence remain.',updated)
        self.assertIn('actual duration with complete raw evidence. Single-pass',updated)
        self.assertIn('3.00 minutes',updated)
        self.assertEqual([line for line in status.splitlines() if line.startswith('|')],
                         [line for line in updated.splitlines() if line.startswith('|')])


if __name__=='__main__':unittest.main()
