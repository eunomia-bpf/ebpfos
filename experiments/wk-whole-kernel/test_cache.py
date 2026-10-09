"""Cache invalidation and reuse must preserve real compiler/stock evidence."""
import gzip
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from cache import Cache, content, key, verdict_key
import run


class Caching(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.cache = Cache(self.root/'cache',self.root/'run')
        self.cache.context = {'kernel':'fixed'}
        self.addCleanup(self.tmp.cleanup)
        self.addCleanup(self.cache.close)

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
        protocol=dict(verifier_log_level=2,section_layout='ordinary BPF sections')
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

    def test_no_complete_verdict_on_allocation_failure(self):
        payload={'json':b'{"rc":-12,"errno":12}', 'verifier':b'', 'libbpf':b'allocation failed'}
        self.cache.save_verdict('bad',payload,{'run':'old'})
        self.assertIsNone(self.cache.read('bad'))

    def test_sources_changed_during_compilation_are_not_cached(self):
        def invoke(argv,log,env,timeout,input_bytes):
            Path(log).write_bytes(gzip.compress(b'{"rc":0}\n'))
            return 0,''
        recipe={'kind':'build','headers':'old'}
        self.cache.command(recipe,[],self.root/'log.gz',{},invoke,validate=lambda:False)
        self.assertIsNone(self.cache.read(key(recipe)))


if __name__=='__main__':unittest.main()
