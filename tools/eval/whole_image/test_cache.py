"""Cache invalidation and reuse must preserve real compiler/stock evidence."""
import gzip
import json
from contextlib import ExitStack
from types import SimpleNamespace
from pathlib import Path
import tempfile
import sys
import unittest
from unittest.mock import patch

from cache import Cache, content, key, verdict_key
import run
from tools.common import run_logged


_COMMAND_PRODUCER = (
    "import sys; from pathlib import Path; "
    "Path(sys.argv[1]).write_bytes(sys.stdin.buffer.read()); "
    "sys.stdout.write(sys.argv[2])")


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



    def test_fresh_image_environment_uses_its_resolved_feature_capture(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            native = root/'capture/native.vmlinux'
            native.parent.mkdir()
            native.touch()
            features = native.parent/'feature-bits.tsv'
            features.write_text('7 1\n')
            build = root/'native-image'
            build.mkdir()
            (build/'vmlinux').symlink_to(native)
            inherited = dict(EBPFOS_TYPE_BTF='foreign-btf',
                             EBPFOS_ASM_FILES_FEATURES='foreign-features',
                             EBPFOS_STATIC_CALL_BTF='foreign-static-call',
                             P_X86_TABLE='foreign-table')
            with patch.object(run, 'KERNEL_BUILD', build), patch.object(run, 'NATIVE_SET', None), \
                 patch.dict(run.os.environ, inherited):
                env = run.environment()
            self.assertEqual(env['EBPFOS_TYPE_BTF'], str(build/'vmlinux'))
            self.assertEqual(env['EBPFOS_ASM_FILES_FEATURES'], str(native.parent/'feature-bits.tsv'))
            self.assertFalse('EBPFOS_STATIC_CALL_BTF' in env)
            self.assertFalse('P_X86_TABLE' in env)
            def context(hubs=False):
                with ExitStack() as stack:
                    for name, value in [('ROOT', Path(tempfile.mkdtemp(dir=root))), ('CANONICAL', root/'canonical'),
                                        ('KERNEL_BUILD', build), ('NATIVE_SET', None),
                                        ('NATIVE_PREPARATION_SET', None), ('PREPARATION_LINKER_MAP', None),
                                        ('CACHE', None), ('FROZEN_STAGES', None)]:
                        stack.enter_context(patch.object(run, name, value))
                    for name in ('configure_image', 'require_preparation_inputs'):
                        stack.enter_context(patch.object(run, name))
                    stack.enter_context(patch.object(run, 'source_key', return_value='source'))
                    stack.enter_context(patch.object(run.subprocess, 'check_output', return_value='/llvm'))
                    real_digest = run.digest
                    stack.enter_context(patch.object(run, 'digest', side_effect=lambda p:
                        real_digest(p) if Path(p).name in ('feature-bits.tsv', 'p-source-table.tsv') else 'other'))
                    cache = stack.enter_context(patch('cache.Cache')).return_value
                    stack.enter_context(patch.object(run, 'build_all', side_effect=RuntimeError('context ready')))
                    if hubs:
                        import hub_checks
                        stack.enter_context(patch.object(hub_checks, 'snapshot', return_value=SimpleNamespace(runner=Path(run.__file__))))
                        stack.enter_context(patch.object(hub_checks, 'read', return_value={'kernel_build': build}))
                        stack.enter_context(patch.object(hub_checks, 'configure_scope_inputs'))
                        stack.enter_context(patch.object(hub_checks, 'build_all', side_effect=RuntimeError('context ready')))
                    with self.assertRaisesRegex(RuntimeError, 'context ready'):
                        if hubs: hub_checks.scoped('source', root, root, build, build)
                        else: run.run_once(SimpleNamespace(limit=1, jobs=1))
                    return cache.context
            canonical = root/'canonical'
            canonical.mkdir()
            (canonical/'feature-bits.tsv').write_text('7 0\n')
            (canonical/'p-source-table.tsv').write_text('unused historical table\n')
            first = context()
            self.assertEqual(first['features'], run.digest(features))
            self.assertIsNone(first['source_table'])
            hub = context(hubs=True)
            for name in ('features', 'source_table'):
                self.assertEqual(hub[name], first[name])
            features.write_text('7 0\n')
            self.assertNotEqual(first['features'], context()['features'])
            (canonical/'p-source-table.tsv').unlink()
            (canonical/'feature-bits.tsv').unlink()
            features.unlink()
            with patch.object(run, 'KERNEL_BUILD', build), patch.object(run, 'NATIVE_SET', None), \
                 patch.dict(run.os.environ, inherited):
                env = run.environment()
            self.assertFalse('EBPFOS_ASM_FILES_FEATURES' in env)
            self.assertIsNone(context()['features'])
            self.assertIsNone(context(hubs=True)['features'])

    def test_historical_environment_keeps_its_canonical_inputs(self):
        with patch.object(run, 'KERNEL_BUILD', None), patch.object(run, 'NATIVE_SET', None):
            env = run.environment()
        self.assertEqual(env['EBPFOS_TYPE_BTF'], str(run.CANONICAL/'vmlinux.btf'))
        self.assertEqual(env['EBPFOS_STATIC_CALL_BTF'], str(run.CANONICAL/'vmlinux.btf'))
        self.assertEqual(env['EBPFOS_ASM_FILES_FEATURES'], str(run.CANONICAL/'feature-bits.tsv'))
        self.assertEqual(env['P_X86_TABLE'], str(run.CANONICAL/'p-source-table.tsv'))

    def test_changed_pass_reuses_upstream_and_unchanged_downstream(self):
        source = self.root/'input'; source.write_bytes(b'body')
        calls = []
        def invoke(argv,log,env,timeout,input_bytes):
            calls.append('opt')
            result = run_logged(argv, log, status_key='rc', text=True, input=source.read_text())
            return result.returncode, result.stdout
        def stage(pass_hash):
            return self.cache.command(dict(kind='pass',input=content(source.read_bytes()),binary=pass_hash),
                [sys.executable,'-c',_COMMAND_PRODUCER,str(self.root/'output'),'actual diagnostic'],self.root/'log.gz',{'unit':self.root/'output'},invoke)
        stage('old');stage('old');stage('new');stage('new')
        self.assertEqual(calls,['opt','opt'])
        self.assertEqual(len(list((self.root/'cache/blobs').glob('*/*.gz'))),1)
        source.write_bytes(b'changed body');stage('new')
        self.assertEqual(len(calls),3)
        self.assertEqual((self.root/'output').read_bytes(),b'changed body')
        with patch.dict('os.environ', {'EBPFOS_WK_CACHE_POLICY': 'read-only'}):
            reader = Cache(self.cache.root, self.root/'reader')
        self.addCleanup(reader.close)
        with patch.object(self, 'cache', reader):
            (self.root/'output').unlink()
            stage('new')
            self.assertEqual(len(calls),3)
            self.assertEqual((self.root/'output').read_bytes(),b'changed body')
            stage('uncached');stage('uncached')
            self.assertEqual(len(calls),5)
            self.assertEqual((self.root/'output').read_bytes(),b'changed body')
        stage('uncached')
        self.assertEqual(len(calls),6)





    def test_empty_cached_output_reexecutes_its_producer_and_repairs_blob(self):
        output=self.root/'output';log=self.root/'log.gz';calls=[]
        recipe=dict(kind='pass',input='actual source')
        def invoke(*args):
            calls.append(1)
            result = run_logged([sys.executable,'-c',_COMMAND_PRODUCER,str(output),'actual compiler output'],
                                log, status_key='rc', input=b'actual compiled unit',
                                stdout_log=self.root/'producer.stdout', stderr_log=self.root/'producer.stderr')
            return result.returncode, result.stdout.decode()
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
        # Old command records can retain a raw diagnostic rather than a JSON
        # status line. Reuse the real saved command result without rerunning.
        record, payload = self.cache.read(key(recipe))
        legacy = b'old compiler diagnostic without a status line\n'
        payload['log.gz'] = gzip.compress(legacy)
        self.cache.put(key(recipe), record, payload)
        rc, diagnostic = self.cache.command(recipe,[],log,{'unit':output},invoke)
        self.assertEqual((rc, diagnostic), (0, legacy.decode()))
        self.assertEqual(calls,[1,1])
        header, body = gzip.decompress(log.read_bytes()).split(b'\n', 1)
        self.assertEqual(json.loads(header)['rc'], 0)
        self.assertEqual(body, legacy)
        # Malformed old prefix logs must not turn a successfully compiled
        # function into a controller exception while recording its outcome.
        from compile_results import CompileResults
        result = object.__new__(CompileResults)
        result.stages = [('pass', [], '')]
        result.cache = self.cache
        self.assertFalse(result.save(dict(compiled=True), b'object', b'unit',
            {'pass.gz':gzip.compress(b''), 'codegen.gz':log.read_bytes()}))
        self.assertEqual(self.cache.counts['function_result_log_invalid_executed'], 1)



    def test_loaded_callee_body_prototype_storage_and_kernel_invalidate(self):
        original=b'ELF:entry;callee body;BTF prototype;storage'
        baseline=verdict_key(original,'image','btf','loader',{'level':2})
        for change in [b'ELF:entry;changed callee body;BTF prototype;storage',
                       b'ELF:entry;callee body;changed BTF prototype;storage',
                       b'ELF:entry;callee body;BTF prototype;changed storage']:
            self.assertNotEqual(baseline,verdict_key(change,'image','btf','loader',{'level':2}))
        self.assertNotEqual(baseline,verdict_key(original,'new image','btf','loader',{'level':2}))
        self.assertNotEqual(baseline,verdict_key(original,'image','btf','new loader',{'level':2}))






    def test_sources_changed_during_compilation_are_not_cached(self):
        def invoke(argv,log,env,timeout,input_bytes):
            Path(log).write_bytes(gzip.compress(b'{"rc":0}\n'))
            return 0,''
        recipe={'kind':'build','headers':'old'}
        self.cache.command(recipe,[],self.root/'log.gz',{},invoke,validate=lambda:False)
        self.assertIsNone(self.cache.read(key(recipe)))
