# Futex unmapped waiter — retained report

Commands retain their original repository working-directory context.

## Original README

# Private futex waiters after unmapping

**Question:** does unmapping an old private-futex word remove its queued waiter
before a different object reuses the address?

**Setup:** native C++17, four-vCPU KVM Linux
`7.1.8-00269-gb809cfaaf37b-dirty` #63; GCC 13.3.0, QEMU 8.2.2.
Three private anonymous pages hold original/alternative/reference words, initially
7. The old normal-priority thread makes one `FUTEX_WAIT_BITSET_PRIVATE` syscall
with a one-second absolute monotonic deadline. It never dereferences the original
address after return. Proc state, syscall/address and wait channel confirm sleep.

Retain old storage; unmap and wake its still-unmapped address; unmap/remap exactly
with the old waiter queued; or wake/join the old waiter before unmap/remap.
`mincore` must report `ENOMEM` while unmapped; observe the old waiter still asleep
over five milliseconds when left queued. `MAP_FIXED_NOREPLACE` prevents replacing
another mapping. A new waiter and independent reference then sleep at condition 7.
Set the new condition to 8 and wake **one** task. In the reuse case, observe which
task returns, hold five milliseconds, and check the new waiter remains asleep at
condition 8 before issuing a second wake. Eight sequential repetitions/policy.

**Result:** all 32 cases passed; 96 threads joined without timeout/error, final
wakes found zero registrations, and all owned mappings were released.

| Policy | Old waiter after unmap | Recipient of first new-object wake | Second new wake needed |
|---|---|---|---|
| Retain old word, new object elsewhere | Not unmapped | New waiter, 8/8 | No |
| Wake old address while unmapped, new object elsewhere | Still asleep; unmapped wake returns 1, 8/8 | New waiter, 8/8 | No |
| Reuse exact address with old waiter queued | Still asleep, 8/8 | Old waiter, 8/8 | Yes, 8/8 |
| Drain old waiter before address reuse | Already completed | New waiter, 8/8 | No |

Observed costs: unmap 5.23–15.14 us; remap/initialization 4.57–50.04 us;
old wake/join before reuse 52.38–97.53 us, excluding prior held time.
Unmapped old waiters remained asleep for 5.14–5.18 ms. After the first wake
selected the old waiter, the new ready waiter remained asleep for the deliberate
5.25–5.40 ms observation interval. The repair wake completed it in 34.63–124.11 us.
Normal first-wake completion in other policies took 39.03–120.64 us; reference
completion 16.22–148.85 us. Costs include clocks/syscalls/scheduling and are
observed ranges, not bounds. The guest selected `kvm-clock`; outliers retained.

**What it teaches:** removing a mapping does not cancel its private wait key.
An old queued registration can share the reused key and consume the new object's
limited wake count. A correct predicate check cannot help a task that remains
asleep without another notification. The old syscall's successful return also
does not establish that its original memory remains valid.
[Lesson](../lessons/futex-address-and-wait-state.md#px1-futex-unmap-registration).

**Limits:** native diagnostic, zero eBPF admission. No old post-return memory
access, signal restart, PI/shared futexes, BTF migration, component replacement
or general reclamation proof. FIFO recipient is observed for this kernel's
normal-priority waiters, not asserted for arbitrary scheduling policies.

**Raw:** [compressed console/build/identity logs, commands and analysis](../../results/px1-futex-unmapped-waiter-20261010a).
Four exact printk notices split records 19, 23 and 24; analysis records their
removal only from its parsing view, including shutdown notices. Raw unchanged.
Results untracked; image read in place; temporary executable/initramfs removed.
No whole-image batch ran.

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py --native \
  --probe experiments/proto/archive/process-versions/futex-unmapped-waiter \
  --out results/px1-futex-unmapped-waiter-REPEAT
```

**Next question:** after unmapping, does automatic signal restart preserve the
surviving wait's timeout outcome or instead return a memory-access error?
