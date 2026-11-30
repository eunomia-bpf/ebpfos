# Pending robust operations across relocation

**Native diagnostic; zero eBPF admission.** C++17, GCC 13.3.0/QEMU 8.2.2; four-vCPU KVM Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63.

Child registers robust-list head in shared anonymous memory. Held node is unlinked/pending (acquired before linking) or linked/pending (before clearing pending); constructed ABI states, not pthread mutexes. Word: owner TID | FUTEX_WAITERS. get_robust_list confirms head; proc confirms owner blocked in pipe read. Layout/futex offset unchanged.

Parent waiter: original shared key, FUTEX_WAIT_BITSET, match-any, absolute monotonic one-second deadline; proc confirms sleep/saved arguments. Relocation copies held word, requeues one waiter/wakes zero, rebinds linked entry if present; keeps/rebinds/clears pending pointer. Both allocations alive; untouched owner/waiter reference at same stage. Six sequential repetitions/policy.

**Corrected run: 36 cases passed, 72 normal owners reaped/72 waiters joined; final wakes zero.** References woke naturally/read death state. H = held word; D = FUTEX_WAITERS | FUTEX_OWNER_DIED, TID cleared.

| Initial stage / action | Final pending pointer | Old / new word after owner exit, 6/6 | Exit wakes waiter |
|---|---|---|---|
| Unlinked; retain | Old | D / 0 | Yes |
| Unlinked; move, leave pending stale | Old | D / H | No |
| Unlinked; move, rebind pending | New | H / D | Yes |
| Unlinked; move, clear pending | Null | H / H | No |
| Linked; move list and waiter, leave pending stale | Old | D / D | Yes |
| Linked; move list, waiter and pending | New | H / D | Yes |

Stranded policies stayed asleep for deliberate 5 ms; manual replacement wake drained without word changes: diagnostic cleanup, not repair. Linked/stale resumes old-address read H four times/D twice: wake can precede old pending cleanup. Rebound pending leaves old H read by saved pointer. Wake returns 0, not mutex recovery/acquisition.

**Probe error:** first run stopped after 27 complete cases: compared earlier read with final post-reap word; failing read unprinted. Corrected probe allows both valid linked/stale intermediate reads and checks final words. Failed logs/pre-fix source retained; not Linux failure or completed 36-case run.

Setup medians, us: unlinked stale/rebound/cleared 8.16/4.49/3.21; linked stale/rebound 2.64/3.72. Range 2.55–473.89 includes copy/list/pending stores, requeue, empty-source wake check/clocks. Requeue 1.87–472.05 us; natural candidate/reference returns 0.044–12.947/0.040–6.048 ms from pre-exit timestamp; quiet windows 5.16–12.95 ms; manual-wake return 39.52–215.11 us. Outliers retained; both kvm-clock guests reported remote-CPU watchdog timeout. No bounds.

**Open:** pending pointer is a separate root ([lesson](../../../../../archive/lessons/robust-futex-exit-state.md#px1-robust-futex-pending-state)); stale/cleared pointers retain old storage/drop cleanup. No BTF migration, code/storage retirement, PI, offset change, concurrent owner mutation, zero-owner unlock window/pthread recovery. Mixed-layout cleanup untested.

**Evidence:** [completed analysis/logs](../../../../../results/px1-robust-futex-pending-20261010b); [failed analysis/logs/pre-fix source](../../../../../results/px1-robust-futex-pending-20261010a). Failed record 26 stack notice removed only from parsing view; completed run needs none. Raw/runner summaries unchanged, logs compressed. Image read in place; executable/initramfs removed; no batch.

[Full report/reproduction](../../../../../archive/history/2026-10-10-proto-robust-futex-pending-rounds.md). [Audit](../../../../../results/docs-cleanup-robust-futex-pending-20261010.tar.gz).
