import unittest
from first_stop import compare

class FirstStopTests(unittest.TestCase):
    def row(self,name,compiled=True,admitted=False,own='rejected',cause='pointer',position=10):
        return dict(function=name,compiled=compiled,admitted=admitted,own_body_verdict=own,
                    cause=cause,verifier_instruction=position)
    def test_changed_instruction_numbers_do_not_establish_progress(self):
        a=self.row('a');b=self.row('a',position=100)
        records,counts,classes=compare({'a':a},{'a':b},lambda r:r['cause'])
        self.assertEqual(counts,{'position changed; direction unestablished':1})
        self.assertEqual(classes,[])
        self.assertEqual(records[0]['current_instruction'],100)
    def test_compiler_advance_and_admission_loss_remain_distinct(self):
        before={'a':self.row('a',compiled=False,own='not_compiled',cause='abi'),
                'b':self.row('b',admitted=True)}
        after={'a':self.row('a',own='not_checked',cause='binding'),
               'b':self.row('b',cause='pointer')}
        _,counts,classes=compare(before,after,lambda r:r['cause'])
        self.assertEqual(counts,{'advanced phase':1,'regressed':1})
        self.assertEqual(classes,[dict(previous_phase='compiler',previous_cause='abi',functions=1)])
    def test_new_admission_and_changed_class_are_not_conflated(self):
        before={'a':self.row('a'),'b':self.row('b')}
        after={'a':self.row('a',admitted=True),'b':self.row('b',cause='bounds')}
        _,counts,_=compare(before,after,lambda r:r['cause'])
        self.assertEqual(counts,{'newly admitted':1,'changed stop; direction unestablished':1})
    def test_missing_root_refuses_a_partial_comparison(self):
        with self.assertRaises(ValueError):compare({'a':self.row('a')},{},lambda r:r['cause'])
if __name__=='__main__':unittest.main()
