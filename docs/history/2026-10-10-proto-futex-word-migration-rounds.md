# Futex word migration — retained report

Commands retain their original repository working-directory context.

## Original README

# Moving a futex word with a sleeping waiter

**Question:** does copying a live futex word to new storage preserve its sleeping
waiter, and does moving the wait registration also relocate the saved caller pointer?

**Setup:** native C++17 process in four-vCPU KVM Linux
`7.1.8-00269-gb809cfaaf37b-dirty`, build #63; GCC 13.3.0, QEMU 8.2.2.
Two aligned atomic words at distinct addresses start at 7. A task waits once
with `FUTEX_WAIT_PRIVATE` on the original word, with a one-second timeout.
Before changing anything, observe task state S, the futex syscall with the
original address/operation, and `futex_do_wait` through proc. An independent
reference waiter remains on its own word; writing 8 then waking it must return
one waiter and let it observe 8.

Manually copy the candidate word; optionally `FUTEX_CMP_REQUEUE_PRIVATE` with
zero wakes and one move. Compare 7 for success or 6 for injected failure.
Rollback moves the waiter back while both words still contain 7. Observe sleep
again after the operations, including the unchanged original syscall argument.
Eight repetitions per policy: 40 sequential cases; retain all word storage.

**Result:** all 40 cases passed their stated controls. The reference sees 8
after every successful wake; queue migration alone does not match that caller state.

| Policy | Cases | Queue operation | Final waking key | Resumed caller reads |
|---|---:|---|---|---:|
| Retain original word | 8 | None | Original | 8 |
| Copy only | 8 | None; new-key wake returns 0 | Original, explicit repair | 7 |
| Copy and requeue | 8 | One moved; old-key wake returns 0 | Replacement | 7 |
| Comparison failure | 8 | EAGAIN; words stay 7 | Original | 8 |
| Requeue then rollback | 8 | One moved each direction; words stay 7 | Original | 8 |

Copy-only writes 8 at the replacement, wakes zero tasks there, and leaves the
candidate asleep for an observed 10.14–10.18 ms before repair. Repair only wakes
the old key; it does not change the old value. Requeue lets replacement progress
wake the task, but its post-return load still uses the original pointer and
reads 7 while the selected replacement contains 8. Wait success is not predicate
success. Retention, failed comparison and rollback update/wake the original and
match the reference. All 80 wait calls return 0, without timeout; tasks join,
all subsequent wakes find zero waiters, and the live waiter count returns to zero.

Forward requeue calls took 1.07–2.33 us; failed comparison 0.93–1.24 us;
reverse requeue 0.50–0.70 us. Copy/requeue plus intermediate proc observation
took 14.13–18.62 us; rollback sequence 14.66–15.44 us. Wake to caller completion:
retained/requeued/abort/rollback 29.29–94.71 us, reference 31.71–83.98 us,
negative repair 46.31–242.45 us. Clock/syscall/scheduling costs included;
these are observed ranges, not latency bounds.

**What it teaches:** retained field values do not move an address-keyed wait
registration. Requeue moves the kernel key, while the sleeping call still holds
its old address. Safe storage retirement needs that caller addressed too.
[Futex key and saved-pointer lesson](../lessons/futex-address-and-wait-state.md#px1-futex-key-saved-pointer).

**Limits:** native diagnostic; zero eBPF admission. Manual word copy, no BTF
migration or code replacement. No old allocation is freed. A single futex wait
and subsequent load are tested, not a looping mutex/condition-variable protocol,
PI/shared futexes, signals, new arrivals or concurrent migration.

**Raw:** [compressed console/build/identity logs, commands and analysis](../../results/px1-futex-word-migration-20261010a).
An input-device printk split record 12; analysis joins its fragments by removing
only that exact recorded notice. The compressed raw console is unchanged.
Results are untracked; existing image read in place; temporary executable and
initramfs removed. No whole-image batch ran.

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py --native \
  --probe experiments/proto/archive/process-versions/futex-word-migration \
  --out results/px1-futex-word-migration-REPEAT
```

**Next question:** after requeue, does a signal-induced retry use the original
address and timeout or retain the migrated key and remaining deadline?
