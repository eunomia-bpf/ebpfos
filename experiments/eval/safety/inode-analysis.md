# Bounded shared-filesystem behavior under publication and restoration

All six KVM guests pass 60 fixed jobs, 430,080 file creations in 84 filesystem
cases and 210 worker executions. No duplicate nonzero file inode number occurs
within any mounted filesystem's live set, with up to 8,192 files retained at
once. Hard links and rename keep the inode identity, data and expected link
counts; the first file per worker remains readable with link count 0 after
unlink. Later named files are reopened, checked against retained identities
and data, then removed. Every case unmounts and removes its mountpoint.
[Guest completions](inode-completions.csv), [all checks](inode-checks.csv),
[case outcomes](inode-lifetimes.csv), [workers](inode-workers.csv).

The CSV's 2,594,130 `data_checks` are logical validation bundles, mixing
metadata and data checks, not that many distinct file byte reads or syscalls.
Inode uniqueness is checked before any worker releases its remaining live
files. It is scoped to each mounted filesystem, not uniqueness across mounts,
32-bit wraparound or identical allocation numbers across separate boots.
CPU affinity and observed endpoints agree for every worker. Removable entry
counts additionally show actual compiled inode-allocation/statx execution on
all four worker CPUs in the relevant cases.
[Observed paths](../coverage/inode-analysis.md).

Every compiled guest refuses an invalid initial binding, rejects the small
constant-address BPF probe with EACCES, and refuses a stale update with ESTALE
while preserving version 2. All four source bodies freshly admit in both copies.
Deliberate termination of a sleeping workload triggers native restoration and
fresh callers create another 61,440 files successfully. This probe is not
faulty filesystem C, and the terminated workload is not an executing replacement
fault. The earlier [actual faulty-memory-body admission refusals and continued
library work](sodium-analysis.md) remain separate evidence.
[Admissions](inode-admissions.csv), [requests](../switching/inode-requests.csv).

This is a finite native/compiled filesystem workload comparison, not complete
VFS/ramfs/tmpfs functional equivalence, power-loss durability or a proof about
all concurrency interleavings and state recovery. Source algorithms and field
authority stay unchanged. No source modification or new usefulness benefit is
claimed. The [existing ordinary-memory proposal](../usefulness/pool-analysis.md)
retains its small unlocked-pool gain, larger-pool regressions, default locked
zero-hit control and earlier ENOMEM-after-code-rollback counterexample. No
scheduler policy is used.

Raw: `results/ev-eval-20261016-28/`, six successful real KVM guests.
[Exact setup and inherited limits](../overhead/inode-analysis.md).
