"""Host regression for pin publication during a queued compiler build."""
import argparse
import csv
import json
from pathlib import Path
import runpy
import tempfile
import unittest

PREPARE = runpy.run_path(str(Path(__file__).with_name('prepare-unified-round.py')))['prepare']


class PreparedRound(unittest.TestCase):
    def test_cohort_survives_publication_and_kernel_build_is_reused(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / 'source'
            source.mkdir()
            cohort = source / 'cohort.tsv'
            cohort.write_text('function\tcalls\noriginal\t7\n')
            manifest = source / 'canonical.json'
            manifest.write_text(json.dumps({'cohort': 'original-pin',
                                           'functions': 'cohort.tsv',
                                           'image': str(source / 'image.bzImage')}))
            native = root / 'native'
            (native / 'build').mkdir(parents=True)
            (native / 'gitlink.txt').write_text('original-kernel\n')
            args = argparse.Namespace(out=root / 'raw', work=root / 'work',
                                      compiler=root / 'compiler', native_work=native,
                                      canonical_manifest=manifest, revision='HEAD')
            recipe = PREPARE(args)
            cohort.write_text('function\tcalls\nreplacement\t99\n')
            frozen = args.out / 'inputs/canonical.json'
            captured = json.loads(frozen.read_text())
            with (frozen.parent / captured['functions']).open() as stream:
                self.assertEqual(list(csv.DictReader(stream, delimiter='\t')),
                                 [{'function': 'original', 'calls': '7'}])
            commands = json.loads(Path(recipe['commands']).read_text())
            for phase in ('prepare', 'report'):
                command = dict(commands)[phase]
                self.assertEqual(command[command.index('--canonical-manifest') + 1], str(frozen))
            self.assertEqual((args.work / 'native/kernel-build').resolve(), native / 'build')
            self.assertEqual((native / 'kernel-revision.txt').read_text(), 'original-kernel\n')


if __name__ == '__main__':
    unittest.main()
