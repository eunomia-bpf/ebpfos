# Evaluation questions

1. **Coverage:** How much of a real subsystem executes as verified code at its original entries, through Linux’s own callers? Report source functions, admissions, installed entries, observed entries and workload coverage separately.
2. **Overhead:** What are the per-call median and tail costs against the same native Linux, and the end-to-end costs of BusyBox and simple OS benchmarks? Separate removable observation from ordinary execution.
3. **Switching:** How long do verification, linking, publication and rollback take, and what latency or lost work does switching cause under load?
4. **Safety:** Does invalid replacement code fail admission, and do stale or failed updates preserve or restore the running implementation and application results? Distinguish restored code from recovered state.
5. **Usefulness:** Can an agent improve ordinary kernel code with no existing extension hook, verify and switch it live, and measure a workload benefit? Start with already linked memory, filesystem or driver functions; exclude the scheduler and retain unsuccessful changes.

Experiments and current evidence: [`experiments/eval/README.md`](../../experiments/eval/README.md). These are evaluation questions for the full system; partial results do not narrow its goal. The existing manuscript is historical and has not been updated or published by this lane.

Latest EV evidence: eight same-image filesystem KVM guests pass 320 jobs,
12.8 million timed statx calls and all metadata/error/data checks. One ordinary
fs entry is installed, with unchanged copies. Native/compiled per-call
medians are 50/60 ns across both routes and mount-ID forms; ordinary validated
loop cost is 1.019–1.111x native. Observation remains separate. 44 loaded
retargets pass; ordinary medians are 14.170/14.069 ms. Eight entry-byte checks
match; stale requests refuse and native restoration passes BusyBox. Analyses
and CSVs: `experiments/eval/{coverage,overhead,switching,safety}/statx-*`;
raw `results/ev-eval-20261016-21/`.

Usefulness remains the ordinary memory-policy change: protection-record batch
cost falls 62.0–65.8% in EV19, including measured work after active rejection.
SQLite does not exercise that policy in timed batches and shows no benefit;
its default native WAL setup fails with FILE_LOCKING disabled. Full-subsystem
execution, normal/concurrent SQLite, all-entry per-call costs and state
recovery remain open. Earlier ENOMEM after code rollback and the inherited
2,048-subprogram cap remain. No scheduler policy is used for usefulness.
