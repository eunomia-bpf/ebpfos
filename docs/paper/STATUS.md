# Evaluation questions

1. **Coverage:** How much of a real subsystem executes as verified code at its original entries, through Linux’s own callers? Report source functions, admissions, installed entries, observed entries and workload coverage separately.
2. **Overhead:** What are the per-call median and tail costs against the same native Linux, and the end-to-end costs of BusyBox and simple OS benchmarks? Separate removable observation from ordinary execution.
3. **Switching:** How long do verification, linking, publication and rollback take, and what latency or lost work does switching cause under load?
4. **Safety:** Does invalid replacement code fail admission, and do stale or failed updates preserve or restore the running implementation and application results? Distinguish restored code from recovered state.
5. **Usefulness:** Can an agent improve ordinary kernel code with no existing extension hook, verify and switch it live, and measure a workload benefit? Start with already linked memory, filesystem or driver functions; exclude the scheduler and retain unsuccessful changes.

Experiments and current evidence: [`experiments/eval/README.md`](../../experiments/eval/README.md). These are evaluation questions for the full system; partial results do not narrow its goal. The existing manuscript is historical and has not been updated or published by this lane.

Latest EV evidence: default SQLite/WAL setup fails in native Linux because
FILE_LOCKING is disabled. Six explicit private-connection controls using
SQLite's built-in unix-none VFS and DELETE journal on tmpfs pass 192 jobs,
6,979,626 row updates in 27,306 explicit SQL transactions, integrity/reopen
checks and 1,659 entry-byte comparisons. 272 entries are installed; 30
compiled entries are observed in worker-only batches. The changed memory
predicate has 0 compiled batch calls; revised/original SQLite batch cost is
0.984–1.002x. Earlier protection-record gains remain workload-specific.
Ordinary BusyBox is 0.967–0.984x/accounting 1.270–1.820x native.
Three cold/six active faulty admissions refuse; SQL transactions span the
combined refusal/publication protocol. Prior EV19 post-refusal work and EV18
per-call spans retain their scope. Normal/concurrent SQLite, full-subsystem
execution, all-entry per-call costs and state recovery remain open. Prior
ENOMEM after rollback and the inherited 2,048-subprogram cap remain. Latest
analyses/CSVs: `sqlite-*`; raw `results/ev-eval-20261016-20/`.
