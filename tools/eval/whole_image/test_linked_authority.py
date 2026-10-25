"""Linked writes and same-named private helpers stay local to one load."""
import gzip
from pathlib import Path
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import Mock
from linked_authority import emit, table
import run
from verdict_protocol import VerdictProtocols

HEADER=b'function\tbtf_id\toffset\tsize\n'
class LinkedAuthority(unittest.TestCase):
    def test_tables_keep_prepared_effects_and_never_share_private_names(self):
        with tempfile.TemporaryDirectory() as tmp:
            raw=Path(tmp);base=HEADER+b'root\t1\t0\t8\n'
            (raw/'field-authority.tsv.gz').write_bytes(gzip.compress(base))
            for index,offset in [(1,8),(2,16)]:
                path=raw/'link'/str(index);path.mkdir(parents=True)
                (path/'field-authority.tsv.gz').write_bytes(gzip.compress(
                    HEADER+f'private\t2\t{offset}\t1\n'.encode()))
            self.assertEqual(table(raw,1),base+b'private\t2\t8\t1\n')
            self.assertEqual(table(raw,2),base+b'private\t2\t16\t1\n')
            self.assertEqual(table(raw,3),base)
            protocols=VerdictProtocols(raw,{})
            self.assertNotEqual(protocols.for_object(b'unknown ELF',1), protocols.for_object(b'unknown ELF',2))
            self.assertNotIn('linked_field_authority_sha256',protocols.for_object(b'unknown ELF',3))
    def test_failed_analysis_cannot_publish_partial_permissions(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);(root/'field-tool').touch();logs=root/'logs';logs.mkdir()
            runner=SimpleNamespace(image_btf=lambda:root/'image',cached_command=lambda *a,**k:(1,'bad layout'),packed=Mock())
            with self.assertRaisesRegex(RuntimeError,'bad layout'):
                emit(runner,root,root/'final.bc',root,logs)
            runner.packed.assert_not_called()
    def test_exact_llc_source_and_all_local_functions_are_retained(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);(root/'field-tool').touch();logs=root/'logs';logs.mkdir();source=root/'final.bc'
            data=HEADER+b'root\t1\t8\t1\nprivate\t2\t0\t4\n'
            def command(kind,argv,log,inputs,outputs,**kwargs):
                self.assertEqual(inputs['unit'],source)
                self.assertEqual(inputs['btf'],root/'image')
                outputs['fields'].write_bytes(data)
                return 0,''
            runner=SimpleNamespace(image_btf=lambda:root/'image',cached_command=command,packed=run.packed)
            emit(runner,root,source,root,logs)
            self.assertEqual(gzip.decompress((logs/'field-authority.tsv.gz').read_bytes()),data)
    def test_malformed_local_header_is_an_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            raw=Path(tmp);path=raw/'link/1';path.mkdir(parents=True)
            (path/'field-authority.tsv.gz').write_bytes(gzip.compress(b'bad\n'))
            with self.assertRaises(ValueError):table(raw,1)

if __name__=='__main__':unittest.main()
