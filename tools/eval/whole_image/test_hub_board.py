import unittest
import tempfile
from pathlib import Path
from unittest.mock import patch
import hub_board
from hub_board import HUBS, START, merge


class HubBoard(unittest.TestCase):
    def test_full_refresh_retains_measured_verifier_limit_caveat(self):
        from hub_board import preserve
        with tempfile.TemporaryDirectory() as directory:
            here = Path(directory)
            caveat = ('**Verifier limit caveat:** measured image uses 2048; '
                      'upstream parent uses 256. Complete module verification remains open.')
            (here/'STATUS.md').write_text('# Previous\n\n'+caveat+'\n')
            with patch('hub_board.HERE', here), patch('hub_board.execution_columns', side_effect=lambda text: text):
                refreshed = preserve('# Full refresh\n\nComplete-module verdict remains pending.\n')
                self.assertIn(caveat, refreshed.splitlines())
                self.assertEqual(preserve(refreshed).count(caveat), 1)

    def test_compaction_keeps_all_mandatory_rows_from_full_report(self):
        from report import page_clusters
        clusters=[dict(cause='cause '+str(n),functions=100-n,owner='U') for n in range(30)]
        text='# Batch\n\n| Normalized cause | Functions | Owner |\n|---|---:|---|\n'
        for row in page_clusters(clusters):
            label=row['cause'].replace('assembly: ','inline assembly: ',1) if row['cause'].startswith('assembly: ') else row['cause']
            text+=f'| {label} | {row["functions"]} | {row["owner"]} |\n'
        result=merge(text,dict(rows=[],note='Scoped board.'))
        self.assertIn('| dependency not compiled | 0 | P/U/V/SC (callees) |',result)
        self.assertIn('| inline assembly: inline asm | 0 | P/U |',result)
        self.assertIn('| codegen: unimplemented opcode | 0 | U |',result)
        self.assertNotIn('| cause 9 |',result)
        self.assertLess(result.index('| cause 8 |'),result.index('| dependency not compiled |'))

    def test_full_report_refresh_retains_latest_scoped_board_once(self):
        board = dict(rows=[dict(function=n, compiled=False,
                               own_body_verdict='not compiled', reason='real barrier') for n in HUBS],
                     note='Scoped evidence; full run pending.')
        full = '# Whole-image batch\n\nFull totals: 10/3/2.\n'
        old = merge(full, board)
        board['rows'][0].update(compiled=True, own_body_verdict='not checked', reason='callee not compiled')
        refreshed = merge(old, board)
        self.assertEqual(refreshed.count(START), 1)
        self.assertIn('Full totals: 10/3/2.', refreshed)
        self.assertIn('| `_copy_from_user` | yes | not checked | callee not compiled | P |', refreshed)
        self.assertEqual(merge(full, board), refreshed)

    def test_compaction_preserves_rank_and_explicit_opcode_zero(self):
        board = dict(rows=[], note='Scoped only.')
        text = '# Batch\n\n| Normalized cause | Functions | Owner |\n|---|---:|---|\n'
        text += '\n'.join(f'| cause {n} | {20-n} | U |' for n in range(19))
        text += '\n| codegen: unimplemented opcode | 0 | U |\n'
        result = merge(text, board)
        self.assertIn('| cause 0 | 20 | U |', result)
        self.assertNotIn('| cause 9 |', result)
        self.assertIn('| codegen: unimplemented opcode | 0 | U |', result)

    def test_compaction_keeps_measurement_labels_available_to_later_publishers(self):
        board = dict(rows=[], note='Scoped only.')
        text = '# Batch\n\n| Field | Value |\n|---|---|\n'
        text += '\n'.join(f'| field {n} | observed |' for n in range(32))
        text += ('\n\nFrozen checkpoint remains pending.\n\n'
                 'Active BusyBox `current`: compilation pending.\n\n'
                 'Scoped open boundary BusyBox: measured 78/1012.\n\n'
                 'Pending scoped BusyBox: next image running.\n\n'
                 'BusyBox worklist: full union and owner counts.\n\n'
                 'Cache bound: measured allocation below limit.\n')
        result = merge(text, board)
        lines = result.splitlines()
        self.assertTrue(any(line.startswith('Active BusyBox ') for line in lines))
        self.assertTrue(any(line.startswith('Scoped open boundary BusyBox:') for line in lines))
        self.assertTrue(any(line.startswith('Pending scoped BusyBox:') for line in lines))
        self.assertTrue(any(line.startswith('BusyBox worklist:') for line in lines))
        self.assertTrue(any(line.startswith('Cache bound:') for line in lines))
        self.assertNotIn('Frozen checkpoint remains pending. Scoped open', result)
        self.assertEqual(result.count(START), 1)

    def test_full_page_preserves_active_cohort_and_previous_result(self):
        with tempfile.TemporaryDirectory() as directory:
            here = Path(directory)
            active = 'Active BusyBox `current`: compiler pin; compilation pending.'
            measured = 'Scoped open boundary BusyBox: preceding measured result.'
            vfs = 'VFS core **fs/*.c (1,684 originals)**: one scoped measurement pending.'
            (here / 'STATUS.md').write_text('# Batch\n' + active + '\n' + measured + '\n' + vfs + '\n')
            with patch.object(hub_board, 'HERE', here):
                result = hub_board.preserve('# Batch\nNew full totals.\n')
                self.assertIn(active, result)
                self.assertIn(measured, result)
                self.assertIn(vfs, result)
                self.assertEqual(hub_board.preserve(result), result)

    def test_execution_headline_refresh_keeps_target_and_never_counts_fixtures(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);here=root/'experiments/wk-whole-kernel';here.mkdir(parents=True)
            extract=root/'docs/history/wk-runs/wk-runtime-progress-20261015/scopes.csv'
            extract.parent.mkdir(parents=True)
            extract.write_text('scope,entry_display,per_call_cost_against_native\n'
                'Target kernel/sched,3/827,not isolated\nBusyBox paths,19/1012,RT instrumented interval\n')
            target='Target **kernel/sched (827 originals)**: 518/139/92.'
            (here/'STATUS.md').write_text('# Batch\n'+target+'\n')
            with patch.object(hub_board,'HERE',here):
                first=hub_board.preserve('# Batch\nNew admission totals.\n')
                again=hub_board.preserve(first)
            self.assertEqual(first,again)
            self.assertEqual(first.count(hub_board.EXECUTION_START),1)
            self.assertIn(target,first)
            self.assertIn('| BusyBox paths | unmeasured | 19/1012 |',first)
            self.assertIn('zero real-entry credit',first)
            self.assertLess(first.index('Running at real entry'),first.index('New admission totals'))

    def test_new_published_scope_replaces_stale_execution_caption(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            here = root/'experiments/wk-whole-kernel'
            here.mkdir(parents=True)
            extract = root/'docs/history/wk-runs/wk-runtime-progress-20261015/scopes.csv'
            extract.parent.mkdir(parents=True)
            extract.write_text('scope,entry_display,per_call_cost_against_native,note\n'
                'Target kernel/sched,6/827; 103 active,-20 to 260 ns,102 active functions unchecked\n'
                'BusyBox paths,5/1012,-20 to 260 ns,\n')
            stale = ('# Batch\n'+hub_board.EXECUTION_START+'\n'
                '| Target kernel/sched | 12/827; 110 active | 0 to 120 ns |\n'
                'Old cohort caption.\n'+hub_board.EXECUTION_END+'\nAdmission counts.\n')
            with patch.object(hub_board, 'HERE', here):
                result = hub_board.execution_columns(stale)
                self.assertEqual(hub_board.execution_columns(result), result)
            self.assertIn('6/827; 103 active', result)
            self.assertIn('5/1012', result)
            self.assertIn('102 active functions unchecked', result)
            self.assertNotIn('12/827', result)
            self.assertNotIn('110 active', result)
            self.assertNotIn('Old cohort caption', result)

    def test_link_count_never_inferred_from_execution_or_admission(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            here = root/'experiments/wk-whole-kernel'
            here.mkdir(parents=True)
            extract = root/'docs/history/wk-runs/wk-runtime-progress-20261015/scopes.csv'
            extract.parent.mkdir(parents=True)
            extract.write_text('scope,linked_display,entry_display,per_call_cost_against_native\n'
                'Target kernel/sched,135/827,22 previously observed,unmeasured\n'
                'Whole image,,22 previously observed,unmeasured\n')
            with patch.object(hub_board, 'HERE', here):
                text = hub_board.execution_columns('# Batch\n251 own-body admissions.\n')
            self.assertIn('| Target kernel/sched | 135/827 | 22 previously observed |', text)
            self.assertIn('| Whole image | unmeasured | 22 previously observed |', text)
            self.assertNotIn('| Whole image | 251', text)
            self.assertLess(text.index('Linked in place'), text.index('251 own-body'))

    def test_full_refresh_preserves_on_demand_link_policy(self):
        with tempfile.TemporaryDirectory() as directory:
            here = Path(directory)
            policy = 'Linking: publish all newly verified functions at each switch point; native versions remain for unresolved entries.'
            (here/'STATUS.md').write_text('# Previous\n\n'+policy+'\n')
            with patch.object(hub_board, 'HERE', here), patch('hub_board.execution_columns', side_effect=lambda text: text):
                refreshed = hub_board.preserve('# Full refresh\n\nNew counts.\n')
                self.assertIn(policy, refreshed.splitlines())
                self.assertEqual(hub_board.preserve(refreshed).count(policy), 1)
