# UC1 headroom: how much of the pread path could a specialization remove?


## Retained-result closeout, November 19

The positive use-case result remains unestablished after the overhead work.
The historical matched-stock read-chain specialization measured 1.0483 times
its Native cost over ten pinned pairs (range 1.0462–1.0502), slower in every
pair; [the replication](codegen/e2-whole-chain/pinned2.md) retains those
particular images and conditions. It is not a result on the frozen image
or on the later full compiler image. The process-wide tmpfs assumption
remains withdrawn because it does not cover other files a process touches.

The latest completed whole-image paired cohort, job 1460, is the pre-freeze
isolation Native 5,018,624 bytes / mtime_ns 1794919156527520609 and compiled
6,554,624 / 1794958855916906664, kernel checkout `4e83a3af00`, under recorded
host contention. Its initialized 64 KiB pread cost is 1.016793 and its
corresponding required saving is more than 1.651562% of that whole compiled
elapsed time. This is a different operation shape and deployment from a
64-byte private read chain or sparse file-method replacement. Neither the
old specialization gain nor the new whole-image threshold can be transferred
to the other denominator. No valid matched comparison shows a live version
exceeding its own Native threshold; the original-body file-lifetime controls
supply correctness evidence only.

Under the coordinator's November 19 08:28 instruction the isolation image
is not rebuilt. Its nineteen planned readers are closed without execution;
the current minimal compiled image and network Native cannot replace that
comparison. Earlier suggestions below to change the base describe historical
possibilities, not current work. The retained data establish the observed
costs and these limits, not that every future specialization is impossible.
See the [paired closeout](../../perf/attribution/analysis.md) and
[case-study-4 writeup](analysis.md) for the separate image, host and lifetime
scopes. Benchmark settings, paper, story, design and original measurements
stay unchanged.

## Question
Per-file or per-process kernel functions are only worth building if the path they
specialize has work to remove. The earlier test (two stock kernels, one with the
LSM, audit, memcg, seccomp, fsnotify and CPU-mitigation features on) is gone: one
Workspace holds one kernel and one base. This answers it against the one Native base.

## Setup
Tree `edit-loop-native`, 04-isolation configuration; Native image and compiled
(aot) image, 4 vCPUs, 2 GiB, `pti=off`. The shared low-level `file-read` workload (64-byte
`pread` loops on a tmpfs file) runs 300 times in the guest; the host reads every vCPU's
instruction pointer through QMP every 0.1 s (`tools/kvm_guest/rip_sampler.py`,
`experiments/perf/attribution/run.py`, jobs 360 and 361, raw in
`TREE/raw/attribution/pread2-{native,aot}`). Samples are counted by symbol of the guest's own
kallsyms; idle samples are set apart. This configuration has LSM, audit, memcg, seccomp,
fsnotify and mitigations compiled out, so none of their code is on the path.

## Results (Native, 401 busy samples)
| Group | Share of busy samples |
|---|---:|
| System-call entry and exit (`entry_SYSCALL_64`, `do_syscall_64`, sysret, exit-to-user) | 29.5% |
| Data movement (`_copy_to_iter`, `copy_page_to_iter`) | 13.7% |
| Page cache and tmpfs read (`shmem_file_read_iter`, `shmem_get_folio_gfp`, `filemap_get_entry`, xarray, `folio_mark_accessed`) | 28.1% |
| User space of the workload | 12.7% |
| Generic VFS (`vfs_read`, `fdget`, `ksys_pread64`, `__x64_sys_pread64`, `rw_verify_area`) | 9.7% |
| Access-time update (`atime_needs_update`, `touch_atime`, `current_time`) | 4.5% |

A specialization that fixed the file's type could at most remove the generic VFS and
access-time rows: about 14% of busy samples, and in practice less (the descriptor lookup
and the permission check stay). The compiled image's cost on the same path is 1.12 times
Native (189.8 ms against 169.5 ms per 300 loops; JIT code is 24% of its busy samples).

## Limits
401 samples per image: a share is known to about ±2.5 points. One workload on one file system.
The 14% is an upper bound from symbol shares, not a measured gain.

## Isolation configuration conclusion
For the observed 189.8/169.5 elapsed ratio, crossing Native requires saving
more than 20.3 ms: 11.976% of Native time or 10.695% of compiled time.
The approximately 14% Native busy-symbol upper bound is not smaller than
that overhead; it is an optimistic limit whose fully removable fraction was
not established. An improvement removing under 10% of Native time would
still fall short in this observation. The earlier
syscall-chain results, 1.048 against Native and about 0.95 against their own
generic arm, did not cross Native. This whole-image cost does not determine
the cost of replacing only a file method in a Native kernel. A configuration
with additional work to investigate has the
features it removes switched on: CONFIG_SECURITY with an LSM, CONFIG_AUDIT/AUDITSYSCALL,
CONFIG_MEMCG, CONFIG_SECCOMP, FSNOTIFY, CPU mitigations and HARDENED_USERCOPY. That
needs the one base to change.

## File systems configuration, 2026-11-13

Job 570 completed the requested comparison after CONFIGS build 569. Both
guests ran concurrently in the same queued job against that configuration's
one Native base and its compiled image, kernel `c7ed17bc5`, parent
`7c4dcb5b45`. The configuration enables audit, fsnotify, AppArmor, memory
cgroups, seccomp and hardened usercopy. Compiled-in features do not imply
active audit rules, notification watches or a loaded confinement policy.
Each guest has four vCPUs and 2 GiB, with `pti=off`; the sampler reads all
vCPUs every 0.1 seconds. Each guest runs 10,000 complete `file-read`
workloads, each containing 1,048,576 byte-checked 64-byte preads.

| Image | Workloads | Elapsed seconds | RIP observations | Busy observations |
|---|---:|---:|---:|---:|
| Native | 10,000 | 1814.19 | 71,504 | 18,428 |
| Compiled | 10,000 | 2225.27 | 87,844 | 22,601 |

The elapsed ratio is **1.226591**. If an optimization starts from this
whole compiled path, it must save more than **22.659% of Native time**, or
**18.473% of compiled time**, to beat Native:

`G / N = 1.226591; required fractional saving = 1 - N / G = 0.184733`.

Dividing by the fixed read count gives 173.015 and 212.218 ns per read,
a difference of 39.204 ns. These are amortized workload figures including
userspace checks, process setup and cleanup, not isolated kernel-call
latencies. One profiling comparison establishes neither a paired confidence
interval nor a specialization speedup.

The Native observations put 13.794% in VFS/descriptor/syscall wrappers,
6.919% in access-time and clock/truncation symbols, and 2.437% in
AppArmor/security permission symbols. The group members are recorded in
[headroom-config.json](headroom-config.json). They are symbol shares, not
call stacks or measured removable fractions; clock helpers have other users.
In particular, the VFS and security work outside `file_operations.read_iter`
cannot be removed by replacing only that file method. A known operations
table alone also does not authorize suppressing access-time updates.

This threshold is larger than the earlier specialization's approximately
4.7% gain over its own generic version. Read-path emission overhead therefore
needs work before reusing that optimization. For a sparse live file-method
replacement, first measure its own generic version against this Native base
and apply the same `1 - N/G` formula; transferring the full-image 18.473%
threshold to that different deployment would be unjustified. Select a
specialization only when its valid removable work clearly exceeds the
appropriate measured threshold, then establish a paired Native comparison.

The four entry-window tests named in the older cost reports are the stock
x86 JIT's probe-load range tests, not a required selection mechanism.
VERIFIED owns removing those probe loads image-wide. Its resulting measured
entry cost must replace the historical 2.7 ns estimate; it cannot be
subtracted from this configuration's result without a matching observation.
USECASE owns the remaining body-growth work. Register-allocation variants
will be compared on retained read-method IR first, keeping the default
emission until a candidate demonstrates a useful improvement.

The raw comparison is
`TREE/raw/usecase-headroom/03-filesystems-after-569-20261113/{native,aot}/`;
the step log is
`TREE/raw/steps-usecase-filesystems-headroom-after-569-20261113/usecase-headroom.log`.
[headroom-results.csv](headroom-results.csv) retains the extract. The earlier
Native-only job 568 is supporting evidence, not the denominator of this
comparison. Both results precede VERIFIED's probe-load removal. No new
specialization or normal-verifier acceptance is established here.

## Application threshold on the last complete isolation cohort

The completed ten-pair application cohort 883 reports nginx's median throughput
cost `C = 1.163699`. For fixed work, a version starting from that whole compiled
path must save more than `1 - 1/C = 14.067%` of its own elapsed time, equivalently
increase its throughput by more than 16.370%, to cross that Native denominator.
This is a required gain, not a measured specialization gain. The old 64-byte
pread symbol shares describe a different workload and cannot supply nginx's
removable fraction. A sparse file-operation replacement on Native instead
needs its own matched generic denominator, as above.

The November 15 attempt 967 retains nine pairs, then stops when a shared build
replaces Native during pair ten. Its incomplete, interfered cohort does not
lower this completed-cohort threshold or establish a repair speedup. Restored
feature-disabled readiness passed, while allocator variants reduced only one
static store on identical inputs. Address-model source/object controls are
queued; elapsed savings remain unmeasured. The approved specialization still
has to demonstrate its Native-first gain and correct selected/unselected files.

## Current individually pinned isolation application thresholds, November 16

Completed cohort 1130, published in
[the performance analysis](../../perf/attribution/analysis.md), supplies a new
current-image Native denominator. All ten pairs retain their installed image
states and individually pinned vCPUs. Applying the same fixed-work formula
to each median paired throughput cost gives:

| Workload | Median cost C | Required saving from whole compiled elapsed time |
| --- | ---: | ---: |
| nginx | 1.130637 | More than 11.5543% |
| Redis SET | 1.099860 | More than 9.0794% |
| Redis GET | 1.094718 | More than 8.6523% |
| SQLite updates | 1.018964 | More than 1.8611% |

The thresholds use 1 - 1/C on the exact medians retained in the cohort;
they are required gains, not measured specialization gains. They apply to
a version starting from that whole compiled workload. A file-method-only
version installed on Native needs its own generic timing. Different host
exposure and individual placement preclude interpreting the change from
cohort 883 as the isolated gain of the address-load fold. The old 64-byte
pread shares and the earlier approximately 4.7% specialization result cannot
supply these workloads' removable fractions.

Current source-origin-selected body inspection still finds extra frame
accesses; bodygrowth.md under codegen/e2-whole-chain records its bounded
scope and full raw path. It does not convert a static instruction difference
into a saved-time prediction. The sampled scalar encodings now execute
correctly on the isolation Native base, but a per-file/per-process version
beating this configuration's own Native and published live remains open.
The approved benchmark setup and historical observations are unchanged.

## Restored isolation image: current fixed-work cost thresholds, November 17

Completed reader 1301 uses the booting image produced by 1300, kernel
c6acd9425e, ten alternating Native/image pairs with individually pinned
vCPUs. The performance analysis retains all ratios and ranges. Applying the
same fixed-work formula to these median paired costs gives:

| Workload shape | Cost C | Required saving from that whole compiled elapsed time |
| --- | ---: | ---: |
| fork | 1.135946 | More than 11.9676% |
| exec | 1.150825 | More than 13.1058% |
| key-value | 1.046170 | More than 4.4132% |
| 64 KiB pread | 1.024681 | More than 2.4087% |

These are required gains, not measured specialization gains. In particular,
the read mode issues 64 KiB preads and differs from the earlier 64-byte
headroom workload. It supplies no removable-symbol share for that workload.
The key-value server and process workloads likewise cannot supply nginx or
SQLite thresholds. The older application table remains in its own cohort.
A sparse file-method replacement on Native needs its own matching generic
baseline; none of these whole-image fractions can be transferred to it.

The restored image's real same-inode file control now executes selected
compiled splice callbacks with exact bytes and retains them after detach,
on both Native and the AOT image. Those versions use original bodies and
show no specialization gain. The retired process-wide tmpfs-operations
assumption remains incorrect for other files and its apparent approximately
five-percent reduction cannot be credited as a valid gain. A valid scoped
read-path improvement exceeding its actual Native denominator remains open;
this result does not establish universal close-to-Native performance.

## Repaired full image and rebuilt Native base, November 17

Reader 1402 completes ten alternating pairs per workload shape on the
repaired full isolation image and its retained Native base. The Native
bzImage is 5,018,624 bytes / mtime_ns 1794919156527520609; AOT is
6,550,528 / 1794929003245344062. Its actual source is 67f9c82e37 with kernel
4e83a3af00. The two full-image smoke boots pass all six functional modes.
The full ratios, ranges and input observations are in the
[performance analysis](../../perf/attribution/analysis.md).

| Workload shape | Median paired cost C | Required saving from that whole compiled elapsed time |
| --- | ---: | ---: |
| fork | 1.129813 | More than 11.489797% |
| exec | 1.178533 | More than 15.148777% |
| key-value | 1.052593 | More than 4.996499% |
| initialized 64 KiB pread | 1.016041 | More than 1.578750% |

These use `1 - 1/C` on the exact paired medians, with every observation
retained. All forty vCPU pinning maps match. Fork retains per-arm plain
host contention; the completed syscall/application batch has pinning but
lacks per-arm contention and guest steal capture. Its tails cannot be
attributed using fork's separate windows. Subsequent driver qualification
adds the shared observer to future collection; those records cannot be
retroactively supplied to reader 1402.

The older producer-1300 table remains a separate base/image cohort. A
lower initialized-64-KiB threshold is not a valid specialization speedup,
and cannot be transferred to the 64-byte read, nginx, or a sparse method
replacement. The retired process-wide tmpfs assumption remains invalid
for other files; its apparent gain stays withdrawn. A valid version
covering every file the process touches, beating its own matched Native
and published live, remains open after the overhead work to date. Paper
numbers and benchmark definitions stay unchanged.

The batched compiler refresh now completes as job 1459, actual f6e6b21e48
with the same retained Native/kernel 4e83a3af00. Its affected-subset and
restored-full controls pass, followed by full incremental image linking;
the new full image passes the two-guest six-mode smoke in job 1460. The
sole AOT bzImage is 6,554,624 bytes / mtime_ns 1794958855916906664. On
the affected linked subset, vfs_read drops from 238 instructions/902 bytes
to 218/859, with four fewer register-save push/pop pairs and unchanged
recorded frame-slot traffic. These static differences do not lower any
elapsed-time threshold in the table above. Job 1460 completes the new
ten alternating pinned pairs with per-arm host/guest contention records;
their matching thresholds follow below.
The same-filesystem Native object-lifetime control also passes ten exact
splice transfers, but its original-body version supplies no specialization
gain. The positive result against a matching Native denominator remains
outstanding after the completed compiler work.

## Full compiler refresh with recorded host contention, November 18

Reader 1460 finishes ten alternating fork pairs and ten syscall/application
cycles on the refreshed full image, actual source 0a4651c72c / kernel
4e83a3af00. Native remains 5,018,624 bytes / mtime_ns
1794919156527520609; AOT is 6,554,624 / 1794958855916906664. All forty
arms retain that same image pair and individual vCPU placement on host
CPUs 0–3. The existing workloads and all pairs are retained.

| Workload shape | Median paired cost C | Required saving from that whole compiled elapsed time |
| --- | ---: | ---: |
| fork | 1.168875 | More than 14.447641% |
| exec | 1.063190 | More than 5.943409% |
| key-value | 1.052533 | More than 4.991104% |
| initialized 64 KiB pread | 1.016793 | More than 1.651562% |

These use 1 - 1/C on the paired medians. All forty arms capture the concurrent
live-transaction job 1466; host load and vCPU runqueue waits are retained.
Guest aggregate and per-CPU steal deltas are zero. The host still records
substantial scheduling contention: median summed fork vCPU runqueue wait
is 47.298370 seconds for Native and 54.278056 for AOT, across four vCPUs
with their actual readable spans. These sums are not subtracted from
elapsed timings. Broad paired ranges, host exposure and batched compiler
changes preclude attributing the change from the older cohort to a single
optimization. Full ranges, pin maps, input records and exposure are linked
from the performance analysis.

The table applies only to these exact fixed-work shapes. It establishes no
removable-symbol fraction for 64-byte reads or an nginx/file-method
baseline. A valid version must beat its own matching Native denominator;
the current original-body object-lifetime controls and static code savings
still leave that positive result outstanding. Earlier cohorts and the
withdrawn process-wide tmpfs shortcut retain their stated scope. Benchmark
settings, paper numbers and design remain unchanged.
