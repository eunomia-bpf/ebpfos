"""Retained L1 diagnostics must survive named-body and completed-report parsing."""
import gzip
import io
import json
from pathlib import Path
import tarfile
import tempfile
import unittest
from unittest.mock import patch

import report
import run

FIELD_ERROR = 'pointer store: field authority missing for func#1 type=23361 off=142000 size=8'
RAW = ('Validating __wk_btf_73746f72655f74657374() func#1...\n'
       '48: (7b) *(u64 *)(r2 +0) = r1\n'+FIELD_ERROR+'\n'
       'processed 48 insns (limit 1000000) max_states_per_insn 0\n')


class PointerStoreDiagnostics(unittest.TestCase):
    def test_field_authority_is_explicit_not_a_silent_store(self):
        self.assertEqual(run.verifier_failure(RAW), (FIELD_ERROR, 48))
        self.assertEqual(run.classify(FIELD_ERROR), 'field_authority')
        row = dict(id=0, function='store_test', compiled=True)
        run.apply_verdict(row, dict(rc=-13, errno=13, stage='load'), RAW,
                          'libbpf: prog: BPF program load failed')
        self.assertEqual(row['own_body_verdict'], 'rejected')
        self.assertEqual(row['verifier_message'], FIELD_ERROR)
        self.assertEqual(row['verifier_class'], 'field_authority')
        self.assertEqual(report.owner(report.cause(row), []), 'U')

    def test_other_explicit_pointer_store_obligations_are_retained(self):
        diagnostic = 'pointer store: nullable value for nonnull field'
        text = RAW.replace(FIELD_ERROR, diagnostic)
        self.assertEqual(run.verifier_failure(text), (diagnostic, 48))

    def test_prior_field_error_does_not_replace_final_rejection(self):
        text = FIELD_ERROR+'\n'+RAW.replace(FIELD_ERROR, 'R1 !read_ok')
        self.assertEqual(run.verifier_failure(text), ('R1 !read_ok', 48))

    def test_completed_report_refreshes_only_stateless_parser(self):
        marker = object()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); (root/'kvm').mkdir()
            triplet = {'0.json': json.dumps(dict(rc=-13, errno=13, stage='load')).encode(),
                       '0.verifier': RAW.encode(),
                       '0.libbpf': b'libbpf: prog: BPF program load failed'}
            with tarfile.open(root/'kvm/0.tar.gz', 'w:gz') as archive:
                for name, data in triplet.items():
                    member = tarfile.TarInfo(name); member.size = len(data)
                    archive.addfile(member, io.BytesIO(data))
            row = dict(id=0, function='store_test', compiled=True, verification='ready')
            with patch.object(run, 'verifier_failure', return_value=(
                    'no terminating verifier diagnostic (last instruction: memory store)', 48)), \
                 patch.object(run, 'classify', return_value='no_diagnostic_store'), \
                 patch.object(run, 'CACHE', marker), patch.object(run, 'FROZEN_STAGES', marker):
                report.refresh_failure_diagnostics(root, [row])
                self.assertIs(run.CACHE, marker)
                self.assertIs(run.FROZEN_STAGES, marker)
            self.assertEqual(row['verifier_message'], FIELD_ERROR)
            self.assertEqual(row['verifier_class'], 'field_authority')
            with gzip.open(root/'subprogram-verdicts.jsonl.gz', 'rt') as records:
                check = json.loads(records.readline())
            self.assertEqual(check['message'], FIELD_ERROR)
            self.assertEqual(check['function'], 'store_test')


if __name__ == '__main__':
    unittest.main()
