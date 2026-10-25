import gzip
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from object_closure import prior_proofs, published_rows, reusable, reused_readback


class ClosureReuse(unittest.TestCase):
    def fixture(self):
        verifier=b"actual named global success\n"
        recipe=dict(object='actual-ELF',image='image-A',btf='btf-A',loader='loader-A',protocol={})
        proof=dict(function='root',verdict_recipe=recipe,load_object_SHA256=recipe['object'],
                   verifier_SHA256=hashlib.sha256(verifier).hexdigest())
        return proof,recipe,dict(rc=0,stage='load'),verifier

    def test_identical_name_in_changed_epoch_cannot_borrow_closure(self):
        proof,recipe,load,verifier=self.fixture()
        self.assertTrue(reusable(proof,'root',recipe,load,verifier))
        for field in ['object','image','btf','loader','protocol']:
            changed=dict(recipe);changed[field]='changed'
            self.assertFalse(reusable(proof,'root',changed,load,verifier),field)
        self.assertFalse(reusable(proof,'another-root',recipe,load,verifier))

    def test_own_body_or_different_receipt_cannot_supply_complete_closure(self):
        proof,recipe,load,verifier=self.fixture()
        self.assertFalse(reusable(proof,'root',recipe,dict(rc=-22,stage='load'),verifier))
        self.assertFalse(reusable(proof,'root',recipe,dict(rc=0,stage='open'),verifier))
        self.assertFalse(reusable(proof,'root',recipe,load,b'different verifier receipt'))

    def test_diagnostic_capsules_do_not_become_prior_successes(self):
        with tempfile.TemporaryDirectory()as directory:
            source=Path(directory);folder=source/'call-free-closure';folder.mkdir()
            rows=[dict(function='failed',verdict_cache_key='same-name-only'),
                  dict(function='closed',verdict_cache_key='actual-recipe',LLVM=dict(root='actual'))]
            (folder/'proofs.json.gz').write_bytes(gzip.compress(json.dumps(rows).encode()))
            self.assertEqual(set(prior_proofs([source])),{('closed','actual-recipe')})

    def test_live_mutable_rows_cannot_extend_published_prefix(self):
        with tempfile.TemporaryDirectory()as directory:
            source=Path(directory);batch=source/'batches/0000';batch.mkdir(parents=True)
            (batch/'per-function.jsonl.gz').write_bytes(gzip.compress(b'{"function":"published"}\n'))
            (source/'per-function.jsonl.gz').write_bytes(gzip.compress(b'{"function":"unpublished"}\n'))
            snapshot=dict(batch=0,counts=dict(completed=1))
            (source/'stream-publication.json.gz').write_bytes(gzip.compress(json.dumps(snapshot).encode()))
            rows,actual=published_rows(source)
            self.assertEqual(rows,[dict(function='published')]);self.assertEqual(actual,snapshot)

    def test_cached_then_fresh_readbacks_share_the_measured_body_schema(self):
        import sys
        sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
        from runtime.measure.measurement import table,table_rows
        fresh=dict(function='fresh',closed_bodies=3,real_helpers=2,
                   result='independent LLVM replay agrees',new_compiler_calls=0,new_KVM_calls=0)
        with tempfile.TemporaryDirectory()as directory:
            table(Path(directory),'mixed',[reused_readback('cached',1),fresh])
            rows=table_rows(Path(directory),'mixed')
            self.assertEqual([(r['closed_bodies'],r['real_helpers'])for r in rows],[('2','1'),('3','2')])


if __name__=='__main__':unittest.main()
