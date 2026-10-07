import unittest
from queue_state_review import expected, review


def logs(change=None, omit=None):
    rows=[]
    for order in range(2):
        for seed in range(512):
            if (order,seed)==omit: continue
            values=list(expected(seed))
            if change and (order,seed)==(0,0): change(values)
            rows.append(f'CASE {order} {seed} '+' '.join(map(str,values)))
    return '\n'.join(rows)


class QueueReports(unittest.TestCase):
    def test_complete_shared_constructor_selection(self):
        result=review(logs(),logs())
        self.assertEqual(result['paired_cases'],1024)
        self.assertEqual(result['shared_source_selections'],2)

    def test_common_mode_lock_and_padding_corruption(self):
        for index,bit in ((2,1),(2,1<<32),(3,1<<32),(5,1)):
            def change(row): row[index]^=bit
            corrupted=logs(change)
            with self.assertRaisesRegex(ValueError,'disagree'): review(corrupted,corrupted)

    def test_common_mode_self_link_failure(self):
        for index in (0,1,4):
            def change(row): row[index]^=1
            corrupted=logs(change)
            with self.assertRaisesRegex(ValueError,'disagree'): review(corrupted,corrupted)

    def test_missing_or_differing_case(self):
        with self.assertRaisesRegex(ValueError,'missing or differing'):
            review(logs(omit=(1,511)),logs(omit=(1,511)))
        with self.assertRaisesRegex(ValueError,'missing or differing'):
            review(logs(),logs(lambda row:row.__setitem__(0,1)))


if __name__=='__main__': unittest.main()
