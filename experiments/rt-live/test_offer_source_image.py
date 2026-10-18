#!/usr/bin/env python3
"""A final unit's BTF IDs belong to its recorded final-unit image."""
import csv
import gzip
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from ondemand_intake import intake_offers


class OfferSourceImage(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.image = self.root / 'image'
        self.image.write_bytes(b'final-unit image')
        self.producer = self.root / 'producer'
        (self.producer / 'units').mkdir(parents=True)
        self.unit = self.producer / 'units/1.bc.gz'
        self.unit.write_bytes(gzip.compress(b'unchanged final IR'))
        self.fields = self.producer / 'fields.tsv.gz'
        self.fields.write_bytes(gzip.compress(b'function\tbtf_id\toffset\tsize\n'))
        self.offers = self.root / 'offers.csv'
        with self.offers.open('w') as stream:
            writer = csv.DictWriter(stream, fieldnames=['function', 'complete_load_admitted', 'unit', 'fields'], lineterminator='\n')
            writer.writeheader()
            writer.writerow(dict(function='subject', complete_load_admitted=1,
                                 unit=str(self.unit), fields=str(self.fields)))
        self.identity = self.producer / 'identity.json.gz'
        self.identity.write_bytes(gzip.compress(json.dumps({'input': {
            'btf': hashlib.sha256(self.image.read_bytes()).hexdigest()}}).encode()))

    def tearDown(self):
        self.temp.cleanup()

    def intake(self, image):
        with patch('ondemand_intake.source_location', return_value=('mm/subject.c', 'mm')):
            return intake_offers([self.offers], image, self.root / 'out')

    def test_recorded_final_image_retains_exact_source(self):
        rows = self.intake(self.image)
        self.assertEqual(rows[0]['status'], 'retained')
        self.assertEqual((self.root / 'out/units/0.bc').read_bytes(), b'unchanged final IR')
        self.assertEqual(rows[0]['source_btf'], str(self.image.resolve()))

    def test_old_layout_image_refuses_before_materializing_unit(self):
        old = self.root / 'old-image'
        old.write_bytes(b'older source-producer image')
        rows = self.intake(old)
        self.assertEqual(rows[0]['status'], 'source_refused')
        self.assertIn('final-unit source BTF differs', rows[0]['reason'])
        self.assertFalse((self.root / 'out/units/0.bc').exists())

    def test_missing_image_receipt_preserves_explicit_legacy_contract(self):
        self.identity.unlink()
        self.assertEqual(self.intake(self.image)[0]['status'], 'retained')

    def test_wrong_receipt_stays_a_source_refusal(self):
        self.identity.write_bytes(gzip.compress(json.dumps({'input': {'btf': 'wrong'}}).encode()))
        self.assertEqual(self.intake(self.image)[0]['status'], 'source_refused')


if __name__ == '__main__':
    unittest.main()
