# Evaluation questions

1. **Coverage:** How much of a real subsystem executes as verified code at its original entries, through Linux’s own callers? Report source functions, admissions, installed entries, observed entries and workload coverage separately.
2. **Overhead:** What are the per-call median and tail costs against the same native Linux, and the end-to-end costs of BusyBox and simple OS benchmarks? Separate removable observation from ordinary execution.
3. **Switching:** How long do verification, linking, publication and rollback take, and what latency or lost work does switching cause under load?
4. **Safety:** Does invalid replacement code fail admission, and do stale or failed updates preserve or restore the running implementation and application results? Distinguish restored code from recovered state.
5. **Usefulness:** Can an agent improve ordinary kernel code with no existing extension hook, verify and switch it live, and measure a workload benefit? Start with already linked memory, filesystem or driver functions; exclude the scheduler and retain unsuccessful changes.

Experiments and current evidence: [`experiments/eval/README.md`](../../experiments/eval/README.md). These are evaluation questions for the full system; partial results do not narrow its goal. The existing manuscript is historical and has not been updated or published by this lane.

Latest EV evidence: twelve same-image libsodium API KVM guests pass 384 jobs,
14,352,492 protected updates,1,836 COW snapshots,396 access-fault probes and
78 entry-byte checks. One ordinary memory entry is installed. Default locked
allocations have 0 target batch calls and no policy benefit (1.005–1.022x).
Explicit public sodium_munlock before initialization gives 61.2–62.5%
lower batch cost after the existing agent memory change. This conditional
unlocked control retains page permissions but removes memory locking; it
cannot establish faster default or security-equivalent allocations. 66 loaded
retargets pass;12 active refusals are followed by196,620 updates/204 snapshots
before healthy publication. Analyses/CSVs: `experiments/eval/*/sodium-*`;
raw `results/ev-eval-20261016-22/`.

Prior filesystem entry medians remain50/60 ns native/compiled under separate
observation. SQLite leaves the target unexercised and its default native WAL
setup fails with FILE_LOCKING disabled. Full-subsystem execution, broad
application benefit, all-entry per-call costs and general state recovery
remain open. Earlier ENOMEM after memory-code rollback and the inherited
2,048-subprogram cap remain. Usefulness uses ordinary memory code, never a
scheduler policy.
