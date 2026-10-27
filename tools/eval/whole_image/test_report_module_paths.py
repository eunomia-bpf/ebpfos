"""A private cached tools package must not redirect final census reporting."""
import contextlib
import gzip
import io
import json
from pathlib import Path
import shutil
import sys
import tempfile
from types import ModuleType, SimpleNamespace
import unittest
from unittest.mock import patch

from tools.eval.whole_image import link_entries


class ReportModulePaths(unittest.TestCase):
    def test_completed_report_uses_local_helpers_with_private_modules_cached(self):
        base = Path('/var/tmp/ebpfos-wk/report-module-controls')
        base.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=base) as directory:
            root = Path(directory)
            code = root/'tools/eval/whole_image'
            code.mkdir(parents=True)
            for name in ('tiers.py', 'link_headline.py'):
                shutil.copyfile(link_entries.CODE/name, code/name)
            here = root/'experiments/wk-whole-kernel'
            (here/'link-census').mkdir(parents=True)
            (root/'native.csv').write_text('metric,value\nwhole_image_relinkable,3\n')
            (here/'link-census/current.csv').write_text(
                'census_date,verified_ebpf_running,native_source,source,scope\n'
                f'2026-10-24,1,native.csv,{root}/missing-prior.gz,fixture\n')
            (here/'STATUS.md').write_text(
                'Whole image: fixture old count\n\nSource tier: fixture source retained.\n\nStudy retained.\n')
            source = root/'source'
            source.mkdir()
            rows = [dict(id=i, function=f'fixture_{i}', compiled=False,
                         compiler_stage='fixture', compiler_message='host fixture')
                    for i in range(20965)]
            with gzip.open(source/'per-function.jsonl.gz', 'wt') as stream:
                for row in rows:
                    stream.write(json.dumps(row)+'\n')
            out = root/'out'
            out.mkdir()
            args = SimpleNamespace(out=out, report=root/'report', source_run=source,
                                   kernel_build=root/'image', jobs=1, diagnostic=False)
            def wrong_helper(*args, **kwargs):
                raise FileNotFoundError('cached private snapshot has no current.csv')
            private_tiers = ModuleType('private_tiers')
            private_tiers.project = wrong_helper
            private_headline = ModuleType('private_headline')
            private_headline.headline = wrong_helper
            private_headline.completed_status = wrong_helper
            publisher = ModuleType('publication')
            publications = []
            publisher.submit = lambda *a, **k: publications.append((a, k))
            with patch.object(link_entries, 'ROOT', root), \
                    patch.object(link_entries, 'HERE', here), \
                    patch.object(link_entries, 'CODE', code), \
                    patch.object(link_entries, 'failure_clusters', return_value=[]), \
                    patch.dict(sys.modules, {
                        'tools.eval.whole_image.tiers': private_tiers,
                        'tools.eval.whole_image.link_headline': private_headline,
                        'publication': publisher}), \
                    contextlib.redirect_stdout(io.StringIO()):
                result = link_entries.finish(args, rows, [], [])
            self.assertEqual(result['total'], 20965)
            self.assertEqual(result['verified_linked'], 0)
            text = (here/'STATUS.md').read_text()
            self.assertTrue(text.startswith('Whole image: 0/20,965'))
            self.assertEqual(text.split('\n\n')[1], 'Source tier: fixture source retained.')
            self.assertIn('Study retained.', text)
            self.assertTrue((args.report/'tiers/results.csv').is_file())
            self.assertEqual(len(publications), 1)


if __name__ == '__main__':
    unittest.main()
