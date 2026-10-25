"""An empty load-log file does not establish a verifier attempt."""
import gzip
import json
from pathlib import Path
import tempfile
import unittest

from runtime.link.callback_admission import summarize


class AdmissionEvidence(unittest.TestCase):
    def test_extern_metadata_failure_does_not_trigger_guard_retry(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary); output = root/'object-link'; output.mkdir()
            command = dict(op='prepare', errno=-2, reason='replacement_load_refused', kernel_publications=0)
            (output/'object-session.jsonl.gz').write_bytes(gzip.compress(json.dumps(command).encode()))
            (output/'verifier-2-0.log.gz').write_bytes(gzip.compress(b''))
            (output/'controller.log.gz').write_bytes(gzip.compress(b"libbpf: failed to find BTF for extern 'mutex_lock'\n"))
            row = summarize(root, 'direct', 'changed')
            self.assertEqual(row['stock_verifier_attempted'], 0)
            self.assertEqual(row['failure_class'], 'unresolved_symbol')
            self.assertEqual(row['published'], 0)


if __name__ == '__main__': unittest.main()
