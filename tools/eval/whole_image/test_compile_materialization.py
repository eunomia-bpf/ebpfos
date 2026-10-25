"""Warm terminal hits need no IR files; misses still compile the real unit."""
import gzip
import importlib
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import cache as cache_module
import compile_results

from cache import Cache, content, key
from compile_results import CompileResults
import run


class InputMaterialization(unittest.TestCase):
    def test_exact_hit_skips_working_files_and_damaged_object_uses_real_input(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); build = root/'build'; build.mkdir()
            for name in ['opt-18', 'llc-18', 'types.so', 'units']:
                (build/name).write_bytes(name.encode())
            prepared = build/'prepared.bc'; prepared.write_bytes(b'prepared fixture')
            cache = Cache(root/'cache', root/'origin'); self.addCleanup(cache.close)
            cache.context = {'canonical': 'fixed fixture'}
            stages = [('types', ['types'], 'fixture-types,verify')]
            inventory = [dict(id='0', function='body')]
            source_bytes = b'actual extracted fixture input'
            input_hash = cache.blob(source_bytes)
            extraction = key(dict(kind='extraction', input=cache.file(prepared),
                reader=cache.file(build/'units'), inventory=inventory, limit=None, context=cache.context))
            cache.put(extraction, dict(kind='extraction', units={'0': input_hash}))
            row = dict(id=0, function='body', compiled=True, instructions=4,
                       compiler_stage='compiled', compiler_message='', admitted=False,
                       verification='pending', input_ir_hash=input_hash)
            logs = {name+'.gz': gzip.compress(b'{"rc":0}\nactual fixture diagnostic',mtime=0)
                    for name in ['types', 'codegen']}
            with patch.object(run, 'CACHE', cache), patch.object(run, 'FROZEN_STAGES', stages), \
                 patch.object(run, 'environment', return_value={}), \
                 patch('compile_results.shutil.which', side_effect=lambda name: str(build/name)):
                plan = CompileResults(run, build)
                self.assertTrue(plan.save(row, b'actual fixture object', b'typed fixture', logs))
                write_bytes, mkdir = Path.write_bytes, Path.mkdir
                def refuse_source(path, data):
                    self.assertNotEqual(path, build/'source-units/0.bc')
                    return write_bytes(path, data)
                def refuse_folder(path, *args, **kwargs):
                    self.assertNotEqual(path, build/'source-units/0')
                    return mkdir(path, *args, **kwargs)
                with patch.object(Path, 'write_bytes', refuse_source), \
                     patch.object(Path, 'mkdir', refuse_folder), \
                     patch.object(run, 'lower', side_effect=AssertionError('terminal hit ran compiler')):
                    rows = run.compile_all(build, root/'restored', prepared, inventory, 1, None)
                self.assertTrue(rows[0]['compilation_cached'])
                self.assertEqual(gzip.decompress((root/'restored/objects/0.o.gz').read_bytes()), b'actual fixture object')
                self.assertTrue((root/'restored/objects/0.o.gz').is_symlink())
                self.assertTrue((root/'restored/units/0.bc.gz').is_symlink())
                self.assertFalse((build/'source-units/0.bc').exists())
                self.assertFalse((build/'source-units/0').exists())

                cache.path('blobs', content(b'actual fixture object'), '.gz').write_bytes(b'')
                calls = []
                def compile_real_input(_, source, folder, logdir):
                    calls.append(source.read_bytes())
                    (folder/'types.bc').write_bytes(b'typed fixture')
                    obj = folder/'program.o'; obj.write_bytes(b'actual fixture object')
                    logdir.mkdir(parents=True)
                    for name, data in logs.items(): (logdir/name).write_bytes(data)
                    return 'compiled', '', obj
                class RefreshedCacheFault(ValueError):
                    pass
                try:
                    # Replay reloads cache before run; a terminal helper that
                    # retains the old exception class cannot catch this fault.
                    with patch.object(cache_module, 'InvalidBlob', RefreshedCacheFault), \
                         patch.object(run, 'lower', compile_real_input), \
                         patch.object(run, 'instruction_count', return_value=4):
                        rows = run.compile_all(build, root/'fallback', prepared, inventory, 1, None)
                finally:
                    importlib.reload(compile_results)
                self.assertEqual(calls, [source_bytes])
                self.assertTrue(rows[0]['compiled'])
                self.assertTrue((root/'fallback/objects/0.o.gz').is_symlink())
                self.assertTrue((root/'fallback/units/0.bc.gz').is_symlink())
                self.assertEqual(cache.counts['function_result_invalid_executed'], 1)
                self.assertFalse((build/'source-units/0.bc').exists())
                self.assertFalse((build/'source-units/0').exists())


    def test_standalone_unit_keeps_late_checked_edges_on_cold_and_warm_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);build=root/'build';build.mkdir()
            for name in ['opt-18','llc-18','typed.so','checked.so','units']:
                (build/name).write_bytes(name.encode())
            prepared=build/'prepared.bc';prepared.write_bytes(b'original prepared input')
            cache=Cache(root/'cache',root/'origin');self.addCleanup(cache.close)
            cache.context={'canonical':'final-stage regression'}
            stages=[('types',['typed'],'typed,verify'),
                    ('loop-checks',['checked'],'checked-escape,verify')]
            source=b'original root with an unproved loop'
            inventory=[dict(id='0',function='body')]
            extraction=key(dict(kind='extraction',input=cache.file(prepared),
                reader=cache.file(build/'units'),inventory=inventory,limit=None,context=cache.context))
            cache.put(extraction,dict(kind='extraction',units={'0':cache.blob(source)}))
            calls=[]
            def invoke(argv,log,env,timeout,input_bytes):
                before,after=Path(argv[-3]),Path(argv[-1]);data=before.read_bytes()
                mark=b'|checked backedge and failure exit' if after.name=='loop-checks.bc' else b'|typed' if after.name=='types.bc' else b'|ELF'
                after.write_bytes(data+mark);calls.append(after.name)
                run.packed(log,b'{"rc":0}\nactual fixture pass receipt')
                return 0,''
            with patch.object(run,'CACHE',cache),patch.object(run,'FROZEN_STAGES',stages), \
                 patch.object(run,'environment',return_value={}), \
                 patch('compile_results.shutil.which',side_effect=lambda n:str(build/n)), \
                 patch.object(run,'instruction_count',return_value=4),patch.object(run,'invoke',invoke):
                cold=root/'cold';rows=run.compile_all(build,cold,prepared,inventory,1,None)
                expected=source+b'|typed|checked backedge and failure exit'
                self.assertEqual(gzip.decompress((cold/'units/0.bc.gz').read_bytes()),expected)
                self.assertEqual(gzip.decompress((cold/'objects/0.o.gz').read_bytes()),expected+b'|ELF')
                self.assertEqual(calls,['types.bc','loop-checks.bc','program.o'])
                with patch.object(run,'invoke',side_effect=AssertionError('warm result recompiled')):
                    warm=root/'warm';rows=run.compile_all(build,warm,prepared,inventory,1,None)
                self.assertTrue(rows[0]['compilation_cached'])
                self.assertEqual(gzip.decompress((warm/'units/0.bc.gz').read_bytes()),expected)
                self.assertFalse((build/'source-units/0').exists())


if __name__ == '__main__':
    unittest.main()
