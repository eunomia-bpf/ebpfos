import unittest
import population_state_review as population
import page_state_review as page


class StateReview(unittest.TestCase):
    def test_zero_range_and_extra_bitmap_tail_are_preserved(self):
        words=population.expected(1,0)
        self.assertEqual(words[2:6],((1<<64)-1,)*4)
        self.assertEqual(words[29],(1<<64)-1)
        self.assertEqual(words[38],0)

    def test_isolated_chunk_does_not_change_global_empty_total(self):
        ordinary=population.expected(0,259)
        isolated=population.expected(0,387)
        self.assertEqual(ordinary[9],2000+259+129)
        self.assertEqual(isolated[9],2000+387)

    def test_equal_arms_do_not_hide_wrong_population_counter(self):
        rows=[]
        for mode in range(2):
            for seed in range(512):
                words=list(population.expected(mode,seed))
                if (mode,seed)==(0,259):words[8]+=1
                rows.append(f'CASE {mode} {seed} '+' '.join(map(str,words)))
        text='\n'.join(rows)
        with self.assertRaisesRegex(ValueError,'bitmap/count oracle: 0/259'):
            population.review(text,text)

    def test_equal_arms_do_not_hide_damage_to_source_page(self):
        rows=[]
        for mode in range(2):
            for seed in range(512):
                words=list(page.expected(mode,seed))
                if (mode,seed)==(1,0):words[-1]^=1
                rows.append(f'CASE {mode} {seed} '+' '.join(map(str,words)))
        text='\n'.join(rows)
        with self.assertRaisesRegex(ValueError,'array oracle: 1/0'):
            page.review(text,text)


if __name__=='__main__':unittest.main()
