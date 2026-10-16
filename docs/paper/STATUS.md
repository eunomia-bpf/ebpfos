# Evaluation questions

1. **Coverage:** How much of a real subsystem executes as verified code at its original entries, through Linux’s own callers? Report source functions, admissions, installed entries, observed entries and workload coverage separately.
2. **Overhead:** What are the per-call median and tail costs against the same native Linux, and the end-to-end costs of BusyBox and simple OS benchmarks? Separate removable observation from ordinary execution.
3. **Switching:** How long do verification, linking, publication and rollback take, and what latency or lost work does switching cause under load?
4. **Safety:** Does invalid replacement code fail admission, and do stale or failed updates preserve or restore the running implementation and application results? Distinguish restored code from recovered state.
5. **Usefulness:** Can an agent improve ordinary kernel code with no existing extension hook, verify and switch it live, and measure a workload benefit? Start with already linked memory, filesystem or driver functions; exclude the scheduler and retain unsuccessful changes.

Experiments and current evidence: [`experiments/eval/README.md`](../../experiments/eval/README.md). These are evaluation questions for the full system; partial results do not narrow its goal. The existing manuscript is historical and has not been updated or published by this lane.

Latest EV evidence: eight focused serial-driver KVM guests pass 320 jobs,
9,728 checked packets/1,323,008 bytes and 32 entry-byte checks.
Four ordinary driver entries install; three execute in both compiled copies,
with `uart_flush_chars` an explicit zero. Ordinary serial sessions cost
1.013–1.055x/BusyBox 1.013–1.039x native. All 48 loaded update
requests overlap checked I/O on a persistent descriptor per guest; 44 are true retargets,
with ordinary medians 3.695/2.547 ms. Native restoration passes fresh serial I/O.
Analyses/CSVs: `experiments/eval/{coverage,overhead,switching,safety}/serial-*`;
raw `results/ev-eval-20261016-24/`. This four-entry selection leaves other code
native and does not establish whole-driver coverage or a disruption bound.
The prior 281-entry run retains its separate 92 observed entries/59 canonical
BusyBox members and measured filesystem costs; its driver zeros stay historical.

Usefulness remains the ordinary memory-policy proposal: the prior libsodium
explicit-unlock control lowers batch cost 61.2–62.5%; default locked batches
have 0 target calls and no policy benefit. Real active faulty-body refusals and
continued application work remain separate prior evidence. Those usefulness
results are not remeasured on this serial-driver image. Full-subsystem execution,
broad application benefit, all-entry per-call costs and general state recovery remain open.
Earlier ENOMEM after memory-code rollback and the inherited 2,048-subprogram
cap remain. No scheduler policy is used for usefulness.
