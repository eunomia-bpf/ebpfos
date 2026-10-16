# Evaluation questions

1. **Coverage:** How much of a real subsystem executes as verified code at its original entries, through Linux’s own callers? Report source functions, admissions, installed entries, observed entries and workload coverage separately.
2. **Overhead:** What are the per-call median and tail costs against the same native Linux, and the end-to-end costs of BusyBox and simple OS benchmarks? Separate removable observation from ordinary execution.
3. **Switching:** How long do verification, linking, publication and rollback take, and what latency or lost work does switching cause under load?
4. **Safety:** Does invalid replacement code fail admission, and do stale or failed updates preserve or restore the running implementation and application results? Distinguish restored code from recovered state.
5. **Usefulness:** Can an agent improve ordinary kernel code with no existing extension hook, verify and switch it live, and measure a workload benefit? Start with already linked memory, filesystem or driver functions; exclude the scheduler and retain unsuccessful changes.

Experiments and current evidence: [`experiments/eval/README.md`](../../experiments/eval/README.md). These are evaluation questions for the full system; partial results do not narrow its goal. The existing manuscript is historical and has not been updated or published by this lane.

Latest EV evidence: the revised ordinary memory policy now runs with272
selected linked functions. Eight successful KVM guests pass432 fixed jobs,
1,400 resource cases,224 threaded cases and3,278 entry-byte snapshots.88
compiled entries execute(58 scheduler/56 canonical BusyBox); all85 previous
observations recur. Ordinary protection-loop benefit is59.0–60.1%; BusyBox
cost is0.970–1.018x native, accounting1.490–1.866x. Whole-cohort switch medians
are5.87/3.46ms. Six scalar-memory live refusals preserve valid code, with
2,424,012 after-window calls; six earlier stale-image refusals stay separate.
The policy retains extra single-thread VMAs, and prior fragmentation/ENOMEM
still survives code rollback. Per-call costs for all entries, native changed-
policy comparison, full modified-source compilation, full-subsystem execution
and general state recovery remain open. This remains partial native Linux
with the inherited2,048-subprogram cap, not pristine upstream-budget evidence.
