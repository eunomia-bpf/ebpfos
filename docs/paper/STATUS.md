# Evaluation questions

1. **Coverage:** How much of a real subsystem executes as verified code at its original entries, through Linux’s own callers? Report source functions, admissions, installed entries, observed entries and workload coverage separately.
2. **Overhead:** What are the per-call median and tail costs against the same native Linux, and the end-to-end costs of BusyBox and simple OS benchmarks? Separate removable observation from ordinary execution.
3. **Switching:** How long do verification, linking, publication and rollback take, and what latency or lost work does switching cause under load?
4. **Safety:** Does invalid replacement code fail admission, and do stale or failed updates preserve or restore the running implementation and application results? Distinguish restored code from recovered state.
5. **Usefulness:** Can an agent improve ordinary kernel code with no existing extension hook, verify and switch it live, and measure a workload benefit? Start with already linked memory, filesystem or driver functions; exclude the scheduler and retain unsuccessful changes.

Experiments and current evidence: [`experiments/eval/README.md`](../../experiments/eval/README.md). These are evaluation questions for the full system; partial results do not narrow its goal. The existing manuscript is historical and has not been updated or published by this lane.

Latest EV evidence: eight matching-image RT281 KVM guests pass 256 jobs and
2,248 entry-byte checks. All 281 entries install; 92 execute in fixed/BusyBox
windows, including 59 canonical BusyBox members. Scheduler coverage is 237/827
installed and 60 observed. Both new ordinary filesystem entries execute.
Ordinary BusyBox cost is 0.922–1.005x/accounting 1.660–1.814x native.
Observed entry medians: get_next_ino 55 ns native versus 130/60 ns in identical
compiled copies; has_pid_permissions 100 versus 130/130 ns. These are one
instrumented pair, not universal compiler prices. 44 loaded retargets pass;
ordinary medians 34.031/18.515 ms. Analyses/CSVs:
`experiments/eval/{coverage,overhead,switching,safety}/current-cohort-*`;
raw `results/ev-eval-20261016-23/`.

Usefulness remains the ordinary memory-policy proposal: the prior libsodium
explicit-unlock control lowers batch cost 61.2–62.5%; default locked batches
have 0 target calls and no policy benefit. Real active faulty-body refusals and
continued application work remain separate prior evidence. These results are
not remeasured on the new image. Full-subsystem execution, broad application
benefit, all-entry per-call costs and general state recovery remain open.
Earlier ENOMEM after memory-code rollback and the inherited 2,048-subprogram
cap remain. No scheduler policy is used for usefulness.
