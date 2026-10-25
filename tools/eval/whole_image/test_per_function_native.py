import gzip
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest

from per_function_native import NativeUnits, DeclaredUnits, without_root


class NativeUnitTests(unittest.TestCase):
    def test_parallel_declared_components_preserve_packet_provider_bodies(self):
        with tempfile.TemporaryDirectory() as directory:
            base=Path(directory);path=base/'native.def'
            path.write_text('NATIVE_FUNCTION(a, a, 0)\nNATIVE_FUNCTION(b, b, 0)\n'
                            'NATIVE_FUNCTION(helper, packet_helper, KF_SLEEPABLE)\n'
                            'NATIVE_ARG(packet_helper, 0, "arg:nullable")\n'
                            'NATIVE_FUNCTION(outside, outside, KF_SLEEPABLE)\n')
            units=DeclaredUnits(path);units.names={1:'a',2:'b'}
            units.components={1:{'helper'}}
            runner=SimpleNamespace(native_inline_ir=lambda build:None)
            def one(index):
                work=base/str(index);work.mkdir()
                with units.unit(runner,base,work,index):
                    text=Path(units.environment({})['EBPFOS_NATIVE_SET']).read_text()
                    self.assertEqual('packet_helper'in text,index==2)
                    self.assertNotIn('NATIVE_FUNCTION('+units.names[index]+',',text)
                    self.assertIn('NATIVE_FUNCTION(outside, outside, KF_SLEEPABLE)',text)
                self.assertEqual(units.environment({}),{})
            with ThreadPoolExecutor(max_workers=2)as pool:list(pool.map(one,[1,2]))

    def test_quoted_canonical_root_is_not_replaced_by_a_native_declaration(self):
        root='NATIVE_FUNCTION("pipe_fcntl", "pipe_fcntl", "KF_DESTRUCTIVE")\n'
        root+='NATIVE_ALIAS("pipe_alias", "pipe_fcntl")\n'
        root+='NATIVE_ARG("pipe_fcntl", 0, "arg:trusted")\n'
        root+='NATIVE_POINTEE_TAG("pipe_fcntl", 0, "owner")\n'
        root+='NATIVE_COUNT_MAX("pipe_fcntl", 1, 42)\n'
        kept='/* pipe_fcntl remains a source body */\n'
        kept+='NATIVE_FUNCTION("pipe_fcntl2", "pipe_fcntl2", "KF_DESTRUCTIVE")\n'
        kept+='NATIVE_ARG("pipe_fcntl2", 0, "arg:trusted")\n'
        kept+='NATIVE_PROTOTYPE("pipe_fcntl")\n'
        self.assertEqual(without_root(root+kept,'pipe_fcntl'),kept)
        self.assertEqual(without_root(root+kept,'unrelated'),root+kept)

    def test_mixed_spellings_remove_only_matching_aliases_and_contracts(self):
        text='NATIVE_INLINE_FUNCTION("original", native, KF_DESTRUCTIVE)\r\n'
        text+='NATIVE_ALIAS(alias, "native")\r\nNATIVE_ENUM_MAX("native", 0, 3)\r\n'
        kept='NATIVE_STATIC_CALL("other", "other", 0)\r\nNATIVE_ARG(other, 0, "x")\r\n'
        self.assertEqual(without_root(text+kept,'original'),kept)
        self.assertEqual(without_root(text+kept,'native'),kept)
        self.assertEqual(without_root(text+kept,'alias'),(text+kept).replace('NATIVE_ALIAS(alias, "native")\r\n',''))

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
