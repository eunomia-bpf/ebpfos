# Evaluation questions

1. **Coverage:** How much of a real subsystem executes as verified code at its original entries, through Linux’s own callers? Report source functions, admissions, installed entries, observed entries and workload coverage separately.
2. **Overhead:** What are the per-call median and tail costs against the same native Linux, and the end-to-end costs of BusyBox and simple OS benchmarks? Separate removable observation from ordinary execution.
3. **Switching:** How long do verification, linking, publication and rollback take, and what latency or lost work does switching cause under load?
4. **Safety:** Does invalid replacement code fail admission, and do stale or failed updates preserve or restore the running implementation and application results? Distinguish restored code from recovered state.
5. **Usefulness:** Can an agent improve ordinary kernel code with no existing extension hook, verify and switch it live, and measure a workload benefit? Start with already linked memory, filesystem or driver functions; exclude the scheduler and retain unsuccessful changes.

Experiments and current evidence: [`experiments/eval/README.md`](../../experiments/eval/README.md). These are evaluation questions for the full system; partial results do not narrow its goal. The existing manuscript is historical and has not been updated or published by this lane.

Latest EV evidence: concurrent ramfs/tmpfs file lifetimes reach four existing
filesystem entries in both copies, including previously unobserved mount
counting. Six KVM guests pass 60 jobs, 430,080 creations, 210 workers and 84
mount/unmount cases. Live inode uniqueness, hard-link/rename/link counts and
unlinked open-file data pass. Ramfs inode allocation and both filesystems'
statx execute on all four worker CPUs. All 36 loaded requests overlap creation
and held-file intervals; 35 fit within a complete held-file lifetime. Native
restoration is followed by 61,440 fresh creations. Analyses/CSVs:
`experiments/eval/*/inode-*`; raw `results/ev-eval-20261016-28/`.
These four selected entries do not establish a complete filesystem. Large
timing variation and a 5.037x tmpfs case remain; no new per-call cost is claimed.

Prior separate results retain 16 procfs credential/mount cases matching
allow/EPERM/ENOENT, three observed ordinary driver entries, packet
switch/unchanged-selection controls and the 281-entry cohort's 92 observed
entries/59 canonical BusyBox members. Proc observers retain an initial
return-width mistake and corrected 743,706 returns. Per-call costs keep their
original scopes; these are finite cases, not whole-subsystem/security coverage.

Usefulness remains the ordinary memory proposal: the pool-size extension has
10.5–17.0% lower loop cost at eight unlocked allocations, larger-pool regressions,
a variable size-1 baseline and zero calls in default locked cases. The earlier
61.2–62.5% single-allocation gain includes COW in timing and stays separate.
Those use an earlier image; no new filesystem source policy is proposed here.
Actual faulty-memory-body refusals and continued application work remain prior
evidence; this run rejects the small BPF control. Full-subsystem execution,
broad application benefit, all-entry per-call costs and general state recovery remain open.
Earlier ENOMEM after memory-code rollback and the inherited 2,048-subprogram
cap remain. No scheduler policy is used for usefulness.
