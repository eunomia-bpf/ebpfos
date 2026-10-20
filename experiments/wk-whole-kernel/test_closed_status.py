import unittest
from closed_status import page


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
        rows = [line for line in text.splitlines() if line.startswith('| cause ')]
        self.assertEqual(len(rows), 20)
        self.assertTrue(rows[0].startswith('| cause 0 | 100 |'))
        self.assertTrue(rows[-1].startswith('| cause 19 | 81 |'))
        self.assertTrue(all('`first`, `second`, `third`' in row for row in rows))
        self.assertNotIn('fourth', text)
        self.assertLessEqual(len(text.splitlines()), 40)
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


if __name__ == '__main__':
    unittest.main()
