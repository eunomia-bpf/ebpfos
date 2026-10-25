"""Large dependency rows must reach compression before requesting the next row."""
import gzip
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import run


class StreamedRows(unittest.TestCase):
    def test_compression_consumes_each_record_before_iterator_advances(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)/'nested/table.jsonl.gz'
            delivered = []
            original = gzip.GzipFile.write
            def write(stream, data):
                result = original(stream, data)
                if data: delivered.append(json.loads(data))
                return result
            def records():
                for index in range(3):
                    self.assertEqual(len(delivered), index)
                    yield dict(id=index, blocking_callees=['actual_callee']*2000)
            with patch.object(gzip.GzipFile, 'write', write):
                run.packed_rows(target, records())
            with gzip.open(target, 'rt') as stream:
                self.assertEqual(list(map(json.loads, stream)), delivered)

    def test_decoded_bytes_preserve_order_unicode_and_named_body_evidence(self):
        records = [dict(id=17, function='root', admitted=True,
                        own_body_evidence=dict(function='root', load_id=23, verdict='admitted'),
                        blocking_callees=['callee', 'λ']),
                   dict(id=2, function='callee', admitted=False, own_body_verdict='not_checked')]
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)/'table.jsonl.gz'
            run.packed_rows(target, iter(records))
            expected = ''.join(json.dumps(row, sort_keys=True)+'\n' for row in records).encode()
            self.assertEqual(gzip.decompress(target.read_bytes()), expected)


if __name__ == '__main__':
    unittest.main()
