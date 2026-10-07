"""Full differential inputs and post-state; partial fixture output gets no credit."""
import importlib.util
from pathlib import Path
import unittest
spec=importlib.util.spec_from_file_location('source_closure',Path(__file__).with_name('run-source-closure.py'))
runner=importlib.util.module_from_spec(spec);spec.loader.exec_module(runner)

class Outputs(unittest.TestCase):
    def test_complete_source_inputs_and_every_state_word(self):
        log='CASE 0 0 1\nCASE 1 0 0\n'
        states=''.join('STATE '+str(i)+' 0 '+' '.join(['0000000000000000']*40)+'\n' for i in range(2))
        self.assertEqual(runner.compare_runs(log+states,log+states,[1,1],True),2)
        for broken in [log+states.rsplit(' ',1)[0],(log+states).replace('CASE 1 0 0','CASE 1 1 0'),
                       (log+states).replace('0000000000000000','0000000000000001',1)]:
            with self.assertRaises(ValueError):runner.compare_runs(log+states,broken,[1,1],True)
    def test_duplicate_or_absent_input_cannot_hide_in_equal_logs(self):
        for log in ['CASE 0 0 1\n','CASE 0 0 1\nCASE 0 0 1\n']:
            with self.assertRaises(ValueError):runner.compare_runs(log,log,[1,1],False)
    def test_context_state_must_be_complete_even_when_both_logs_agree(self):
        log='CASE 0 0 1\nSTATE 0 0 0000000000000000\n'
        with self.assertRaises(ValueError):runner.compare_runs(log,log,[1,0],True)

if __name__=='__main__':unittest.main()
