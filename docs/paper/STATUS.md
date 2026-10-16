# Evaluation questions

1. **Coverage:** How much of a real subsystem executes as verified code at its original entries, through Linux’s own callers? Report source functions, admissions, installed entries, observed entries and workload coverage separately.
2. **Overhead:** What are the per-call median and tail costs against the same native Linux, and the end-to-end costs of BusyBox and simple OS benchmarks? Separate removable observation from ordinary execution.
3. **Switching:** How long do verification, linking, publication and rollback take, and what latency or lost work does switching cause under load?
4. **Safety:** Does invalid replacement code fail admission, and do stale or failed updates preserve or restore the running implementation and application results? Distinguish restored code from recovered state.
5. **Usefulness:** Can an agent improve ordinary kernel code with no existing extension hook, verify and switch it live, and measure a workload benefit? Start with already linked memory, filesystem or driver functions; exclude the scheduler and retain unsuccessful changes.

Experiments and current evidence: [`experiments/eval/README.md`](../../experiments/eval/README.md). These are evaluation questions for the full system; partial results do not narrow its goal. The existing manuscript is historical and has not been updated or published by this lane.

Latest EV evidence: the existing ordinary memory-policy proposal now runs
against pools of 1/8/32/64 libsodium allocations. Six KVM guests pass 60 jobs,
2,752,512 updates, 336 COW checks and 882 access probes; all 4,410 allocations
are freed. Unlocked size 8 costs 10.5–17.0% less in two runs; size-1 original
cost varies 3.7x and its large observed gain is not a stable estimate. Sizes
32/64 are slower, with returns matching the original above the map-count guard.
Locked cases have 0 target calls. Of 36 loaded requests, 13 overlap timed pool
loops; fresh native-restoration work passes. Analyses/CSVs:
`experiments/eval/*/pool-*`; raw `results/ev-eval-20261016-27/`.
This uses the earlier memory-policy image, not the later proc/driver image.

Prior separate results retain 16 procfs credential/mount cases matching
allow/EPERM/ENOENT, three observed ordinary driver entries, packet
switch/unchanged-selection controls and the 281-entry cohort's 92 observed
entries/59 canonical BusyBox members. Proc observers retain an initial
return-width mistake and corrected 743,706 returns. Per-call costs keep their
original scopes; these are finite cases, not whole-subsystem/security coverage.

The earlier single-allocation libsodium explicit-unlock result lowers batch
cost 61.2–62.5%, with COW inside timing; it is separate from these pool loops.
Real active faulty-body refusals and continued application work remain prior
evidence; this run retests cold refusal. Full-subsystem execution,
broad application benefit, all-entry per-call costs and general state recovery remain open.
Earlier ENOMEM after memory-code rollback and the inherited 2,048-subprogram
cap remain. No scheduler policy is used for usefulness.
