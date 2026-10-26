"""Keep observed entry-pointer and destination refusals out of 'other'."""
import unittest

from verifier_diagnostics import classify, verifier_failure


class RegisterContractDiagnostics(unittest.TestCase):
    def test_retained_object_and_frame_pointer_requirements(self):
        for diagnostic in [
            'R1 type=map_value expected=ptr_, trusted_ptr_, rcu_ptr_',
            'R2 type=map_value expected=ptr_, trusted_ptr_, rcu_ptr_',
            'R1 type=trusted_ptr_or_null_ expected=ptr_, trusted_ptr_, rcu_ptr_',
            'R1 type=untrusted_ptr_ expected=ptr_, trusted_ptr_, rcu_ptr_',
            'R4 type=scalar expected=fp',
        ]:
            log = '21: (85) call pc+2\n' + diagnostic + '\nprocessed 22 insns (limit 1000000)\n'
            self.assertEqual(verifier_failure(log), (diagnostic, 21))
            self.assertEqual(classify(diagnostic), 'pointer_provenance')

    def test_destination_permission_does_not_become_option_F(self):
        for diagnostic in ['pointer store: destination is not writable',
                           'R1 cannot write into rdonly_untrusted_mem']:
            self.assertEqual(classify(diagnostic), 'memory_write_authority')
        self.assertEqual(classify('pointer store: field authority missing for func#1 type=23 off=4 size=4'),
                         'field_authority')

    def test_variable_offset_is_an_address_bound(self):
        self.assertEqual(classify('R2 is ptr_bpf_idmap invalid variable offset: off=4, var_off=(0x0; 0x1ff8)'),
                         'offset_bounds')

    def test_unrelated_register_and_optional_notes_stay_distinct(self):
        self.assertEqual(classify('R1 type=fp expected=scalar'), 'other')
        self.assertEqual(classify('arg#0 pointer type STRUCT clocksource must point to scalar, or struct with scalar'),
                         'btf_prototype')
        diagnostic = 'pointer store: destination is not writable'
        log = ('arg#0 type tag is not supported in static functions\n'
               '7: (7b) *(u64 *)(r1 +0) = r2\n' + diagnostic + '\n')
        self.assertEqual(verifier_failure(log), (diagnostic, 7))


if __name__ == '__main__':
    unittest.main()
