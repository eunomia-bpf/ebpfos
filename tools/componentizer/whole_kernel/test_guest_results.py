#!/usr/bin/env python3
"""Regression for case attribution during serial-console printk interleaving."""
from run import guest_admitted, guest_results


def main():
    # The observed KVM control lost the second BEGIN/OBJECT/loading-object
    # lines inside an RCU stall report. Its intact license line and RC identify
    # the second case; its pass must not be attached to the first rejection.
    raw = """F_CASE_BEGIN 11528__unit__closure
OBJECT /objects/11528__unit__closure.o
libbpf: loading object from /objects/11528__unit__closure.o
VERIFIER_LOG_BEGIN
R2 invalid mem access 'scalar'
VERIFIER_LOG_rcu: INFO: rcu_sched detected stalls
END
LOAD_RESULT -13
F_CASkernel printk spliced here
E_BEGIN 11531__unit
__closure
libbpf: license of /objects/11531__unit__closure.o is GPL
VERIFIER_LOG_BEGIN
processed 115 insns (limit 1000000)
VERIFIER_LOG_END
PROGRAM f_probe_entry PASS fd=6
LOAD_RESULT 0
F_CASE_RC 11531__unit__closure 0
F_CASE_END 11531__unit__closure
"""
    cases = guest_results(raw)
    assert "LOAD_RESULT -13" in cases["11528"]
    assert "LOAD_RESULT 0" not in cases["11528"]
    assert "LOAD_RESULT 0" in cases["11531"]
    assert "F_CASE_RC 11531__unit__closure 0" in cases["11531"]
    assert guest_admitted("11531", cases["11531"])
    assert not guest_admitted("11528", cases["11531"])
    assert not guest_admitted("11528", cases["11528"])
    print("PASS: printk-split case boundary does not attribute a later pass to an earlier rejection")


if __name__ == "__main__":
    main()
