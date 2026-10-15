"""Retirement must preserve real admitted input bytes and explicit missing units."""
import gzip
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from zipfile import ZipFile

from admitted_sources import capture, extract


class AdmittedSources(unittest.TestCase):
    def test_archive_survives_unit_retirement_and_feeds_existing_rt_manifest(self):
        with tempfile.TemporaryDirectory() as directory:
            raw=Path(directory)/'run';(raw/'units').mkdir(parents=True)
            body=b'host fixture for compiled IR archive transport'
            (raw/'units/41.bc.gz').write_bytes(gzip.compress(body))
            rows=[dict(id=41,function='actual_symbol',admitted=True,own_body_verdict='admitted'),
                  dict(id=42,function='rejected',admitted=False,own_body_verdict='rejected'),
                  dict(id=43,function='native',admitted=True,own_body_verdict='native',native_entry='native')]
            records,summary=capture(raw,rows)
            self.assertEqual((summary['selected'],summary['retained'],summary['missing']),(1,1,0))
            shutil.rmtree(raw/'units')
            self.assertEqual(capture(raw,rows)[0],records)
            dest=Path(directory)/'rt-inputs';available=extract(raw,dest)
            self.assertEqual((dest/'41.bc').read_bytes(),body)
            self.assertEqual(available[0]['function'],'actual_symbol')
            self.assertEqual(json.load(gzip.open(dest/'artifact-manifest.json.gz','rt')),available)

    def test_missing_units_are_not_substituted_or_reused_under_another_name(self):
        with tempfile.TemporaryDirectory() as directory:
            raw=Path(directory)/'run';(raw/'units').mkdir(parents=True)
            (raw/'units/7.bc.gz').write_bytes(gzip.compress(b'first source'))
            capture(raw,[dict(id=7,function='first',admitted=True,own_body_verdict='admitted')])
            shutil.rmtree(raw/'units')
            records,summary=capture(raw,[dict(id=7,function='second',admitted=True,own_body_verdict='admitted')])
            self.assertEqual((summary['retained'],summary['missing']),(0,1))
            self.assertEqual(records[0]['status'],'missing')
            with ZipFile(raw/'admitted-sources.zip') as archive:
                self.assertEqual(archive.namelist(),['manifest.json'])
            self.assertEqual(extract(raw,Path(directory)/'out'),[])


if __name__=='__main__':
    unittest.main()
