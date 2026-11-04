# Periodic timers have overlapping active invocations

**Native KVM result:** stopping one registration did not drain its entered
callbacks. No compiled component, retirement or general quiescence algorithm tested.

Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63 PREEMPT_DYNAMIC,
GCC 13.3.0/GNU ld 2.42; G++ 13.3.0 C++17/O2/static/pthread;
glibc 2.39 (host `2.39-0ubuntu8.6`); QEMU 8.2.2,
KVM/host CPU/four vCPUs/512 MB, `kvm-clock`. Existing image read in place.

`CLOCK_MONOTONIC` timers first expire after 1 ms; periodic intervals are
10 ms. Periodic timers stop after at least three callbacks sleep: task state `S`, `SYS_futex`,
`FUTEX_WAIT_PRIVATE`, exact wait-word address. Three is no timer limit; diagnostic capacity 64/case, no extras observed.

| CSV policy | Stop action and drain | Cases | Invocations per case | Blocked after action and 5 ms hold | Still blocked after first callback exit |
|---|---|---:|---:|---:|---:|
| 0 | Delete one-shot timer; release its callback | 6 | 1 | 1 | Not staged |
| 1 | Delete periodic timer; release all callbacks | 6 | 3 | 3 | Not staged |
| 2 | Disarm periodic timer; release all, then delete | 6 | 3 | 3 | Not staged |
| 3 | Delete periodic timer; release one, then the rest | 6 | 3 | 3 | 2 |

| Policy | Stop action (us) | Action return to last task exit observed (ms) | Release-all to last task exit observed (us) |
|---|---|---|---|
| 0: one-shot delete | 1.820 / 1.980 / 4.750 | 5.310 / 5.321 / 6.648 | 175.230 / 176.100 / 1511.940 |
| 1: periodic delete | 2.020 / 2.220 / 10.630 | 5.422 / 5.532 / 5.648 | 203.410 / 237.015 / 431.510 |
| 2: periodic disarm | 1.470 / 1.975 / 4.100 | 5.426 / 5.530 / 5.747 | 205.070 / 271.735 / 410.420 |
| 3: delete, release one first | 2.290 / 2.775 / 5.990 | 10.739 / 10.833 / 11.051 | 197.640 / 199.335 / 421.240 |

Gates stayed closed for 5 ms after stopping. Policy 3 released only slot 0,
observed its task exit, held another 5 ms, then confirmed the other two
still blocked. A sequence advance before wake prevents lost probe releases.

60 callbacks retained version 1 and tag `0x12340000 + index`;
TIDs were distinct within cases. Final payload access and specific task
disappearance were observed separately. All invocations completed; all 24
timers were deleted, after drain.

No recorded entry occurred after stop returned, including the final
50 ms window. This does not exclude future dispatch. Static records/payloads
and executable text remained valid through process exit; internal glibc
helper threads were outside counts. No code/storage retired.

Timings include waits/clocks/procfs/scheduling/polling; outliers retained, no retirement bounds.
Registration counts cannot substitute for active-invocation lifetimes.
[One-shot control](../posix-timer-running-callback/analysis.md) and
[design P4/P5](../../../../../docs/design.md) distinguish draining from restart/cancellation.
Overruns, all expiries, rearming, layout migration and implementation changes
remain untested.

[Compressed raw build/console/commands](../../../../../results/px1-posix-timer-periodic-callbacks-20261010a);
[measurements.csv](measurements.csv): 24 cases/20 columns/1,852 bytes;
[callbacks.csv](callbacks.csv): 60 invocations/13 columns/3,998 bytes.
Integer counts/nanoseconds, signed entry offsets, LF; all records checked, raw unchanged.

[Full report/reproduction](../../../../../archive/history/2026-10-10-proto-posix-timer-periodic-callbacks-rounds.md).
[Cleanup audit](../../../../../results/docs-cleanup-posix-timer-periodic-callbacks-20261010.tar.gz); [CSV](cleanup-posix-timer-periodic-callbacks.csv).
