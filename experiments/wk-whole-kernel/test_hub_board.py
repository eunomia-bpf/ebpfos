import unittest
from hub_board import HUBS, START, merge


class HubBoard(unittest.TestCase):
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
