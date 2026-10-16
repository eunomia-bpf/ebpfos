# Evaluation questions

1. **Coverage:** How much of a real subsystem executes as verified code at its original entries, through Linux’s own callers? Report source functions, admissions, installed entries, observed entries and workload coverage separately.
2. **Overhead:** What are the per-call median and tail costs against the same native Linux, and the end-to-end costs of BusyBox and simple OS benchmarks? Separate removable observation from ordinary execution.
3. **Switching:** How long do verification, linking, publication and rollback take, and what latency or lost work does switching cause under load?
4. **Safety:** Does invalid replacement code fail admission, and do stale or failed updates preserve or restore the running implementation and application results? Distinguish restored code from recovered state.
5. **Usefulness:** Can an agent improve ordinary kernel code with no existing extension hook, verify and switch it live, and measure a workload benefit? Start with already linked memory, filesystem or driver functions; exclude the scheduler and retain unsuccessful changes.

Experiments and current evidence: [`experiments/eval/README.md`](../../experiments/eval/README.md). These are evaluation questions for the full system; partial results do not narrow its goal. The existing manuscript is historical and has not been updated or published by this lane.

Latest EV evidence: six KVM guests test application work after admission
refuses faulty code and before any healthy publication. Six active refusals
are followed by 98,310 successful record transactions and 102 COW snapshots.
The counted compiled guest records 32,768 active-body calls and 0 inactive-body
calls per post-refusal batch. 272 entries are installed; 48 are observed in
record batches. All 192 fixed jobs, 7,176,246 transactions, 918 snapshots
and 1,665 entry-byte comparisons pass. Ordinary full-cohort BusyBox costs
0.997–1.025x native and accounting 1.254–1.597x; memory-policy batches improve 62.0–65.8%.
33 loaded retargets are separate from three unchanged selections and earlier
initial publications. Prior per-call spans and native-policy controls retain
their own scope. Full-subsystem execution, all-entry per-call costs, broad
applications, old-frame drain and state recovery remain open. Earlier
fragmentation/ENOMEM after code rollback remains. The inherited 2,048-subprogram
cap stays. Latest analyses/CSVs: `refusal-*` in the five experiment directories;
raw `results/ev-eval-20261016-19/`.
