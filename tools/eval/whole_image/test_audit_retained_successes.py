import unittest

from audit import saved_successes


class RetainedSuccessAudit(unittest.TestCase):
    def test_final_failure_retains_earlier_independent_success(self):
        earlier = "Func#2 ('callee') is safe for any args that match its prototype"
        final = "Validating caller() func#3...\nR1 invalid mem access 'scalar'\n"
        self.assertEqual(saved_successes(dict(rc=-13, retained_global_successes=[earlier]),
                                         final, lambda name: name), {'callee'})

    def test_unverified_assumption_cannot_supply_a_success(self):
        with self.assertRaises(AssertionError):
            saved_successes(dict(retained_global_successes=[
                "Func#2 ('callee') is global and assumed valid."]), '', lambda name: name)

    def test_decode_and_final_log_are_both_retained(self):
        success = "Func#1 ('encoded') is safe for any args that match its prototype"
        self.assertEqual(saved_successes({}, success, lambda name: 'source'), {'source'})
        self.assertEqual(saved_successes({}, success, lambda name: None), set())


if __name__ == '__main__':
    unittest.main()
