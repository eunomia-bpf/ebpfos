import unittest
import csv
import io
from closed_status import page, table


class ClosedPage(unittest.TestCase):
    def summary(self):
        return dict(raw='results/wk-example', measured=20965, compiled=100,
                    admitted=50, closure_complete=10,
                    clusters=[dict(cause=f'cause {i}', functions=100-i, owner='U',
                                   examples=['first', 'second', 'third', 'fourth'])
                              for i in range(25)])

    def identity(self):
        return dict(input={'linked-ir.bc': 'ir', 'vmlinux.btf': 'btf',
                           'image.bzImage': 'image'})

    def test_twenty_largest_causes_keep_order_and_examples(self):
        text = page(self.summary(), self.identity())
        rows = [r for r in csv.DictReader(io.StringIO(table(self.summary()))) if r['scope']=='first cause']
        self.assertEqual(len(rows), 20)
        self.assertEqual((rows[0]['metric'],rows[0]['value']),('cause 0','100'))
        self.assertEqual((rows[-1]['metric'],rows[-1]['value']),('cause 19','81'))
        self.assertTrue(all(row['examples']=='first; second; third' for row in rows))
        self.assertNotIn('fourth',table(self.summary()))
        self.assertIn('100/20,965 compiled', text)
        self.assertIn('50/20,965 own-body admitted', text)
        self.assertIn('10/20,965 closure-complete', text)
        self.assertIn('per-function.jsonl.gz', text)
        self.assertNotIn('native kfunc calls satisfy', text)

    def test_partial_is_explicit_and_matched_delta_retains_losses(self):
        summary = self.summary()
        summary.update(measured=8, previous='results/wk-before',
                       gradient_delta={'admitted': dict(net=-1, gained=2, lost=3)})
        text = page(summary, self.identity(), limit=True)
        self.assertIn('Diagnostic only: 8/20,965 measured', text)
        self.assertIn('admitted -1 (2 gained/3 lost)', text)
        self.assertIn('All-eBPF boot/BusyBox untested', text)
