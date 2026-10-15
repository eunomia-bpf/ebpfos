"""Compacted supporting metadata must preserve the selected native boundary."""
import gzip
import io
import json
from pathlib import Path
import tarfile
import tempfile
import unittest

from scoped import read


class ScopedMetadata(unittest.TestCase):
    def test_live_metadata_takes_precedence_over_an_older_archive(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);raw=root/'support';raw.mkdir()
            path=raw/'baseline-definition.json.gz'
            path.write_bytes(gzip.compress(b'{"entries":["current"]}'))
            with tarfile.open(root/'support.tar.gz','w:gz') as archive:
                data=gzip.compress(b'{"entries":["older"]}')
                info=tarfile.TarInfo('support/'+path.name);info.size=len(data)
                archive.addfile(info,io.BytesIO(data))
            self.assertEqual(read(path),{'entries':['current']})

    def test_exact_prefixed_and_flat_archive_members(self):
        for prefix in ['support/','']:
            with self.subTest(prefix=prefix), tempfile.TemporaryDirectory() as directory:
                root=Path(directory);path=root/'support/baseline-definition.json.gz'
                expected={'entries':[{'arguments':['public','actual_native']}],
                          'contracts':['unchanged']}
                data=gzip.compress(json.dumps(expected).encode())
                with tarfile.open(root/'support.tar.gz','w:gz') as archive:
                    info=tarfile.TarInfo(prefix+path.name);info.size=len(data)
                    archive.addfile(info,io.BytesIO(data))
                self.assertEqual(read(path),expected)
                self.assertFalse(path.parent.exists())

    def test_missing_member_cannot_substitute_another_definition(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);path=root/'support/baseline-definition.json.gz'
            with tarfile.open(root/'support.tar.gz','w:gz') as archive:
                data=gzip.compress(b'{"entries":["wrong"]}')
                info=tarfile.TarInfo('other/baseline-definition.json.gz');info.size=len(data)
                archive.addfile(info,io.BytesIO(data))
            with self.assertRaises(FileNotFoundError):read(path)


if __name__=='__main__':unittest.main()
