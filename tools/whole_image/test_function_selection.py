import unittest
from unittest.mock import patch
import tempfile
import gzip,json,hashlib
from types import SimpleNamespace
from tools.whole_image.function_selection import select, extraction_ranges, restore_prepared
from tools.whole_image.rebuild_snapshot import rewrite
from pathlib import Path

class Selection(unittest.TestCase):
    def test_killed_reader_resumes_only_the_exact_compiler_recipe_and_image(self):
        with tempfile.TemporaryDirectory()as directory:
            root=Path(directory);prior=root/'results/wk-before';prior.mkdir(parents=True)
            original=root/'.build/wk-whole-kernel/before/prepared/linked.bc';original.parent.mkdir(parents=True);original.write_bytes(b'generated input')
            build=root/'next';build.mkdir();(build/'pass.so').write_bytes(b'frozen compiler')
            digest=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
            metadata=dict(context=dict(image='old',native_set='frozen'),sha256=digest(original))
            identity=dict(compiler={'pass.so':digest(build/'pass.so')},lowering_stages=[['pass',['pass'],'verify']])
            for name,value in [('prepared-image.json.gz',metadata),('identity.json.gz',identity)]:
                (prior/name).write_bytes(gzip.compress(json.dumps(value).encode()))
            raw=root/'raw';raw.mkdir();cache=SimpleNamespace(context=dict(metadata['context']))
            runner=SimpleNamespace(ROOT=root,CACHE=cache,digest=digest,stages=lambda *_:[('pass',['pass'],'verify')],packed=lambda p,d:p.write_bytes(gzip.compress(d)))
            cache.context=dict(image='new')
            with self.assertRaisesRegex(ValueError,'context'):restore_prepared(runner,build,raw,prior)
            cache.context=dict(metadata['context']);(build/'pass.so').write_bytes(b'changed compiler')
            with self.assertRaisesRegex(ValueError,'compiler'):restore_prepared(runner,build,raw,prior)
            (build/'pass.so').write_bytes(b'frozen compiler')
            target=restore_prepared(runner,build,raw,prior)
            self.assertTrue(target.is_symlink());self.assertEqual(target.resolve(),original)
    def test_historical_image_borrows_explicit_library_and_existing_sdk(self):
        from tools.whole_image.link_entries import runtime_inputs
        with tempfile.TemporaryDirectory()as directory:
            root=Path(directory);image=root/'historical/image';image.mkdir(parents=True)
            with patch('tools.whole_image.link_entries.ROOT',root),patch.dict('os.environ',{'EBPFOS_LIBBPF_ARCHIVE':str(root/'common.a')}):
                values=runtime_inputs(image,root/'compiler',root/'framework')
            self.assertEqual(values['sdk'],str(root/'kernel'))
            self.assertEqual(values['libbpf'],str(root/'common.a'))
    def test_callee_closure_keeps_real_callees_but_stops_at_declared_native_calls(self):
        rows=[dict(id=4,function='root',callees='helper,trusted',native_callees='trusted'),
              dict(id=9,function='helper',callees='root,leaf'),
              dict(id=12,function='leaf',callees=''),dict(id=14,function='trusted',callees='unrelated')]
        originals,closure=select(rows,rows,['root'])
        self.assertEqual([r['function']for r in originals],['root'])
        self.assertEqual([r['id']for r in closure],[4,9,12])
        self.assertEqual(extraction_ranges(closure,512),[(0,512,'4,9,12')])

    def test_sparse_diagnostics_keep_bounded_reader_contexts(self):
        self.assertEqual(extraction_ranges([dict(id=i)for i in [4,510,700,9000]],512),
                         [(0,512,'4,510'),(512,512,'700'),(8704,512,'9000')])

    def test_absent_names_do_not_become_silent_success(self):
        with self.assertRaisesRegex(ValueError,'absent'):
            select([],[],['lost_name'])

    def test_full_batch_keeps_its_existing_reader_windows(self):
        self.assertEqual(extraction_ranges([dict(id=i)for i in range(5)],2),
                         [(0,2,None),(2,2,None),(4,2,None)])

    def test_archived_command_rewrites_paths_without_changing_flags(self):
        revision='a'*40
        source='/workspaces/repository/.build/old/sources/'+revision
        argv=['clang++-18','-O2','-I'+source+'/kernel/tools/lib',source+'/tools/pass.cpp',
              '/retired/libbpf.a','/workspaces/repository/.build/wk-whole-kernel/old/field.o',
              '-o','/retired/pass.so']
        self.assertEqual(rewrite(argv,Path('/scratch/sources'),Path('/scratch/build'),Path('/borrow/libbpf.a')),
                         ['clang++-18','-O2','-I/scratch/sources/'+revision+'/kernel/tools/lib',
                          '/scratch/sources/'+revision+'/tools/pass.cpp','/borrow/libbpf.a',
                          '/scratch/build/field.o','-o','/scratch/build/pass.so'])
