"""Host reporting controls; no compilation or KVM verdict is generated."""
import csv
import io
import gzip
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from admission_losses import measure, line, csv_parts
from evidence import render


class AdmissionLosses(unittest.TestCase):
    def row(self, name, admitted=False, closed=False, **extra):
        return dict(function=name, compiled=True, admitted=admitted,
            closure_complete=closed, own_body_verdict='admitted' if admitted else 'not_checked',
            verification='not_checked', verifier_class='btf_prototype',
            verifier_message="Caller passes invalid args into func7 ('real_function')", **extra)

    def losses(self):
        before = dict(admitted={'entry_stop', 'callee_blocked', 'keep'},
                      closure_complete={'entry_stop', 'callee_blocked', 'keep'})
        rows = [self.row('entry_stop'), self.row('callee_blocked', admitted=True),
                self.row('keep', admitted=True, closed=True), self.row('new_failure')]
        return measure(rows, before, 'results/prior', {'entry_stop'})

    def test_entry_stop_and_closure_only_loss_remain_distinct(self):
        data = self.losses()
        self.assertEqual(data['own_body_lost'], 1)
        self.assertEqual(data['closure_lost'], 2)
        self.assertEqual(data['closure_only_lost'], 1)
        self.assertEqual(data['busybox_closure_lost'], 1)
        rows = {row['function']:row for row in data['functions']}
        self.assertEqual(set(rows), {'entry_stop', 'callee_blocked'})
        self.assertEqual(rows['entry_stop']['owner'], 'V')
        self.assertEqual(rows['entry_stop']['own_body_verdict'], 'not_checked')
        self.assertIn('invalid args', rows['entry_stop']['diagnostic'])
        self.assertTrue(rows['entry_stop']['own_body_lost'])
        self.assertFalse(rows['callee_blocked']['own_body_lost'])
        self.assertEqual(rows['callee_blocked']['cause'], 'dependency closure incomplete')
        self.assertTrue(all(row['responsible_commit']=='' for row in rows.values()))
        self.assertIn('1 closure-only', line(data))

    def test_split_csv_retains_every_diagnostic_and_counts_utf8_bytes(self):
        data = self.losses()
        data['functions'] = [dict(data['functions'][0], function=f'function{n}',
            diagnostic='two lines\nwith quotes " and Unicode λ'*3) for n in range(6)]
        parts = csv_parts(data, 'wk-control', max_bytes=650)
        self.assertGreater(len(parts), 1)
        joined = []
        for text in parts.values():
            self.assertLessEqual(len(text.encode()), 650)
            self.assertNotIn('\r', text)
            joined += list(csv.DictReader(io.StringIO(text)))
        self.assertEqual([row['function'] for row in joined], [f'function{n}' for n in range(6)])
        self.assertTrue(all(row['diagnostic']==data['functions'][0]['diagnostic'] for row in joined))

    def test_evidence_links_named_extracts_and_keeps_small_count_csv(self):
        data = self.losses()
        text, counts = render('wk-control', {'summary.json.gz':dict(
            denominator=4, compiled=4, admitted=2, closure_complete=1,
            admission_losses=data)})
        self.assertIn('[part 1](wk-control-losses-01.csv)', text)
        self.assertIn('closure-only loss keeps its own-body admission', text)
        rows = list(csv.DictReader(io.StringIO(counts)))
        self.assertEqual(next(row['value'] for row in rows
            if row['metric']=='closure_only_lost'), '1')
        self.assertTrue(any(row['scope']=='loss cause / triage owner V' for row in rows))

    def test_no_losses_produces_no_additional_extract(self):
        before=dict(admitted={'keep'}, closure_complete={'keep'})
        data=measure([self.row('keep', admitted=True, closed=True)], before, 'results/prior')
        self.assertEqual(data['functions'], [])
        self.assertEqual(line(data), '')
        self.assertEqual(csv_parts(data, 'wk-control'), {})

    def test_missing_dependency_does_not_assign_the_callers_verifier_lane(self):
        row = self.row('blocked', dependency_status='dependency not compiled')
        before = dict(admitted={'blocked'}, closure_complete={'blocked'})
        loss = measure([row], before, 'results/prior')['functions'][0]
        self.assertEqual(loss['cause'], 'dependency not compiled')
        self.assertEqual(loss['owner'], 'P/U/V/SC (callees)')
        self.assertEqual(loss['own_body_verdict'], 'not_checked')
        self.assertEqual(loss['responsible_commit'], '')

    def test_lost_compilation_keeps_compiler_cause_and_own_body_state(self):
        before=dict(admitted={'old_success'}, closure_complete={'old_success'})
        row=dict(function='old_success', compiled=False, admitted=False,
            closure_complete=False, own_body_verdict='not_compiled',
            compiler_stage='codegen', compiler_cause='codegen: unimplemented opcode',
            compiler_diagnostic='LLVM ERROR: unimplemented opcode: fence')
        data=measure([row], before, 'results/prior')
        loss=data['functions'][0]
        self.assertTrue(loss['own_body_lost'] and loss['closure_lost'])
        self.assertEqual(loss['own_body_verdict'], 'not_compiled')
        self.assertEqual(loss['cause'], 'codegen: unimplemented opcode')
        self.assertEqual(loss['owner'], 'U')
        self.assertEqual(loss['diagnostic'], row['compiler_diagnostic'])

    def test_publication_selects_named_csv_with_analysis_and_archive_rebuild(self):
        import evidence
        from retention import preserve_metadata
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); run=root/'results/wk-host-control'; run.mkdir(parents=True)
            summary=dict(diagnostic=False, compiled=4, admitted=2, closure_complete=1,
                         admission_losses=self.losses())
            (run/'summary.json.gz').write_bytes(gzip.compress(json.dumps(summary).encode()))
            (run/'per-function.jsonl.gz').write_bytes(gzip.compress(b'{}\n'))
            with patch.object(evidence, 'ROOT', root), patch('publication.submit', return_value=True) as submit:
                evidence.publish(run.parent, [run])
            paths=submit.call_args.args[1]
            expected='docs/history/wk-runs/wk-host-control-losses-01.csv'
            self.assertIn(expected, paths)
            records=list(csv.DictReader(io.StringIO((root/expected).read_text())))
            self.assertEqual(len(records), 2)
            self.assertTrue(all(row['responsible_commit']=='' for row in records))
            history=run.parent/'wk-history'; history.mkdir()
            preserve_metadata(run, history)
            archived=evidence.metadata(run.parent, run.parent/(run.name+'.tar.gz'))
            self.assertEqual(archived['summary.json.gz']['admission_losses'], summary['admission_losses'])
            rebuilt=csv_parts(archived['summary.json.gz']['admission_losses'], run.name)
            self.assertEqual(rebuilt['wk-host-control-losses-01.csv'], (root/expected).read_text())


if __name__ == '__main__': unittest.main()
