"""Host reporting controls; these fixtures are not execution evidence."""
import csv
import gzip
import io
import json
import re
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

from evidence import render
import report
from retention import preserve_metadata


class InputTransitions(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.results = self.root/'results'
        self.results.mkdir()
        self.identity = dict(input={'linked-ir.bc':'canonical-ir', 'source_btf':'source-types',
            'vmlinux.btf':'descriptor-old', 'image.bzImage':'image-old'},
            measurement_protocol=dict(verifier_log_level=2, section_layout='ordinary BPF sections'))
        self.before = [self.row(0, 'keep'), self.row(1, 'gain', compiled=False), self.row(2, 'loss')]
        self.after = [self.row(0, 'keep'), self.row(1, 'gain'), self.row(2, 'loss', admitted=False)]

    def row(self, index, name, compiled=True, admitted=True):
        admitted = compiled and admitted
        return dict(id=index, function=name, compiled=compiled, admitted=admitted,
            closure_complete=admitted, own_body_verdict='admitted' if admitted else 'not_checked',
            verification='admitted' if admitted else 'not_checked', shared_state_external=True)

    def write(self, folder, name, value):
        (folder/name).write_bytes(gzip.compress(json.dumps(value).encode()))

    def baseline(self, stamp='000001', identity=None, **extra):
        folder=self.results/('wk-20261009T'+stamp+'Z'); folder.mkdir()
        self.write(folder, 'identity.json.gz', identity or self.identity)
        self.write(folder, 'summary.json.gz', dict(diagnostic=False, raw=str(folder.relative_to(self.root)),
            compiled=2, admitted=2, closure_complete=2, **extra))
        with gzip.open(folder/'per-function.jsonl.gz', 'wt') as stream:
            for row in self.before: stream.write(json.dumps(row)+'\n')
        return folder

    def publish(self, identity, limit=0, verifier_note=None):
        folder=self.results/'wk-20261009T000010Z'; folder.mkdir()
        self.write(folder, 'identity.json.gz', identity)
        if verifier_note:
            self.write(folder, 'verifier-limitation.json.gz', verifier_note)
        inventory=[dict(id=str(row['id']), function=row['function'], callees='', indirect='0')
                   for row in self.after]
        with patch.object(report, 'ROOT', self.root), patch.object(report, 'HERE', self.root), \
             patch.object(report, 'idioms', return_value={}), \
             patch.object(report, 'refresh_failure_diagnostics'), \
             patch.object(report, 'enrich_compiler_failures'), \
             patch.object(report, 'failure_clusters', return_value=[]):
            summary=report.publish(folder, self.after, inventory, limit)
        with gzip.open(folder/'STATUS.md.gz', 'rt') as stream: page=stream.read()
        return summary, page

    def test_changed_image_retains_positive_and_negative_gradients_separately(self):
        self.baseline()
        # A newer benchmark is not the production baseline.
        self.baseline('000002', benchmark=True)
        identity=dict(self.identity, kernel_build='new-l1', input=dict(self.identity['input'],
            **{'image.bzImage':'image-new', 'vmlinux.btf':'descriptor-new'}))
        summary, page=self.publish(identity)
        self.assertNotIn('delta', summary)
        transition=summary['input_transition']
        self.assertEqual(transition['previous'], 'results/wk-20261009T000001Z')
        self.assertEqual(transition['gradient_delta'], {
            'compiled':dict(net=1, gained=1, lost=0),
            'admitted':dict(net=0, gained=1, lost=1),
            'closure_complete':dict(net=0, gained=1, lost=1)})
        losses=summary['admission_losses']
        self.assertEqual(losses['previous'], transition['previous'])
        self.assertEqual([row['function'] for row in losses['functions']], ['loss'])
        self.assertEqual(losses['own_body_lost'], 1)
        self.assertEqual(losses['closure_lost'], 1)
        self.assertEqual(losses['functions'][0]['responsible_commit'], '')
        self.assertIn('verifier context changed', page)
        self.assertIn('No isolated compiler-rule or kernel-effect attribution', page)
        self.assertNotIn('on the same IR/BTF/guest image:', page)
        self.assertLessEqual(len(page.splitlines()), 40)
        self.assertLessEqual(len(page.split()), 800)
        analysis, table=render('host-fixture', {'summary.json.gz':summary, 'identity.json.gz':identity})
        records=list(csv.DictReader(io.StringIO(table)))
        self.assertTrue(any(row['metric']=='admitted lost' and row['value']=='1' for row in records))
        self.assertTrue(any(row['metric']=='previous_image' and row['value']=='image-old' for row in records))
        self.assertTrue(any(row['metric']=='current_image' and row['value']=='image-new' for row in records))
        self.assertIn('not an isolated compiler-rule or kernel-effect measurement', analysis)
        self.assertLessEqual(len(table.encode()), 1_000_000)

    def test_same_image_retains_existing_comparable_delta(self):
        self.baseline()
        summary, page=self.publish(self.identity)
        self.assertEqual(summary['delta'],dict(compiled=1, admitted=0, closure_complete=0))
        self.assertNotIn('input_transition', summary)
        self.assertEqual(summary['admission_losses']['own_body_lost'], 1)
        self.assertIn('Delta versus wk-20261009T000001Z: compiled +1 (1 gained/0 lost)', page)

    def test_unknown_or_changed_canonical_source_is_excluded_after_archival(self):
        before=self.baseline()
        history=self.results/'wk-history'; history.mkdir()
        preserve_metadata(before, history)
        shutil.rmtree(before)
        canonical=report.canonical_source_inputs(self.identity)
        selected=report.previous_source_report(self.results, 'wk-20261009T000010Z', canonical)
        self.assertEqual(selected['raw'], 'results/wk-20261009T000001Z')
        for key in ('linked-ir.bc', 'source_btf'):
            with self.subTest(key=key):
                self.assertIsNone(report.previous_source_report(self.results,
                    'wk-20261009T000010Z', dict(canonical, **{key:'changed'})))
        missing=dict(input={k:v for k,v in self.identity['input'].items() if k!='source_btf'})
        self.assertIsNone(report.canonical_source_inputs(missing))
        self.baseline('000002', identity=missing)
        self.assertEqual(report.previous_source_report(self.results,
            'wk-20261009T000010Z', canonical)['raw'], 'results/wk-20261009T000001Z')

    def test_diagnostic_prefix_gets_no_context_delta(self):
        self.baseline()
        identity=dict(self.identity, input=dict(self.identity['input'], **{'image.bzImage':'new'}))
        summary, page=self.publish(identity, limit=3)
        self.assertNotIn('input_transition', summary)
        self.assertNotIn('admission_losses', summary)
        self.assertIn('Diagnostic only: 3/20,965 measured; full census pending', page)

    def test_known_image_limitation_survives_publication_and_compact_history(self):
        import evidence
        identity = dict(self.identity, kernel_build='l1-before-repair')
        note = dict(image=identity['input']['image.bzImage'],
                    text='Known unsafe qualified-global admissions; focused controls only.')
        # A running batch imported evidence for its early compiler checkpoint.
        # Its final publication must adopt the repaired stateless renderer.
        with patch.object(evidence, 'render', return_value=('stale renderer', '')):
            summary, page = self.publish(identity, verifier_note=note)
            analysis, table = evidence.render('host-fixture', {'summary.json.gz':summary, 'identity.json.gz':identity})
        self.assertIn(note['text'], page)
        self.assertEqual(summary['verifier_limitation'], note)
        self.assertLessEqual(len(page.splitlines()), 40)
        self.assertLessEqual(len(page.split()), 800)
        self.assertIn(note['text'], analysis)
        records = list(csv.DictReader(io.StringIO(table)))
        self.assertTrue(any(row['scope']=='known verifier limitation' and row['value']==note['image']
                            for row in records))
        folder = self.results/'wk-20261009T000010Z'
        history = self.results/'wk-history'; history.mkdir()
        preserve_metadata(folder, history)
        import tarfile
        with tarfile.open(history/(folder.name+'.tar.gz'), 'r:gz') as archive:
            with gzip.open(archive.extractfile('summary.json.gz'), 'rt') as stream:
                self.assertEqual(json.load(stream)['verifier_limitation'], note)

    def test_final_publication_refreshes_previously_imported_hub_compactor(self):
        import hub_board
        with patch.object(hub_board,'preserve',return_value='stale checkpoint compactor'):
            _,page=self.publish(self.identity)
        self.assertNotIn('stale checkpoint compactor',page)
        self.assertIn('Counts/top20 causes, owners/examples](STATUS.csv)',page)
        folder=self.results/'wk-20261009T000010Z'
        with gzip.open(folder/'STATUS.csv.gz', 'rt') as stream:
            records=list(csv.DictReader(stream))
        counts={row['metric']:row['value'] for row in records if row['scope']=='current census'}
        self.assertEqual(counts['compiled'],'3')
        self.assertEqual(counts['admitted'],'2')
        self.assertEqual(counts['closure_complete'],'2')
        self.assertFalse(any(row['scope']=='first cause' for row in records))

    def test_old_image_limitation_does_not_describe_repaired_image(self):
        identity = dict(self.identity, kernel_build='l1-repaired',
                        input=dict(self.identity['input'], **{'image.bzImage':'repaired-image'}))
        note = dict(image=self.identity['input']['image.bzImage'],
                    text='Known unsafe qualified-global admissions; focused controls only.')
        summary, page = self.publish(identity, verifier_note=note)
        self.assertNotIn(note['text'], page)
        self.assertNotIn('verifier_limitation', summary)

    def test_limitation_control_link_resolves_from_page_and_analysis(self):
        identity = dict(self.identity, kernel_build='l1-before-repair')
        target = self.root/'docs/history/wk-runs/focused-controls.md'
        target.parent.mkdir(parents=True)
        target.write_text('Saved focused controls.\n')
        (self.root/'experiments/wk-whole-kernel').mkdir(parents=True)
        note = dict(image=identity['input']['image.bzImage'], text=(
            'Known unsafe admissions; [controls/CSV]('
            '../../docs/history/wk-runs/focused-controls.md#cases). '
            '[external](https://example.org/controls) [local](#counts).'))
        summary, page = self.publish(identity, verifier_note=note)
        analysis, table = render('host-fixture', {'summary.json.gz':summary,
                                                 'identity.json.gz':identity})
        for document, directory in ((page, self.root/'experiments/wk-whole-kernel'),
                                    (analysis, target.parent)):
            link = re.search(r'\[controls/CSV\]\(([^)]+)\)', document).group(1)
            path, fragment = link.split('#')
            self.assertEqual((directory/path).resolve(), target.resolve())
            self.assertTrue((directory/path).is_file())
            self.assertEqual(fragment, 'cases')
            self.assertIn('[external](https://example.org/controls) [local](#counts)', document)
        self.assertEqual(summary['verifier_limitation'], note)
        records = list(csv.DictReader(io.StringIO(table)))
        self.assertTrue(any(row['scope']=='known verifier limitation' and
                            row['metric']=='text' and row['value']==note['text']
                            for row in records))
