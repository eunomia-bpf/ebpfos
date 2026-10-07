import unittest
from time_arithmetic_state_review import expected, review, MAX


class ArithmeticReview(unittest.TestCase):
    def test_carry_at_limit_is_distinct_from_overflow(self):
        self.assertEqual(expected(0,3)[7:9],(MAX,999999998))
        self.assertEqual(expected(0,4)[7:9],(MAX,0))

    def test_s64_min_uses_nonnegative_nanosecond_remainder(self):
        words=expected(1,8)
        self.assertEqual(words[3],(-9223372037)&((1<<64)-1))
        self.assertEqual(words[4],145224192)
        self.assertEqual(words[10],1<<63)

    def test_wrong_saturation_word_in_matching_arms_is_detected(self):
        rows=[]
        for mode in range(2):
            for seed in range(512):
                words=list(expected(mode,seed))
                if (mode,seed)==(0,4):words[8]=999999998
                rows.append(f'CASE {mode} {seed} '+' '.join(map(str,words)))
        text='\n'.join(rows)
        with self.assertRaisesRegex(ValueError,'integer oracle: 0/4'):
            review(text,text)


if __name__=='__main__':unittest.main()
