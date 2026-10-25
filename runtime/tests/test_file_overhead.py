"""Fixed process cost must not become a fitted per-call binding price."""
import csv
import gzip
import io
import json
from pathlib import Path
import tempfile
import unittest

from runtime.measure.file_overhead import collect


class Scaling(unittest.TestCase):
    def test_fixed_cost_and_per_write_cost_are_separated(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary); out = root/'raw'
            for backend, slope in [('native', 0), ('verified', 3)]:
                directory = out/backend/'run-0/object-link'; directory.mkdir(parents=True)
                for sample, count in enumerate([65536, 262144, 1048576]):
                    for tag in ['native', 'copy']:
                        duration = 100000+64*count+(50000+slope*count if tag == 'copy' else 0)
                        row = dict(phase='syscall', tag=tag, round=str(sample), jobs=1,
                            block_bytes=64, blocks_per_job=count, begin_ns=1000000000,
                            end_ns=1000000000+duration, user_us=0, system_us=0, errors=0)
                        stream = io.StringIO(); writer = csv.DictWriter(stream, fieldnames=row)
                        writer.writeheader(); writer.writerow(row)
                        (directory/(tag+'-'+str(sample)+'.csv.gz')).write_bytes(gzip.compress(stream.getvalue().encode()))
            collect(out, root/'report')
            slopes = json.loads(gzip.decompress((out/'call-slopes.json.gz').read_bytes()))
            self.assertEqual(slopes, dict(native=[0.0], verified=[3.0]))


if __name__ == '__main__': unittest.main()
