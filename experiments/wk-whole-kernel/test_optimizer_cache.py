"""Late-rule invalidation must preserve upstream results and O2 callbacks."""
from pathlib import Path
from types import SimpleNamespace
import tempfile
import unittest
from unittest.mock import patch

from cache import Cache
from compile_results import CompileResults
import run
from pipeline import optimizer_stages


class OptimizerDependencies(unittest.TestCase):
    def test_live_pipeline_refines_source_before_type_and_abi_lowering(self):
        with patch.object(run, 'FROZEN_STAGES', None):
            names = [name for name, _, _ in run.stages(None, None, None)]
        self.assertLess(names.index('assembly'), names.index('optimize'))
        self.assertLess(names.index('optimize'), names.index('memory-lowering'))
        self.assertLess(names.index('memory-lowering'), names.index('refine'))
        self.assertLess(names.index('refine'), names.index('types'))
        self.assertLess(names.index('types'), names.index('assembly-requirements'))

    def test_late_rule_keeps_earlier_keys_but_callback_changes_do_not(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            cache = Cache(root/'cache', root/'result')
            self.addCleanup(cache.close)
            cache.context = {'canonical': 'fixed'}
            stages = optimizer_stages()
            for name in {'opt-18', 'llc-18', *[p+'.so' for _, plugins, _ in stages for p in plugins]}:
                (root/name).write_text(name)
            runner = SimpleNamespace(CACHE=cache, stages=lambda *_: stages,
                                     environment=lambda: {})
            with patch('compile_results.shutil.which', side_effect=lambda name: str(root/name)):
                original = CompileResults(runner, root).prefixes
                refine = next(i for i, (stage, _, _) in enumerate(stages) if stage == 'refine')
                for name in ['loop-counts', 'tables', 'identities']:
                    path = root/(name+'.so'); before = path.read_bytes()
                    path.write_bytes(before+b' changed actual artifact')
                    changed = CompileResults(runner, root).prefixes
                    self.assertEqual(changed[:refine], original[:refine])
                    self.assertTrue(all(a != b for a, b in zip(changed[refine:], original[refine:])))
                    path.write_bytes(before)
                optimizer = next(i for i, (stage, _, _) in enumerate(stages) if stage == 'optimize')
                for name in ['returns', 'memory', 'cttz']:
                    path = root/(name+'.so'); before = path.read_bytes()
                    path.write_bytes(before+b' changed actual callback')
                    changed = CompileResults(runner, root).prefixes
                    self.assertEqual(changed[:optimizer], original[:optimizer])
                    self.assertTrue(all(a != b for a, b in zip(changed[optimizer:], original[optimizer:])))
                    path.write_bytes(before)


if __name__ == '__main__':
    unittest.main()
