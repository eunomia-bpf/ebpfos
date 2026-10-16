"""Physical readback includes the same per-load authority as actual loading."""
from pathlib import Path
import tempfile
import unittest
import gzip
import json
from cache import content,key
from verdict_protocol import VerdictProtocols
from publish_scoped import physical_object_readback

class PhysicalAuthority(unittest.TestCase):
    def fixture(self,root):
        obj=b'fixture object';(root/'load-objects').mkdir()
        (root/'load-objects/7.o.gz').write_bytes(gzip.compress(obj))
        header=b'function\tbtf_id\toffset\tsize\n'
        (root/'field-authority.tsv.gz').write_bytes(gzip.compress(header))
        local=root/'link/7';local.mkdir(parents=True)
        (local/'field-authority.tsv.gz').write_bytes(gzip.compress(header+b'private\t1\t0\t8\n'))
        protocol=VerdictProtocols(root,{}).for_object(obj,7)
        inputs=dict(objects={'7':content(obj)},image='image',btf='btf',loader='loader',protocol={},object_protocols={'7':protocol})
        (root/'verdict-cache-inputs.json.gz').write_bytes(gzip.compress(json.dumps(inputs).encode()))
        receipt=key(dict(object=content(obj),image='image',btf='btf',loader='loader',protocol=protocol))
        return [dict(id=7,function='root',verdict_cache_key=receipt)]
    def test_matching_local_authority_is_checked(self):
        with tempfile.TemporaryDirectory()as t:
            root=Path(t);rows=self.fixture(root)
            self.assertEqual(len(physical_object_readback(root,rows)),1)
    def test_changed_local_authority_still_refuses(self):
        with tempfile.TemporaryDirectory()as t:
            root=Path(t);rows=self.fixture(root)
            (root/'link/7/field-authority.tsv.gz').write_bytes(gzip.compress(b'function\tbtf_id\toffset\tsize\nprivate\t1\t8\t8\n'))
            with self.assertRaisesRegex(ValueError,'authority protocol differs'):
                physical_object_readback(root,rows)
    def test_another_loads_private_authority_is_not_substituted(self):
        with tempfile.TemporaryDirectory()as t:
            root=Path(t);rows=self.fixture(root)
            (root/'link/8').mkdir();(root/'link/8/field-authority.tsv.gz').write_bytes(gzip.compress(b'not load7'))
            self.assertEqual(len(physical_object_readback(root,rows)),1)

if __name__=='__main__':unittest.main()
