# Evaluation questions

1. **Coverage:** How much of a real subsystem executes as verified code at its original entries, through Linux’s own callers? Report source functions, admissions, installed entries, observed entries and workload coverage separately.
2. **Overhead:** What are the per-call median and tail costs against the same native Linux, and the end-to-end costs of BusyBox and simple OS benchmarks? Separate removable observation from ordinary execution.
3. **Switching:** How long do verification, linking, publication and rollback take, and what latency or lost work does switching cause under load?
4. **Safety:** Does invalid replacement code fail admission, and do stale or failed updates preserve or restore the running implementation and application results? Distinguish restored code from recovered state.
5. **Usefulness:** Can an agent improve ordinary kernel code with no existing extension hook, verify and switch it live, and measure a workload benefit? Start with already linked memory, filesystem or driver functions; exclude the scheduler and retain unsuccessful changes.

Experiments and current evidence: [`experiments/eval/README.md`](../../experiments/eval/README.md). These are evaluation questions for the full system; partial results do not narrow its goal. The existing manuscript is historical and has not been updated or published by this lane.

Latest EV evidence: current full-source memory code now has matched per-call
spans: unchanged compiled/native medians 40/30 ns for previous-VMA merging
and 30/30 ns for next-VMA merging, in two pairs. These warmed instrumented
spans do not establish zero production overhead; observed commands cost
1.34–1.62x ordinary copies. Eight new KVM guests pass 320 fixed jobs,
25.6 million timed mprotect calls and 64 COW checks; four cold faulty admissions
refuse. Ordinary one-entry BusyBox is 1.015–1.083x native, distinct from
the earlier 272-entry cohort's variable overhead. 44 compiled retargets are
separate from four initial publications. The memory-policy loop improves
58.8–59.3%; the earlier complete-lifetime native-policy oracle and
retained-process continuity retain their scopes. Full-subsystem execution,
all-entry per-call costs, broad applications, frame drain and state recovery
remain open. Earlier late-limit ENOMEM after code rollback remains. The
inherited 2,048-subprogram cap stays. Latest analyses/CSVs: `current-state-*`
in the five experiment directories; raw `results/ev-eval-20261016-18/`.
