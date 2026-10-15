"""Leaf routing must retain real unresolved symbols across offline reuse."""
import gzip
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from cache import Cache
import run


class LeafSymbols(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.tool = self.root/'llvm-nm-18'
        self.tool.write_bytes(b'actual tool fixture')
        self.cache = Cache(self.root/'cache', self.root/'origin')
        self.cache.context = {'llvm': 'fixed shared-library fixture'}
        self.addCleanup(self.cache.close)

    def query(self, data, name):
        return run.undefined_symbols(data, self.root/name/'unit.o', self.root/(name+'.gz'))

    def test_unresolved_callee_stdout_reuses_without_object_or_process(self):
        result = subprocess.CompletedProcess([], 0, b' U real_callee\n', b'warning\n')
        with patch.object(run, 'CACHE', self.cache), \
             patch.object(run.shutil, 'which', return_value=str(self.tool)), \
             patch.object(run.subprocess, 'run', return_value=result) as invoke:
            self.assertEqual(self.query(b'real object with callee', 'cold'), ' U real_callee\n')
            self.assertEqual(self.query(b'real object with callee', 'warm'), ' U real_callee\n')
        self.assertEqual(invoke.call_count, 1)
        self.assertFalse((self.root/'warm').exists())
        self.assertEqual((self.root/'cold.gz').read_bytes(), (self.root/'warm.gz').read_bytes())

    def test_changed_object_or_tool_requires_new_query(self):
        result = subprocess.CompletedProcess([], 0, b'', b'')
        with patch.object(run, 'CACHE', self.cache), \
             patch.object(run.shutil, 'which', return_value=str(self.tool)), \
             patch.object(run.subprocess, 'run', return_value=result) as invoke:
            self.query(b'object', 'first')
            self.query(b'changed object', 'second')
            self.tool.write_bytes(b'changed tool fixture')
            self.query(b'object', 'third')
        self.assertEqual(invoke.call_count, 3)

    def test_stderr_is_evidence_but_not_an_undefined_symbol(self):
        result = subprocess.CompletedProcess([], 0, b'', b'optional diagnostic\n')
        with patch.object(run, 'CACHE', self.cache), \
             patch.object(run.shutil, 'which', return_value=str(self.tool)), \
             patch.object(run.subprocess, 'run', return_value=result):
            self.assertEqual(self.query(b'closed leaf', 'cold'), '')
            self.assertEqual(self.query(b'closed leaf', 'warm'), '')
        self.assertIn(b'optional diagnostic', gzip.decompress((self.root/'warm.gz').read_bytes()))

    def test_changed_shared_llvm_context_requires_new_query(self):
        result = subprocess.CompletedProcess([], 0, b'', b'')
        with patch.object(run, 'CACHE', self.cache), \
             patch.object(run.shutil, 'which', return_value=str(self.tool)), \
             patch.object(run.subprocess, 'run', return_value=result) as invoke:
            self.cache.context = {'llvm': 'first shared library'}
            self.query(b'object', 'first')
            self.cache.context = {'llvm': 'changed shared library'}
            self.query(b'object', 'second')
        self.assertEqual(invoke.call_count, 2)

    def test_changed_image_and_btf_reuse_identical_object_and_llvm(self):
        result = subprocess.CompletedProcess([], 0, b' U real_callee\n', b'')
        with patch.object(run, 'CACHE', self.cache), \
             patch.object(run.shutil, 'which', return_value=str(self.tool)), \
             patch.object(run.subprocess, 'run', return_value=result) as invoke:
            self.cache.context = {'llvm':'same shared library', 'image':'first image',
                                  'btf':'first descriptor'}
            self.assertEqual(self.query(b'object with real callee', 'first'), ' U real_callee\n')
            self.cache.context = {'llvm':'same shared library', 'image':'changed image',
                                  'btf':'changed descriptor'}
            self.assertEqual(self.query(b'object with real callee', 'second'), ' U real_callee\n')
        self.assertEqual(invoke.call_count, 1)
        self.assertFalse((self.root/'second').exists())
        self.assertEqual((self.root/'first.gz').read_bytes(), (self.root/'second.gz').read_bytes())

    def test_failed_query_never_becomes_a_closed_leaf_or_cached_success(self):
        result = subprocess.CompletedProcess([], 1, b'', b'bad ELF')
        with patch.object(run, 'CACHE', self.cache), \
             patch.object(run.shutil, 'which', return_value=str(self.tool)), \
             patch.object(run.subprocess, 'run', return_value=result) as invoke:
            for name in ['first', 'retry']:
                with self.assertRaises(subprocess.CalledProcessError):
                    self.query(b'broken input', name)
        self.assertEqual(invoke.call_count, 2)

    def test_warm_symbols_join_real_callee_without_existing_scratch(self):
        build=self.root/'build';build.mkdir()
        raw=self.root/'raw';raw.mkdir()
        inventory=[dict(id=str(i),function=name,callees=callees,indirect='0')
                   for i,name,callees in [(0,'root','callee,missing'),(1,'callee',''),(2,'missing','')]]
        rows={i:dict(id=i,function=row['function'],compiled=i!=2,verification='pending')
              for i,row in enumerate(inventory)}
        for kind,suffix in [('objects','.o'),('units','.bc')]:
            (raw/kind).mkdir()
            for i in (0,1):(raw/kind/(str(i)+suffix+'.gz')).write_bytes(gzip.compress(('real '+str(i)).encode()))
        queries=[];linked=[]
        def symbols(data,path,log):
            # This is the existing warm-query contract tested above: no ELF
            # and no scratch directory are materialized.
            self.assertFalse(path.exists());queries.append(data)
            return ' U callee\n' if data==b'real 0' else ''
        def command(stage,argv,log,inputs,outputs,**kwargs):
            if stage=='link/compiled-dependencies':
                linked.append(inputs['members'].read_text().splitlines())
                self.assertEqual(inputs['callee'].read_bytes(),b'real 1')
                self.assertEqual(inputs['root'].read_bytes(),b'real 0')
                outputs['unit'].write_bytes(b'joined real bodies')
                outputs['graph'].write_text('')
                return 0,''
            self.assertEqual(stage,'link/driver')
            self.assertEqual(inputs['unit'].read_bytes(),b'joined real bodies')
            return 1,'fixture stops after actual body selection'
        with patch.object(run,'CACHE',None),patch.object(run,'undefined_symbols',side_effect=symbols), \
             patch.object(run,'cached_command',side_effect=command), \
             patch.object(run,'environment',return_value={}),patch.object(run,'CANONICAL',self.root):
            run.assemble_all(build,raw,self.root/'prepared.bc',inventory,rows,1,indices=[0],retry_resources=False)
        self.assertEqual(linked,[['callee','root']])
        self.assertEqual(queries,[b'real 0',b'real 1'])
        self.assertEqual(rows[0]['partial_compiled_members'],['callee','root'])
        self.assertEqual(rows[0]['blocking_callees'],['missing'])
        self.assertEqual(rows[0]['verification'],'link_failure')
        self.assertFalse((build/'loads/0').exists())


if __name__ == '__main__':
    unittest.main()
