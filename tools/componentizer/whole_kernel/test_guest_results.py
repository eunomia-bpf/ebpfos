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
    # Actual matching-image control: the same ELF passed in both arms, but
    # two boot clocksource messages split the successful PROGRAM status.
    status = """PROGRAM ftsc: Refined TSC clocksource calibration: 2199.954 MHz
_probe_entry PASclocksource: tsc: mask: 0xffffffffffffffff max_cycles: 0x1fb6074d1bf, max_idle_ns: 440795245422 ns
S fd=6
LOAD_RESULT 0
F_CASE_RC 1347__unit__closure 0
"""
    assert guest_admitted("1347", status)
    assert not guest_admitted("1348", status)
    assert not guest_admitted("1347", status.replace("LOAD_RESULT 0", "LOAD_RESULT -13"))
    assert not guest_admitted("1347", status.replace("S fd=6", "S fd=-1"))
    assert not guest_admitted("1347", status.replace("F_CASE_RC 1347__unit__closure 0", "F_CASE_RC 1347__unit__closure 1"))
    assert not guest_admitted("1347", "LOAD_RESULT 0\nF_CASE_RC 1347__unit__closure 0\n")
    # The matching-image boot message also joined a successful RC record.
    assert guest_admitted("1347", status.replace(
        "F_CASE_RC 1347__unit__closure 0\n",
        "F_CASE_RC 1347__unit__closure 0clocksource: Switched to clocksource tsc\n"))
    assert not guest_admitted("1347", status.replace(
        "F_CASE_RC 1347__unit__closure 0\n",
        "F_CASE_RC 1347__unit__closure 0unexpected output\n"))
    print("PASS: printk-split boundaries retain case attribution; split PROGRAM status retains FD and load checks")


if __name__ == "__main__":
    main()
