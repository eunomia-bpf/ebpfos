"""Inventory reuse crosses output paths but never input or reader changes."""
import gzip
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from cache import Cache, content
import run


class InventoryCache(unittest.TestCase):
    def test_paths_reuse_exact_table_and_log_but_changed_or_damaged_inputs_miss(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); build = root/'build'; build.mkdir()
            source = root/'image.bc'; source.write_bytes(b'fixture source IR')
            reader = build/'units'; reader.write_bytes(b'fixture reader binary')
            cache = Cache(root/'cache', root/'run'); cache.context = {'image':'same image'}
            calls = []
            def read(argv, log, env=None, timeout=180, input_bytes=None):
                calls.append((source.read_bytes(), reader.read_bytes()))
                table = b'id\tfunction\tcallees\tindirect\tassembly\n0\troot\treal_callee\t0\t0\n'
                directory = Path(argv[argv.index('--out')+1]); directory.mkdir(parents=True, exist_ok=True)
                (directory/'functions-0.tsv').write_bytes(table)
                log.parent.mkdir(parents=True, exist_ok=True)
                log.write_bytes(gzip.compress(b'{"rc":0}\nactual fixture reader diagnostic',mtime=0))
                return 0, 'actual fixture reader diagnostic'
            try:
                with patch.object(run,'CACHE',cache), patch.object(run,'invoke',read):
                    first = run.inventory_table(build,source,root/'first',root/'first.log.gz','image/original-inventory')
                    second = run.inventory_table(build,source,root/'second',root/'second.log.gz','image/original-inventory')
                    self.assertEqual(first,second)
                    self.assertEqual((root/'first/functions-0.tsv').read_bytes(),(root/'second/functions-0.tsv').read_bytes())
                    self.assertEqual((root/'first.log.gz').read_bytes(),(root/'second.log.gz').read_bytes())
                    self.assertEqual(len(calls),1)
                    source.write_bytes(b'changed source IR')
                    run.inventory_table(build,source,root/'input-change',root/'input.log.gz','image/original-inventory')
                    reader.write_bytes(b'changed reader binary')
                    run.inventory_table(build,source,root/'reader-change',root/'reader.log.gz','image/original-inventory')
                    self.assertEqual(len(calls),3)
                    table=(root/'reader-change/functions-0.tsv').read_bytes()
                    cache.path('blobs',content(table),'.gz').write_bytes(b'broken gzip')
                    run.inventory_table(build,source,root/'damaged',root/'damaged.log.gz','image/original-inventory')
                    self.assertEqual(len(calls),4)
                    self.assertEqual(calls[-1],(b'changed source IR',b'changed reader binary'))
                    self.assertEqual((root/'damaged/functions-0.tsv').read_bytes(),table)
                    self.assertEqual(cache.counts['invalid_cached_output'],1)
            finally:
                cache.close(False)


if __name__ == '__main__':
    unittest.main()
