# Evaluation questions

1. **Coverage:** How much of a real subsystem executes as verified code at its original entries, through Linux’s own callers? Report source functions, admissions, installed entries, observed entries and workload coverage separately.
2. **Overhead:** What are the per-call median and tail costs against the same native Linux, and the end-to-end costs of BusyBox and simple OS benchmarks? Separate removable observation from ordinary execution.
3. **Switching:** How long do verification, linking, publication and rollback take, and what latency or lost work does switching cause under load?
4. **Safety:** Does invalid replacement code fail admission, and do stale or failed updates preserve or restore the running implementation and application results? Distinguish restored code from recovered state.
5. **Usefulness:** Can an agent improve ordinary kernel code with no existing extension hook, verify and switch it live, and measure a workload benefit? Start with already linked memory, filesystem or driver functions; exclude the scheduler and retain unsuccessful changes.

Experiments and current evidence: [`experiments/eval/README.md`](../../experiments/eval/README.md). These are evaluation questions for the full system; partial results do not narrow its goal. The existing manuscript is historical and has not been updated or published by this lane.

Latest EV evidence: procfs permission cases cover hidepid=0/1/2/4, owner,
cross-user, root, dumpability and group overrides. Eight KVM guests pass 80 jobs
and 3,670,016 attempts; the six primary guests supply 60 jobs and
2,752,512 attempts. Both copies execute all 16 cases and match
allow/EPERM/ENOENT. Corrected probes record 743,706 Boolean returns; two initial
counter guests retain a return-width observer error, with workloads passing.
All 36 primary loaded requests overlap reader loops; native restoration passes
fresh allows/denies. Analyses/CSVs: `experiments/eval/*/proc-*`;
raw `results/ev-eval-20261016-26/`. These are finite predicate/application cases,
not whole-procfs coverage, security equivalence or a disruption bound.

Prior separate results retain three observed ordinary driver entries, packet
switch/unchanged-selection controls and the 281-entry cohort's 92 observed
entries/59 canonical BusyBox members. Per-call costs keep their original scopes.

Usefulness remains the ordinary memory-policy proposal: the prior libsodium
explicit-unlock control lowers batch cost 61.2–62.5%; default locked batches
have 0 target calls and no policy benefit. Real active faulty-body refusals and
continued application work remain separate prior evidence. Those usefulness
results are not remeasured on this image. Full-subsystem execution,
broad application benefit, all-entry per-call costs and general state recovery remain open.
Earlier ENOMEM after memory-code rollback and the inherited 2,048-subprogram
cap remain. No scheduler policy is used for usefulness.
