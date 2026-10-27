# Futex signal restart — retained report

Commands retain their original repository working-directory context.

## Original README

# A signal after futex requeue

**Question:** after requeue, does signal restart use the migrated key and remaining
deadline, or return to the original address and timeout arguments?

**Setup:** native C++17 in four-vCPU KVM Linux
`7.1.8-00269-gb809cfaaf37b-dirty`, build #63; GCC 13.3.0, QEMU 8.2.2.
A 4 KiB anonymous shared mapping holds original/replacement/reference words,
all 7, and result records. Two child processes use shared, non-PI futexes:
a reference waits 200 ms untouched; the candidate waits on the original word.
Observe each asleep in the futex syscall through proc state, address and wait
channel. Copy the value and move one candidate waiter to the replacement with
zero wakes via `FUTEX_CMP_REQUEUE`; waking the original must find zero tasks.

At about 80 ms, stop/continue the candidate with a 20 ms stopped interval, or
send handled `SIGUSR1` with `SA_RESTART`. For handled signals, return without
retry, explicitly retry the original address/full relative 200 ms, or explicitly
retry the replacement with `FUTEX_WAIT_BITSET` and the original monotonic deadline.
Eight sequential repetitions per policy, 32 cases. Storage remains mapped.

**Result:** all 32 cases passed their stated controls.

| Policy | First return | Key after restart/retry | Final result | Total wait, ms |
|---|---|---|---|---:|
| Stop/continue | No user return before timeout | Original | ETIMEDOUT | 200.11–200.25 |
| Handled signal, no retry | EINTR | No waiter | EINTR | 80.30–80.46 |
| Handled signal, original/full relative retry | EINTR | Original | ETIMEDOUT | 280.40–280.71 |
| Handled signal, new address/original deadline retry | EINTR | Replacement | ETIMEDOUT | 200.13–200.40 |

Stop/continue was observed in `restart_syscall` (x86 syscall 219); explicit
retries in `futex` (202). Non-waking requeue probes locate each resumed waiter:
old-to-new moves one for automatic/relative restart, zero for new-address retry;
new-to-old then moves one for the latter. These probes move the registration
again before timeout; they are measurements, not the proposed migration protocol.
Handled-only cases have no waiter at either key. All 64 child processes exited
normally and were reaped; all words stay 7 and final wakes find zero tasks.

Relative replay adds 80.20–80.49 ms compared with its reference's own elapsed
wait. Stop/continue preserves duration within −117 to +29 us of reference;
new-address/deadline retry within −125 to +123 us. Reference durations across
all policies: 200.12–200.39 ms. The stopped interval was 20.34–21.55 ms and was
included in the original timeout. Application deadline uses recorded call start;
syscall setup and clock/scheduling costs are included. These are observed ranges,
not latency bounds or exact equality of internal kernel deadlines.

Initial requeue took 2.21–558.04 us, retaining the large first-case outlier.
Non-waking key probes took 1.86–11.23 us. No per-call switch overhead is measured.

**What it teaches:** a moved queue entry does not update restart arguments.
Native automatic restart retains the deadline but returns to the old address;
handled interruption can remain an observable `EINTR`. Blind entry replay can
change both queue identity and timeout. The new-address/deadline retry preserves
those two properties but changes the handled-only API outcome.
[Restart address/deadline lesson](../lessons/futex-address-and-wait-state.md#px1-futex-restart-address-deadline).

**Limits:** native diagnostic; zero eBPF admission. No BTF migration, component
code replacement, old-storage freeing, private/PI futexes, application wait loop,
multiple waiters or repeated signals. This is not a transparent restart algorithm.

**Raw:** [compressed console/build/identity logs, commands and analysis](../../results/px1-futex-signal-restart-20261010a).
Results are untracked; existing image read in place; temporary executable and
initramfs removed. No whole-image batch ran.

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py --native \
  --probe experiments/proto/archive/process-versions/futex-signal-restart \
  --out results/px1-futex-signal-restart-REPEAT
```

**Next question:** can recycling an old private-futex address let a late waker
wake a different object's waiter?
