import gzip
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest

from per_function_native import NativeUnits


class NativeUnitTests(unittest.TestCase):
    def test_parallel_roots_keep_their_own_body_and_real_support(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            entries = [dict(macro='NATIVE_FUNCTION', arguments=[n,n,'KF_DESTRUCTIVE'])
                       for n in ('a','b','support')]
            data = dict(entries=entries, sources=[dict(source=n,native=n) for n in ('a','b','support')], contracts=[])
            path = base/'data.json.gz'
            path.write_bytes(gzip.compress(json.dumps(data).encode()))
            support = base/'support';support.mkdir()
            with gzip.open(support/'per-function.jsonl.gz','wt') as stream:
                stream.write(json.dumps(dict(function='support', admitted=True, native_entry=False))+'\n')
            units = NativeUnits(path, support)
            units.names = {1:'a',2:'b'}
            runner = SimpleNamespace(HERE=Path(__file__).parent, native_inline_ir=lambda build:None)
            def one(index):
                work = base/str(index);work.mkdir()
                with units.unit(runner, base, work, index):
                    env = units.environment({})
                    text = Path(env['EBPFOS_NATIVE_SET']).read_text()
                    self.assertNotIn('NATIVE_FUNCTION('+units.names[index]+',', text)
                    self.assertNotIn('NATIVE_FUNCTION(support,', text)
                    other = 'b' if index==1 else 'a'
                    self.assertIn('NATIVE_FUNCTION('+other+',', text)
                self.assertEqual(units.environment({}), {})
                self.assertFalse((work/'native-set.def').exists())
            with ThreadPoolExecutor(max_workers=2) as pool:
                list(pool.map(one, [1,2]))

    def test_native_graph_replaces_source_edges_after_cache_restoration(self):
        with tempfile.TemporaryDirectory() as directory:
            base=Path(directory);path=base/'data.json.gz'
            path.write_bytes(gzip.compress(json.dumps(dict(entries=[],sources=[],contracts=[])).encode()))
            units=NativeUnits(path)
            inventory=[dict(id='1',function='caller',callees='callee',native_callees='')]
            graph=dict(id='1',function='caller',callees='',native_callees='callee')
            packed=[]
            runner=SimpleNamespace(packed=lambda path,data:packed.append(data))
            units.update_graph(runner,base,inventory,{1:dict(native_source_graph=graph)})
            self.assertEqual(inventory,[graph])
            self.assertIn(b'caller\t\tcallee',packed[0])


if __name__ == '__main__':
    unittest.main()
