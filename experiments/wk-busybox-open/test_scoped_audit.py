"""Archived receipt replay must not depend on a mutable cache observation."""
import gzip
import importlib.util
import io
import json
from pathlib import Path
import tarfile
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location('scoped_audit_subject', Path(__file__).with_name('scoped.py'))
scoped = importlib.util.module_from_spec(spec)
spec.loader.exec_module(scoped)
from cache import key


class ArchivedAuditTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.raw = Path(self.tmp.name)
        (self.raw / 'kvm').mkdir()
        inputs = dict(objects={'7': 'actual-ELF'}, image='image', btf='btf', loader='loader',
                      protocol='default', object_protocols={'7': 'actual-protocol'})
        scoped.packed(self.raw / 'verdict-cache-inputs.json.gz', inputs)
        receipt = key(dict(object='actual-ELF', image='image', btf='btf', loader='loader', protocol='actual-protocol'))
        self.rows = {7: dict(admitted=True, own_body_verdict='admitted', verdict_cache_key=receipt)}
        def apply(row, verdict, verifier, libbpf):
            row.update(admitted=verdict['rc'] == 0,
                       own_body_verdict='admitted' if verdict['rc'] == 0 else 'rejected')
        class UnavailableCache:
            def read_packed_record(self, unused):
                raise AssertionError('archived audit must not read mutable cache')
        self.runner = SimpleNamespace(apply_verdict=apply, CACHE=UnavailableCache())
        self.evidence = patch('subprograms.collect_evidence', lambda rows: [])
        self.evidence.start()
        self.addCleanup(self.evidence.stop)

    def archive(self, name='saved.tar.gz', rc=0):
        with tarfile.open(self.raw / 'kvm' / name, 'w:gz') as stream:
            for suffix, data in [('json', json.dumps({'rc': rc}).encode()),
                                 ('verifier', b'observed address 0xffff88810024e950'),
                                 ('libbpf', b'actual load diagnostics')]:
                info = tarfile.TarInfo('7.' + suffix)
                info.size = len(data)
                stream.addfile(info, io.BytesIO(data))

    def audit(self, ready=(7,)):
        scoped.audit(self.runner, self.raw, self.raw, self.rows, ready, {})

    def test_retained_observation_passes_without_reading_current_cache(self):
        self.archive()
        self.audit()
        result = scoped.read(self.raw / 'audit.json.gz')
        self.assertEqual((result['complete_triplets'], result['exact_receipts'], result['kvm_calls']), (1, 1, 0))

    def test_changed_recorded_input_key_still_rejects(self):
        self.archive()
        self.rows[7]['verdict_cache_key'] = 'different-object'
        with self.assertRaisesRegex(RuntimeError, 'receipt key differs'):
            self.audit()

    def test_duplicate_triplet_still_rejects(self):
        self.archive()
        self.archive('duplicate.tar.gz')
        with self.assertRaisesRegex(RuntimeError, 'duplicate scoped load'):
            self.audit()

    def test_missing_triplet_still_rejects(self):
        with self.assertRaisesRegex(RuntimeError, 'missing scoped load'):
            self.audit()

    def test_changed_archived_verdict_still_rejects(self):
        self.archive(rc=1)
        with self.assertRaisesRegex(RuntimeError, 'named-body evidence differs'):
            self.audit()

    def test_real_parser_reconstructs_rejection_checked_in_another_load(self):
        self.evidence.stop()
        import run
        self.runner = run
        self.rows[7].update(id=7, function='root_a', compiled=True,
                            admitted=False, own_body_verdict='rejected',
                            own_body_evidence={'verdict': 'rejected'})
        self.rows[8] = dict(id=8, function='root_b', compiled=True,
                            admitted=False, own_body_verdict='not_checked',
                            verdict_cache_key=self.rows[7]['verdict_cache_key'])
        inputs = scoped.read(self.raw / 'verdict-cache-inputs.json.gz')
        inputs['objects']['8'] = inputs['objects']['7']
        inputs['object_protocols']['8'] = inputs['object_protocols']['7']
        scoped.packed(self.raw / 'verdict-cache-inputs.json.gz', inputs)
        with tarfile.open(self.raw / 'kvm' / 'cross-load.tar.gz', 'w:gz') as stream:
            for index, checked in [(7, 'other'), (8, 'root_a')]:
                parts = {'json': b'{"rc": 1}',
                         'verifier': f"Validating {checked}() func#1...\n0: R1 invalid mem access 'scalar'\n".encode(),
                         'libbpf': b'prog BPF program load failed'}
                for suffix, data in parts.items():
                    info = tarfile.TarInfo(f'{index}.{suffix}')
                    info.size = len(data)
                    stream.addfile(info, io.BytesIO(data))
        self.audit(ready=(7, 8))
        self.assertTrue(scoped.read(self.raw / 'audit.json.gz')['own_body_evidence_matches'])

    def test_copied_admission_without_an_archived_check_still_rejects(self):
        self.archive()
        self.rows[9] = dict(id=9, function='unsupported_admission', compiled=True,
                           admitted=True, own_body_verdict='admitted',
                           own_body_evidence={'verdict': 'admitted'})
        with self.assertRaisesRegex(RuntimeError, 'named-body evidence differs: 9'):
            self.audit()


if __name__ == '__main__':
    unittest.main()
