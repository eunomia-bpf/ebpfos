# Robust futex owner death after relocation

**Native diagnostic; zero eBPF admission.** Four-vCPU KVM Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63; C++17, GCC 13.3.0, QEMU 8.2.2.

A child registers one held node through `set_robust_list`; `get_robust_list` confirms its head. Shared anonymous storage holds head, original node and replacement. Original word: owner TID | FUTEX_WAITERS; replacement zero. Proc confirms owner blocked in pipe read and parent waiter asleep with captured shared-key `FUTEX_WAIT_BITSET` arguments: absolute monotonic one-second deadline, match-any mask. No pthread mutex copied.

Four policies, eight sequential repetitions each; separate untouched owner/waiter reference per case. Requeue wakes zero, moves one, compares captured held value; list offset unchanged, `list_op_pending` null, storage alive.

**All 32 cases passed**; 64 owners exited normally/reaped, 64 waiters joined, final wakes found no registrations. H = original held value; D = FUTEX_WAITERS | FUTEX_OWNER_DIED (`0xc0000000`, TID cleared).

| Candidate policy | Old word after exit | New word | Exit wakes waiter, 8/8 | Resumed old-address read |
|---|---|---|---|---|
| Retain | D | 0 | Yes | D |
| Copy + move waiter only | D | H | No | D after manual wake |
| Copy + rebind held-lock list only | H | D | No | H after manual wake |
| Copy + move waiter + rebind list | H | D | Yes | H |

References woke naturally/read D. Incomplete migrations stayed asleep across 5 ms after exit; manual wake of actual queue returned one, changed no word, supplied no correctness. Combined migration delivers replacement wake but leaves suspended caller's original pointer. Raw calls return 0 on wake; no pthread EOWNERDEAD/acquisition/recovery tested.

| Change | Measured setup min/median/max, us |
|---|---:|
| Copy + move waiter | 2.91 / 3.07 / 3.87 |
| Copy + rebind list | 0.36 / 0.43 / 0.62 |
| Copy + move waiter + rebind list | 2.51 / 3.13 / 3.93 |

Setup includes clocks, copy/list stores, requeue/empty-source wake check where applicable. Requeue: 1.86–2.98 us; natural candidate returns: 45.80–123.80 us from owner's pre-exit timestamp; references: 21.76–138.83 us. Quiet windows: 5.14–5.18 ms including proc; manual-wake returns: 45.21–97.87 us. Scheduling/kvm-clock and outliers retained; no migration pause/latency bound.

**Open:** held-lock list, wait registration and saved pointer need separate transport ([lesson](../../../../../archive/lessons/robust-futex-exit-state.md#px1-robust-futex-exit-registration)). No BTF migration, replacement, retirement, PI, pending operation, concurrent owner activity, offset change or mutex recovery. Pending-node rebinding remains untested.

**Evidence:** [logs, identity, commands, analysis](../../../../../results/px1-robust-futex-relocation-20261010a). Stack-depth notice split record 25; analysis removes that exact notice only in parsing view, checks complete records; raw/partial summary unchanged. Existing image read in place; executable/initramfs removed. No whole-image batch.

[Full report and reproduction](../../../../../archive/history/2026-10-10-proto-robust-futex-relocation-rounds.md). [Preservation audit](../../../../../results/docs-cleanup-robust-futex-relocation-20261010.tar.gz).
