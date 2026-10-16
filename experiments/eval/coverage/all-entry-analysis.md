# Every installed entry: coverage during actual workloads

Raw: `results/ev-eval-20261016-02/counts/`. Two separate four-vCPU/2-GiB KVM
guests run native Linux and the current 185-entry set, including SCH's new
`schedule_preempt_disabled`. The same Linux 7.1.8 image and TSC clock are used.
[Every original and count](all-entries.csv), [measurement phases](phases.csv),
[all follow-up guest identities](followup-identity.csv).

All 185 native entries and both copies of all 185 compiled exports accept the
same removable fentry counter. Fixed workloads observe **55 installed entries,
including 25 scheduler originals**. The first compiled version observes 55/25,
the second 54/24; their union is 55/25, as in the separate native guest. The
installed set contains **144/827 scheduler originals (17.41%)**. Instrumentation
now covers the whole installed set; the increase over the first experiment's
15 observed scheduler originals is measurement coverage, not new admission.
No scheduler source file is complete.

The counter reads no source arguments and writes only a shared diagnostic
map. Phase 0 covers setup and publication, phase 1 concurrent workload
intervals, phase 2 only fixed-work command intervals, and phase 3 native
recovery after rollback. Source calls caused while the controller publishes
an update are excluded from phase 2. Kernel background activity within a
workload interval is still included; these counts do not identify the exact
userspace cause of each call. The separate CPU/function/version counters
record all reached events rather than a first-2,048 timing window. The 555
counter-program recursion-miss readbacks are all zero. This is finite tracing
evidence, not proof that no possible event can be lost.

`cputime_adjust` receives **400,944 fixed-work calls in each compiled version**;
the native run records 801,888. Ordinary `getrusage` calls, not a function test
driver, cause the new accounting load. The observed set also includes real
VFS, memory, timer, RCU, signal and x86 entries. All unobserved originals remain
explicit zero measured counts. Inlined native bodies and independent copies
of compiled callees inside other components are outside this entry census.

These are partial replacements of native Linux under the current authorized
boundary. The execution image retains its historical 2,048-subprogram cap
versus upstream 256; this is not an upstream-budget admission or whole-kernel
execution claim. All other admission rules and work limits remain unchanged.
The [first coverage analysis](analysis.md) remains a separate smaller-observer
measurement. Next: extend workload diversity as more relevant functions link,
and report useful logic separately from empty callbacks without dropping the
complete source denominator.
