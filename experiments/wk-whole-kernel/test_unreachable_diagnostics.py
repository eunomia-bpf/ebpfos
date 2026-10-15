"""A structural exit failure precedes all instruction-budget accounting."""
import unittest
from verifier_diagnostics import verifier_failure,classify
from report import owner

class UnreachableDiagnostics(unittest.TestCase):
    def test_both_measured_layouts_keep_the_structural_diagnostic(self):
        for functions in ['func#0 @0\nfunc#1 @4\n','func#0 @0\nfunc#1 @6\nfunc#2 @25\nfunc#3 @27\n']:
            error='last insn is not an exit or jmp'
            text=functions+error+'\nprocessed 0 insns (limit 1000000) max_states_per_insn 0\n'
            self.assertEqual(verifier_failure(text),(error,None))
            self.assertEqual(classify(error),'instruction')
            self.assertEqual(owner('instruction: '+error,[]),'U')

    def test_statistics_alone_do_not_claim_an_exhausted_budget(self):
        for processed in [0,19,999999]:
            self.assertEqual(classify(f'processed {processed} insns (limit 1000000)'),'no_diagnostic')

    def test_real_exhausted_budget_retains_its_category(self):
        for processed in [1000000,1000001]:
            self.assertEqual(classify(f'processed {processed} insns (limit 1000000)'),'verifier_limit')
        self.assertEqual(classify('BPF program is too large. Processed 1000001 insn'),'verifier_limit')

if __name__=='__main__':unittest.main()
