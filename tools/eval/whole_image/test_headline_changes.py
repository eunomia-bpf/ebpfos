"""Named transitions preserve the observed withdrawal and concurrent gains."""
from pathlib import Path
import unittest
import headline_changes as change

ROOT=Path(__file__).resolve().parents[3]


class HeadlineChanges(unittest.TestCase):

    def test_identical_refresh_does_not_erase_the_last_change(self):
        a=dict(reference='old',ledger=[dict(function='a',observed_compiled_entry=False,evidence_sources='P-old')],sources=[])
        b=dict(reference='new',ledger=a['ledger']+[dict(function='b',observed_compiled_entry=True,evidence_sources='U-new')],sources=[])
        result=change.recent_changes(b['ledger'],b['sources'],[],[b,dict(b,reference='duplicate'),a])
        self.assertEqual(len(result['rounds']),1)
        self.assertEqual(result['rounds'][0]['linked_gained'],1)
        self.assertEqual(result['rounds'][0]['witnesses_gained'],1)

    def test_equal_counts_do_not_hide_an_added_and_removed_function(self):
        def snapshot(name):
            return dict(reference=name,ledger=[dict(function=name,observed_compiled_entry=True,evidence_sources='RT-source')],sources=[])
        a,b=snapshot('a'),snapshot('b')
        result=change.recent_changes(b['ledger'],[],[],[a])
        row=result['rounds'][0]
        self.assertEqual((row['linked_gained'],row['linked_lost'],row['witnesses_gained'],row['witnesses_lost']),(1,1,1,1))

    def test_an_independent_new_receipt_is_not_assigned_an_old_context_loss(self):
        before=dict(reference='before',ledger=[dict(function='body',observed_compiled_entry=True,
                    evidence_sources='U-fresh')],sources=[dict(source_id='U-fresh',lane='U')])
        after=dict(reference='after',ledger=[],sources=[])
        old=[dict(function='body',source_id='P-old',withdrawal_source='old context rule')]
        result=change.differences(before,after,old)
        self.assertEqual({r['responsible_lane']for r in result},{'U'})
        self.assertTrue(all('entry-context tightening'not in r['reason']for r in result))
