#!/usr/bin/env python3
"""A real serial tar can retain non-final log-capacity attempt records."""
import argparse
import base64
import csv
import gzip
import io
import json
from pathlib import Path
import tarfile
import tempfile
import unittest
from unittest.mock import patch
import run


class ResumeVerification(unittest.TestCase):
    def test_final_numeric_records_survive_attempt_names_and_overlap(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            raw = root/'results/wk-sample'
            build = root/'.build/wk-whole-kernel/sample'
            for p in [raw/'rows', raw/'load-objects', raw/'kvm', build/'original']:
                p.mkdir(parents=True, exist_ok=True)
            identity = dict(source_key='frozen', lowering_stages=[], compiler={})
            (raw/'identity.json.gz').write_bytes(gzip.compress(json.dumps(identity).encode()))
            table = 'id\tfunction\n1\tf\n2\tg\n'
            (raw/'functions.tsv.gz').write_bytes(gzip.compress(table.encode()))
            (build/'original/functions-0.tsv').write_text(table)
            row = dict(id=1, function='f', compiled=True, admitted=False)
            (raw/'rows/1.json.gz').write_bytes(gzip.compress(json.dumps(row).encode()))
            (raw/'load-objects/1.o.gz').write_bytes(gzip.compress(b'prepared object'))
            row2 = dict(id=2, function='g', compiled=True, admitted=False)
            (raw/'rows/2.json.gz').write_bytes(gzip.compress(json.dumps(row2).encode()))
            (raw/'load-objects/2.o.gz').write_bytes(gzip.compress(b'other prepared object'))
            payload = io.BytesIO()
            with tarfile.open(fileobj=payload, mode='w') as archive:
                records = {
                    '1.json': json.dumps(dict(rc=0, stage='load')).encode(),
                    '1.verifier': b"Func#1 ('f') is safe for any args that match its prototype\n",
                    '1.libbpf': b'loaded\n',
                    '1.log-33554432.json': b'{"rc":-28,"stage":"load"}',
                    '1.log-33554432.verifier': b'earlier capacity attempt\n',
                }
                for name, data in records.items():
                    entry = tarfile.TarInfo(name); entry.size = len(data)
                    archive.addfile(entry, io.BytesIO(data))
            serial = ('WK_RESULTS_BEGIN\n' + base64.b64encode(gzip.compress(payload.getvalue())).decode()
                      + '\nWK_RESULTS_END\nWK_COMPLETE\n')
            (raw/'kvm/0.serial.gz').write_bytes(gzip.compress(serial.encode()))
            records.update({'2.json': json.dumps(dict(rc=0, stage='load')).encode(),
                            '2.verifier': b"Func#1 ('g') is safe for any args that match its prototype\n",
                            '2.libbpf': b'loaded\n'})
            overlap = io.BytesIO()
            with tarfile.open(fileobj=overlap, mode='w') as archive:
                for name, data in records.items():
                    entry = tarfile.TarInfo(name); entry.size = len(data)
                    archive.addfile(entry, io.BytesIO(data))
            serial2 = ('WK_RESULTS_BEGIN\n' + base64.b64encode(gzip.compress(overlap.getvalue())).decode()
                       + '\nWK_RESULTS_END\nWK_COMPLETE\n')
            (raw/'kvm/1.serial.gz').write_bytes(gzip.compress(serial2.encode()))
            args = argparse.Namespace(resume_verification=raw, limit=2, jobs=4,
                                      batch_size=128, watch=False, publish=False)
            with patch.object(run, 'ROOT', root), patch.object(run, 'CACHE', None), \
                 patch.object(run, 'configure_image'), patch('pipeline.recorded_stages', return_value=[]), \
                 patch.object(run, 'verify_all') as verify, patch('report.publish') as publish:
                self.assertEqual(run.resume_verification(args), 'frozen')
                self.assertEqual(verify.call_args.args[2], [])
                result = publish.call_args.args[1][0]
            self.assertTrue(result['admitted'])
            self.assertEqual(result['own_body_verdict'], 'admitted')
            self.assertTrue((raw/'kvm/recovered-0.tar.gz').exists())
            from retention import load_records
            ids = [i for p in (raw/'kvm').glob('recovered-*.tar.gz') for i, _ in load_records(p)]
            self.assertEqual(sorted(ids), [1, 2])


if __name__ == '__main__':
    unittest.main()
