# Futex address reuse — retained report

Commands retain their original repository working-directory context.

## Original README

# Reusing a private futex address

**Question:** can a late waker holding a retired object's private-futex address
wake a different object's waiter after that address is reused?

**Setup:** native C++17 in four-vCPU KVM Linux
`7.1.8-00269-gb809cfaaf37b-dirty`, build #63; GCC 13.3.0, QEMU 8.2.2.
Three anonymous private pages hold original, alternative and reference words.
A native thread captures the original address and is held before its wake syscall.
The original has no queued waiter. Either retain its storage and create the new
object elsewhere, unmap/remap its exact address before releasing the waker, or
finish/join the old waker before unmap/remap. `MAP_FIXED_NOREPLACE` reuses only
our freed mapping and cannot overwrite another mapping. The captured address
is passed to Linux as an integer; old C++ code never dereferences retired storage.

The new object and independent reference start at 7. Their ordinary predicate
loops use `FUTEX_WAIT_BITSET_PRIVATE` with one absolute monotonic one-second
deadline. Proc task state, syscall/address and wait channel confirm actual
sleep before releasing the old waker. After its wake, confirm the new task
is still asleep, counting successful wait returns whose condition remains 7.
Controls include a five-millisecond observation interval; the reuse case waits
for the predicate recheck and actual resleep. Finally set each live condition
to 8 and wake it normally. Twelve sequential repetitions per policy, 36 cases.

**Result:** all 36 cases passed their stated controls; all 72 candidate/reference
waiters and 36 old waker threads joined. Final wakes find zero registrations;
all owned mappings are unmapped.

| Policy | Late old wake returns | New waiter returns while condition is 7 | Final condition |
|---|---:|---:|---:|
| Retain old storage, new object elsewhere | 0 in 12/12 | 0 | 8 |
| Reuse exact address before draining old waker | 1 in 12/12 | 1 per case, then sleeps again | 8 |
| Drain old waker before reusing exact address | 0 in 12/12 | 0 | 8 |

Unmap/remap/initialization took 8.05–22.73 us when done before draining,
9.83–49.72 us after draining. Releasing and joining the held old thread took
29.91–139.28 us in the drain-before-reuse control. Its deliberately held
duration is excluded. The late wake syscall took 15.39–27.65 us when it found
the new waiter; empty wakes across controls took 0.54–2.33 us. Releasing the
late waker through observing the new waiter asleep again took 115.07–324.97 us.
Normal update/wake-to-completion took 23.38–114.72 us for candidates and
20.90–155.44 us for references. These ranges include clock, syscall and
scheduling costs and are observations, not retirement bounds or per-call
switch overhead. The VM selected `kvm-clock`; later it marked TSC unstable
because of inter-CPU skew. All timing outliers remain in the report.

**What it teaches:** a private futex key identifies an address in an address
space, not an allocation generation. Empty old wait queues do not establish
that no late actor can still use that key. In these controls, retaining the
address or draining the actor before reuse prevents a wake crossing object
lifetimes. Linux permits wake returns without predicate progress; rechecking
the condition prevents false completion here.
[Address reuse lesson](../lessons/futex-address-and-wait-state.md#px1-futex-address-reuse).

**Limits:** native diagnostic; zero eBPF admission. No BTF migration, component
code replacement, stale stores, original queued waiters, PI/shared futexes,
allocator stress or general retirement proof. The predicate loop does not
establish safety of arbitrary stale references.

**Raw:** [compressed console/build/identity logs, commands and analysis](../../results/px1-futex-address-reuse-20261010a).
Printk split records 15 and 16. Analysis records the four exact notices removed
only from its parsing view, including the TSC notices; raw console is unchanged.
An initial analysis field-count error was corrected to an explicit field schema.
Results are untracked; existing image read in place; temporary executable and
initramfs removed. No whole-image batch ran.

```sh
python3 experiments/proto/archive/runtime/rcu-function-switch/run.py --native \
  --probe experiments/proto/archive/process-versions/futex-address-reuse \
  --out results/px1-futex-address-reuse-REPEAT
```

**Next question:** does unmapping an old private-futex word remove its queued
waiter before a different object reuses that address?
