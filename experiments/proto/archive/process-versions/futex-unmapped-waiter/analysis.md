# Private futex waiters after unmapping

Does unmapping an old private-futex word remove its queued waiter before address reuse?

Native C++17; four-vCPU KVM Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63;
GCC 13.3.0, QEMU 8.2.2. Three private anonymous pages hold
original/alternative/reference words, initially 7. The normal-priority old
thread issues one `FUTEX_WAIT_BITSET_PRIVATE` with a one-second absolute
monotonic deadline, never dereferencing its original address after return.
Proc state, syscall/address and wait channel confirm sleep.

Eight sequential repetitions/policy: retain storage; wake the unmapped address;
reuse it with the old waiter queued; or wake/join before reuse.
`mincore` confirms `ENOMEM` while unmapped; queued waiters are observed asleep
for five milliseconds. `MAP_FIXED_NOREPLACE` avoids replacing another mapping.
New and independent reference waiters sleep at condition 7. Set the new
condition to 8 and wake one task; after reuse, observe the recipient and the
new waiter's continued sleep at condition 8 for five milliseconds before a second wake.

**Result:** 32 cases pass; 96 threads joined without errors/timeouts, final
wakes found zero registrations, all owned mappings released.

| Policy | Old waiter after unmap | First new-object wake recipient | Second wake needed |
|---|---|---|---|
| Retain old word; new object elsewhere | Not unmapped | New waiter, 8/8 | No |
| Wake unmapped address; new object elsewhere | Still asleep; unmapped wake returns 1, 8/8 | New waiter, 8/8 | No |
| Reuse exact address; old waiter queued | Still asleep, 8/8 | Old waiter, 8/8 | Yes, 8/8 |
| Drain before reuse | Already completed | New waiter, 8/8 | No |

Costs: unmap 5.23–15.14 us; remap/initialization 4.57–50.04 us;
old wake/join before reuse 52.38–97.53 us, excluding prior held time.
Unmapped old waiters stayed asleep 5.14–5.18 ms. After waking the old waiter,
the ready new waiter stayed asleep for the deliberate 5.25–5.40 ms interval;
repair wake completed it in 34.63–124.11 us. Other policies' first-wake
completion: 39.03–120.64 us; reference: 16.22–148.85 us.
Clocks/syscalls/scheduling included; observed ranges, not bounds.
Guest uses `kvm-clock`; outliers retained.

**Finding:** unmap does not cancel the private wait key; an old registration can
consume a replacement's limited wake count. Predicate checking cannot help a
still-sleeping task. Successful old syscall return does not establish original
memory validity. [Lesson](../../../../../archive/lessons/futex-address-and-wait-state.md#px1-futex-unmap-registration).
Automatic signal restart after unmap remains untested: timeout or memory-access error?

Native diagnostic; zero eBPF admissions. No old post-return access, signal
restart, PI/shared futexes, BTF migration, component replacement or general
reclamation proof. FIFO recipient is observed for this kernel's normal-priority
waiters, not arbitrary policies.

[Compressed raw logs, commands and analysis](../../../../../results/px1-futex-unmapped-waiter-20261010a).
Four exact printk notices split records 19, 23, 24; analysis records their
removal only from its parsing view, including shutdown notices. Raw unchanged,
untracked; image read in place; temporary executable/initramfs removed; no batch.
[Full report/reproduction](../../../../../archive/history/2026-10-10-proto-futex-unmapped-waiter-rounds.md).
[Preservation audit](../../../../../results/docs-cleanup-futex-unmapped-waiter-20261010.tar.gz).
