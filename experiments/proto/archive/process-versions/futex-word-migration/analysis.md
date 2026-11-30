# Moving a futex word with a sleeping waiter

Native C++17, four-vCPU KVM Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63; GCC 13.3.0, QEMU 8.2.2. Two aligned atomic words at distinct addresses start at 7. Candidate waits once with `FUTEX_WAIT_PRIVATE`, one-second timeout. Proc confirms state S, original syscall address/operation and `futex_do_wait` before and after mutation. Independent reference updates its word to 8 and wakes one waiter.

Manually copy; optionally `FUTEX_CMP_REQUEUE_PRIVATE` (zero wakes, one move), comparing 7 for success or 6 for failure. Rollback requeues back while both words remain 7. Eight repetitions/policy, 40 sequential cases; all storage retained.

**Result:** all 40 controls pass. Queue migration alone does not preserve the resumed caller's state.

| Policy | Cases | Queue operation | Final waking key | Caller reads |
|---|---:|---|---|---:|
| Retain original | 8 | None | Original | 8 |
| Copy only | 8 | New-key wake returns 0 | Original, explicit repair | 7 |
| Copy/requeue | 8 | One moved; old-key wake returns 0 | Replacement | 7 |
| Comparison failure | 8 | EAGAIN; words stay 7 | Original | 8 |
| Requeue/rollback | 8 | One moved each direction; words stay 7 | Original | 8 |

Copy-only publishes 8 at the replacement but leaves the task asleep 10.14–10.18 ms. Repair wakes the old key without changing its value. Requeue makes replacement progress wake the task, yet its saved original pointer still reads 7. Wait success is not predicate success. Reference always reads 8; retention/failure/rollback match it. All 80 wait calls return 0 without timeout; tasks join, later wakes find zero, live waiter count returns to zero.

Observed microseconds: forward requeue 1.07–2.33; failed comparison 0.93–1.24; reverse 0.50–0.70; copy/requeue plus proc observation 14.13–18.62; rollback 14.66–15.44. Wake-to-completion: retained/requeued/abort/rollback 29.29–94.71, reference 31.71–83.98, repair 46.31–242.45. Includes clock/syscall/scheduling; no latency bounds.

| Rule | Functions newly admitted | Differential test |
|---|---:|---|
| Preserve address-keyed registration and saved caller pointers separately | 0 | Native candidate/reference controls above |

**Open:** manual copy, no BTF migration/code replacement/storage freeing. One wait/load, not mutex/condition-variable loops, PI/shared futexes, signals, new arrivals or concurrent migration. [Existing lesson](../../../../../archive/lessons/futex-address-and-wait-state.md#px1-futex-key-saved-pointer).

[Compressed raw logs/commands/analysis](../../../../../results/px1-futex-word-migration-20261010a). Record 12 parsing removes only the exact intervening input-device notice; raw console unchanged. Image read in place; temporary executable/initramfs removed; no whole-image batch. [Full report/reproduction/next question](../../../../../archive/history/2026-10-10-proto-futex-word-migration-rounds.md). [Preservation audit](../../../../../results/docs-cleanup-futex-word-migration-20261010.tar.gz).
