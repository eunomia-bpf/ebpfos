# Evaluation questions

1. **Coverage:** How much of a real subsystem executes as verified code at its original entries, through Linux’s own callers? Report source functions, admissions, installed entries, observed entries and workload coverage separately.
2. **Overhead:** What are the per-call median and tail costs against the same native Linux, and the end-to-end costs of BusyBox and simple OS benchmarks? Separate removable observation from ordinary execution.
3. **Switching:** How long do verification, linking, publication and rollback take, and what latency or lost work does switching cause under load?
4. **Safety:** Does invalid replacement code fail admission, and do stale or failed updates preserve or restore the running implementation and application results? Distinguish restored code from recovered state.
5. **Usefulness:** Can an agent improve ordinary kernel code with no existing extension hook, verify and switch it live, and measure a workload benefit? Start with already linked memory, filesystem or driver functions; exclude the scheduler and retain unsuccessful changes.

Experiments and current evidence: [`experiments/eval/README.md`](../../experiments/eval/README.md). These are evaluation questions for the full system; partial results do not narrow its goal. The existing manuscript is historical and has not been updated or published by this lane.

Latest EV evidence: the existing ordinary-memory proposal is measured in
balanced shuffled order on the same live libsodium allocation. Sixteen KVM
guests pass 128 jobs, 33,816,576 updates, 16,640 COW checks and 96 access probes.
Unlocked revised/original geometric paired ratios are 0.4020/0.3825 across two
ordinary boots; unchanged-body controls are 1.0030/0.9752. Default locked batches
have zero target calls and no demonstrated benefit. Two warm/measured batches
follow each of 24 active faulty-body refusals before the next publication;
native restoration work uses the same allocation. Analyses/CSVs:
`experiments/eval/*/balanced-*`; raw `results/ev-eval-20261016-29/`.
Only two ordinary boots per configuration/comparison; correlated batches are
not independent boot replicates. This uses the earlier memory-policy image.

Prior separate results retain four filesystem entries under 430,080 ramfs/tmpfs
creations, all-four-CPU inode/statx paths and open/unlinked-file continuity;
large variation including a 5.037x tmpfs case remains. They also retain
16 procfs credential/mount cases matching
allow/EPERM/ENOENT, three observed ordinary driver entries, packet
switch/unchanged-selection controls and the 281-entry cohort's 92 observed
entries/59 canonical BusyBox members. Proc observers retain an initial
return-width mistake and corrected 743,706 returns. Per-call costs keep their
original scopes; these are finite cases, not whole-subsystem/security coverage.

Usefulness remains conditional on explicit unlock. Earlier pool-size controls
show 10.5–17.0% lower cost at eight allocations and regressions at larger pools;
those timers exclude COW, unlike the new batches. No new source policy is
proposed in this step. Full-subsystem execution,
broad application benefit, all-entry per-call costs and general state recovery remain open.
Earlier ENOMEM after memory-code rollback and the inherited 2,048-subprogram
cap remain. No scheduler policy is used for usefulness.
