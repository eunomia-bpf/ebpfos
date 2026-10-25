"""Named transitions preserve the observed withdrawal and concurrent gains."""
from pathlib import Path
import unittest
import headline_changes as change

ROOT=Path(__file__).resolve().parents[3]


class HeadlineChanges(unittest.TestCase):
    def test_actual_context_withdrawal_and_p_record_gains_are_separate(self):
        import linked_coverage as coverage
        old=change.published_snapshot(str(ROOT),'825bcd7dc')
        lost=change.published_snapshot(str(ROOT),'0d3219f67')
        new=change.published_snapshot(str(ROOT),'fdcf6003f')
        withdrawals=[dict(function=n,source_id=source,withdrawal_source=r['source'])
                     for source,values in coverage.context_source_withdrawals().items() for n,r in values.items()]
        result=change.recent_changes(new['ledger'],new['sources'],withdrawals,[new,lost,old])
        latest,previous=result['rounds']
        self.assertEqual((latest['before_linked'],latest['after_linked'],latest['linked_gained'],latest['linked_lost']),(3526,3536,10,0))
        self.assertEqual((previous['linked_gained'],previous['linked_lost'],previous['witnesses_lost']),(0,46,14))
        self.assertTrue(all(r['responsible_lane']=='P/SC' and r['category']=='recount' for r in result['events']if r['change']=='lost'))
        self.assertIn('−46 links/−14 witnesses',change.status_line(result))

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


if __name__=='__main__':
    unittest.main()
