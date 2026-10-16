# Evaluation questions

1. **Coverage:** How much of a real subsystem executes as verified code at its original entries, through Linux’s own callers? Report source functions, admissions, installed entries, observed entries and workload coverage separately.
2. **Overhead:** What are the per-call median and tail costs against the same native Linux, and the end-to-end costs of BusyBox and simple OS benchmarks? Separate removable observation from ordinary execution.
3. **Switching:** How long do verification, linking, publication and rollback take, and what latency or lost work does switching cause under load?
4. **Safety:** Does invalid replacement code fail admission, and do stale or failed updates preserve or restore the running implementation and application results? Distinguish restored code from recovered state.
5. **Usefulness:** Can an agent improve ordinary kernel code with no existing extension hook, verify and switch it live, and measure a workload benefit? Start with already linked memory, filesystem or driver functions; exclude the scheduler and retain unsuccessful changes.

Experiments and current evidence: [`experiments/eval/README.md`](../../experiments/eval/README.md). These are evaluation questions for the full system; partial results do not narrow its goal. The existing manuscript is historical and has not been updated or published by this lane.

Latest EV evidence: one retained record process now spans live memory-policy
updates and native rollback. Six KVM guests pass192 fixed jobs,6,979,626
transactions,714 fork/COW snapshots and1,659 entry-byte checks. Streams span
36/36 loaded requests(33 changes/3 controls); six active invalid-memory admissions refuse. Same-table
stable batches retain66.1–66.4% benefit with two extra VMAs. Controlled whole-
transaction medians14.48/3.29ms include deliberate waits and control work;
changed-request medians are32.02/16.01ms. Native controls also have long stream
tails. Stable-batch windows observe47 compiled entries; prior88 full-workload
coverage keeps its scope. BusyBox1.006–1.144x/accounting1.091–1.957x native
remain mixed costs. Earlier late-limit ENOMEM after code rollback remains.
The synthetic table establishes bounded continuity, not stack drain, state
migration or production benefit. Native changed-policy comparison, full
modified-source compilation, all-entry per-call costs, full-subsystem execution
and general state recovery remain open on the inherited2,048-subprogram image.
