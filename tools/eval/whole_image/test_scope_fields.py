import gzip
from pathlib import Path
import subprocess
import tempfile
import unittest

from scope_fields import FieldTables
from verdict_protocol import VerdictProtocols


class CompactFields(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory(dir='/var/tmp')
        cls.root=Path(cls.temp.name)
        source=cls.root/'root.c';source.write_text('__attribute__((section("syscall"))) int __wk_btf_726f6f74(void) { return 0; }\n')
        output=cls.root/'root.o'
        subprocess.run(['clang-18','-target','bpf','-g','-O2','-c',str(source),'-o',str(output)],check=True)
        cls.obj=output.read_bytes()

    @classmethod
    def tearDownClass(cls):cls.temp.cleanup()

    def table(self,data):
        (self.root/'field-authority.tsv.gz').write_bytes(gzip.compress(data))
        return FieldTables(self.root),VerdictProtocols(self.root,{})

    def test_unrelated_invalid_rows_cannot_be_hidden(self):
        for bad in [b'other\t2\t0\t9\n',b'other\t2\t4294967295\t8\n',b'other\0suffix\t2\t0\t4\n']:
            with self.subTest(bad=bad):
                tables,protocols=self.table(b'root\t1\t0\t4\n'+bad)
                self.assertIsNone(tables.compact_common(self.obj,protocols))
                with tempfile.TemporaryDirectory(dir=self.root)as folder:
                    obj=Path(folder)/'root.o';obj.write_bytes(self.obj)
                    staged=tables.stage(Path(folder),[0],{0:obj},protocols)
                    self.assertIn('base.fields.gz',staged)
                    self.assertNotIn('0.fields.gz',staged)

    def test_exact_encoded_owner_rows_preserve_order_and_duplicates(self):
        tables,protocols=self.table(b'other\t1\t0\t4\nunused\t2\t0\t4\nroot\t3\t8\t8\nroot\t3\t8\t8\n')
        self.assertEqual(tables.compact_common(self.obj,protocols),
            b'function\tbtf_id\toffset\tsize\nother\t1\t0\t4\nroot\t3\t8\t8\nroot\t3\t8\t8\n')

    def test_no_matching_row_still_invokes_original_binder_validation(self):
        tables,protocols=self.table(b'other\t1\t0\t4\nunrelated\t2\t0\t4\n')
        self.assertEqual(tables.compact_common(self.obj,protocols),b'function\tbtf_id\toffset\tsize\nother\t1\t0\t4\n')

    def test_unknown_object_and_empty_table_keep_full_transport(self):
        tables,protocols=self.table(b'root\t1\t0\t4\n')
        self.assertIsNone(tables.compact_common(b'unknown ELF',protocols))
        tables,protocols=self.table(b'function\tbtf_id\toffset\tsize\n')
        self.assertIsNone(tables.compact_common(self.obj,protocols))


if __name__=='__main__':unittest.main()
