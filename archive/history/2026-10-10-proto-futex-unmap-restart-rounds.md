# Futex unmap restart — retained report

Commands retain their original repository working-directory context.

## Original README

# Automatic futex restart after unmapping

**Question:** after unmapping a private futex word, does automatic signal restart
preserve the surviving wait's timeout outcome or return a memory-access error?

**Setup:** native C++17 in four-vCPU KVM Linux
`7.1.8-00269-gb809cfaaf37b-dirty` #63; GCC 13.3.0, QEMU 8.2.2.
Each candidate child owns a private anonymous word initially 7. Its waiter
thread makes exactly one timed `FUTEX_WAIT_PRIVATE` call, with a relative 200 ms
timeout; its controller observes actual sleep through proc state/syscall/address
and wait channel. Keep the word, unmap it, or unmap/remap exactly with value 7
or 8. `mincore` confirms absence after unmap, and proc confirms the waiter
survived it. `MAP_FIXED_NOREPLACE` prevents overwriting another mapping.

The parent sends `SIGSTOP` at about 60 ms, observes the candidate process stopped
with `waitpid`, holds it for 20 ms, then sends `SIGCONT`. The unmapped/no-stop
control receives neither signal. Every case has an untouched reference child
with its own private word and 200 ms wait. No user retry or old post-return
memory access occurs. Six sequential repetitions/policy, 30 cases.

**Result:** all 30 cases passed; 60 child processes were reaped and 30 candidate
waiter threads joined. Final private wakes find zero queued tasks.

| Original address at restart | Stop/continue | Outcome, 6/6 | Elapsed wait, ms |
|---|---|---|---:|
| Original mapping, value 7 | Yes | ETIMEDOUT | 200.13–200.75 |
| Unmapped | No | ETIMEDOUT | 200.12–200.19 |
| Unmapped | Yes | EFAULT | 80.60–80.73 |
| Fresh mapping at same address, value 7 | Yes | ETIMEDOUT | 200.13–200.25 |
| Fresh mapping at same address, value 8 | Yes | EAGAIN | 80.54–80.88 |

The retained and same-value cases were observed asleep in `restart_syscall`
(x86 syscall 219); the no-stop case remained in `futex` (202). Fast failures
were measured at user return; their brief restart execution was not traced.
The stopped interval was 20.12–20.30 ms. EFAULT returned 97.77–148.77 us after
sending continue; EAGAIN 69.46–175.57 us. Mapping changes plus proc checks took
23.94–59.95 us. Reference waits took 200.10–200.34 ms. Timed candidates differed
from their reference's own duration by −189.25 to +601.87 us; the large retained
case is kept. Costs include clocks/syscalls/scheduling, use the selected
`kvm-clock`, and are observations, not deadline or switching bounds.

**What it teaches:** a queued wait can survive unmap and expire normally, but
restart re-enters wait setup and reads its saved address again. Keeping only
the wait registration and deadline does not preserve behavior across that
memory access. Equal replacement values permit re-entry on a different object's
storage; they do not establish object continuity.
[Lesson](../lessons/futex-address-and-wait-state.md#px1-futex-restart-mapping-state).

**Limits:** native diagnostic, zero eBPF admission; no requeue, wake delivery,
handled signals, predicate loops, shared/PI futexes, BTF migration, component
replacement or general retirement proof.

**Raw:** [compressed console/build/identity logs, commands and analysis](../../results/px1-futex-unmap-restart-20261010a).
One exact stack-depth printk notice split record 29; analysis records its removal
only from the parsing view. Raw unchanged. Results untracked; existing image
read in place; temporary executable/initramfs removed. No whole-image batch ran.

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py --native \
  --probe experiments/proto/archive/process-versions/futex-unmap-restart \
  --out results/px1-futex-unmap-restart-REPEAT
```

**Next question:** does requeue preserve a waiter's bitset for selective wakes,
including when its queue migration is rolled back?
