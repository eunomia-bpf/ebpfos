# A signal after futex requeue

Native C++17, four-vCPU KVM Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63; GCC 13.3.0, QEMU 8.2.2. Shared 4 KiB mapping holds original/replacement/reference words (7) and records. Two child processes use shared non-PI futexes; reference waits 200 ms untouched. Proc confirms candidate asleep on original address. Copy/requeue one waiter with `FUTEX_CMP_REQUEUE`, zero wakes; old-key wake finds zero.

At ~80 ms, stop/continue for ~20 ms or handle `SIGUSR1` with `SA_RESTART`. After handling: no retry, original-address/full-relative retry, or replacement-address `FUTEX_WAIT_BITSET` with original monotonic deadline. Eight sequential repetitions/policy; storage remains mapped.

**Result:** all 32 controls pass.

| Policy | First return | Key after restart/retry | Final result | Total wait, ms |
|---|---|---|---|---:|
| Stop/continue | No user return before timeout | Original | ETIMEDOUT | 200.11–200.25 |
| Handled signal, no retry | EINTR | No waiter | EINTR | 80.30–80.46 |
| Handled signal, original/full relative retry | EINTR | Original | ETIMEDOUT | 280.40–280.71 |
| Handled signal, new address/original deadline retry | EINTR | Replacement | ETIMEDOUT | 200.13–200.40 |

Stop/continue enters `restart_syscall` (219); explicit retries use `futex` (202). Non-waking probes find one old-to-new move for automatic/relative restart, zero for replacement retry; the latter then moves one new-to-old. These probes alter registrations before timeout, not a proposed protocol. Handled-only cases leave no waiter. All 64 children exit/reap normally; words stay 7; final wakes find zero.

Relative replay adds 80.20–80.49 ms versus reference. Stop/continue differs −117 to +29 us; replacement/deadline retry −125 to +123 us. References span 200.12–200.39 ms; stopped interval 20.34–21.55 ms counts toward timeout. Deadline uses recorded call start, includes setup/clock/scheduling; no exact internal-deadline equality or latency bound. Initial requeue 2.21–558.04 us (outlier retained); probes 1.86–11.23 us. No per-call switch cost measured.

| Rule | Functions newly admitted | Differential test |
|---|---:|---|
| Preserve saved address, deadline and interruption outcome | 0 | Native candidate/reference controls above |

**Open:** automatic restart retains deadline but returns to old address; handled interruption remains `EINTR`. Replacement/deadline retry changes the handled-only API outcome. No transparent restart algorithm, BTF migration/code replacement/freeing, private/PI futexes, application loop, multiple waiters or repeated signals. [Existing lesson](../../../../../archive/lessons/futex-address-and-wait-state.md#px1-futex-restart-address-deadline).

[Compressed raw](../../../../../results/px1-futex-signal-restart-20261010a) includes logs/identity/commands/analysis. Image read in place; temporary executable/initramfs removed; no full batch. [Full report/reproduction/next question](../../../../../archive/history/2026-10-10-proto-futex-signal-restart-rounds.md). [Preservation audit](../../../../../results/docs-cleanup-futex-signal-restart-20261010.tar.gz).
