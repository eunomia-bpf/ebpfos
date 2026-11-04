# Running callbacks survive timer removal

**Native KVM result:** deletion/disarming did not drain an entered callback.
A replacement finished while the old callback still needed its original
entry and payload. This is glibc `SIGEV_THREAD`, not BPF admission,
kernel callbacks or compiled-component retirement.

Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63 PREEMPT_DYNAMIC,
GCC 13.3.0/GNU ld 2.42; G++ 13.3.0, C++17/O2/static/pthread;
glibc 2.39 (host `2.39-0ubuntu8.6`); QEMU 8.2.2,
KVM/host CPU/four vCPUs/512 MB, `kvm-clock`. Existing image used in place;
No kernel change/full-image batch.

Each one-shot `CLOCK_MONOTONIC` timer expires after 1 ms. Its callback
captures version/tag/default, publishes TID and waits at a private futex
gate. Before the action and after the hold, the controller checks task
state `S`, `SYS_futex`, exact gate address and `FUTEX_WAIT_PRIVATE`.


| CSV policy | Action | Cases | Callback already done at action return | Old still blocked after action and later hold |
|---|---|---:|---:|---:|
| 0 | Release callback, observe its task exit, then delete timer | 8 | 8 | 0 |
| 1 | Delete while old callback sleeps | 8 | 0 | 8 |
| 2 | Disarm while old callback sleeps; delete after its exit | 8 | 0 | 8 |
| 3 | Delete while old sleeps, publish default 2, create replacement | 8 | 0 | 8 |

| Policy | Action (us) | Action return to old task exit observed (ms) |
|---|---|---|
| 0: delete after exit | 1.750 / 2.005 / 5.500 | Not timed |
| 1: delete while blocked | 1.770 / 2.765 / 6.630 | 5.289 / 5.332 / 5.523 |
| 2: disarm while blocked | 0.810 / 1.005 / 1.110 | 5.284 / 5.310 / 5.390 |
| 3: delete and replace | 1.520 / 1.780 / 5.780 | 6.673 / 6.740 / 7.011 |

Policies 1–3 held the old gate closed for 5 ms. Replacement policy
confirmed both callbacks blocked, deleted the replacement, then observed
its task exit before releasing the old gate. All eight cases passed.
Old callbacks retained entry version 1 and tag `0x12340000 + index`;
new callbacks retained version 2 and tag `0x23450000 + index`.
Old observed default changed 1→2 without changing captured entry/payload.
Shared diagnostic code; no whole-call versioning proof.

All 40 callbacks entered once, completed their last payload access and had
specific TID disappearance observed before payload scope ended. All 40
timers were deleted. glibc helper-thread removal/global quiescence unmeasured.

Timings include clocks, scheduling and procfs polling; the imposed hold is
not a Linux minimum or lifetime bound. Outliers remain in the CSV.
Deletion cannot justify retiring code/payload. Pending notification
invalidation ([earlier control](../posix-timer-pending/analysis.md)) and
entered invocation drain require separate treatment.

Text stays mapped and payloads valid. No freed-storage access, code unmapping,
BTF migration, restart-at-entry, periodic overlap or cancellation tested;
[design P4/P5](../../../../../docs/design.md) obligations remain open.

[Raw console/build/commands](../../../../../results/px1-posix-timer-running-callback-20261010a);
[measurements.csv](measurements.csv): 32 cases/30 columns, 3,783 bytes,
integer nanoseconds. One exact printk interruption was removed only from
the parsing view; all records/terminal counts checked, raw/summary unchanged.
[Serial lesson](../../../../../archive/lessons/interleaved-serial-records.md). CSV uses LF.

[Full report/reproduction](../../../../../archive/history/2026-10-10-proto-posix-timer-running-callback-rounds.md).
[Cleanup audit](../../../../../results/docs-cleanup-posix-timer-running-callback-20261010.tar.gz); [CSV](cleanup-posix-timer-running-callback.csv).
