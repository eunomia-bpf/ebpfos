# Evaluation questions

1. **Coverage:** How much of a real subsystem executes as verified code at its original entries, through Linux’s own callers? Report source functions, admissions, installed entries, observed entries and workload coverage separately.
2. **Overhead:** What are the per-call median and tail costs against the same native Linux, and the end-to-end costs of BusyBox and simple OS benchmarks? Separate removable observation from ordinary execution.
3. **Switching:** How long do verification, linking, publication and rollback take, and what latency or lost work does switching cause under load?
4. **Safety:** Does invalid replacement code fail admission, and do stale or failed updates preserve or restore the running implementation and application results? Distinguish restored code from recovered state.
5. **Usefulness:** Can an agent improve ordinary kernel code with no existing extension hook, verify and switch it live, and measure a workload benefit? Start with already linked memory, filesystem or driver functions; exclude the scheduler and retain unsuccessful changes.

Experiments and current evidence: [`experiments/eval/README.md`](../../experiments/eval/README.md). These are evaluation questions for the full system; partial results do not narrow its goal. The existing manuscript is historical and has not been updated or published by this lane.

Latest EV evidence:267 entries install and85 execute during fixed work,
including55 scheduler originals and55 BusyBox members. Two ordinary pairs
measure BusyBox0.946–1.018x and accounting1.310–1.595x native time; RR rankings
reverse between guests. Ordinary267-entry switch medians are19.64/12.28ms.
The ordinary memory policy repeats a52.9–58.6% one-worker benefit, but its
four-worker ranking reverses and extra VMAs remain. Ten primary guests pass
352 jobs and1,606 entry-byte snapshots. Wrong-image setup failures and an
interrupted long trial remain separate. Earlier input-grouped per-call
spans and24 active-resident refusals retain their original scopes.
Native changed-policy comparison, full-subsystem execution and general
state recovery remain open.
