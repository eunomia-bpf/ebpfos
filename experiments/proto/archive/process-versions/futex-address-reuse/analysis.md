# Reusing a private futex address

Native C++17, four-vCPU KVM Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63; GCC 13.3.0, QEMU 8.2.2. Three private anonymous pages hold original/alternative/reference words. An old waker captures original address, held before syscall; original queue empty. Retain storage/create elsewhere, unmap/remap exact address before release, or finish/join waker before reuse. `MAP_FIXED_NOREPLACE` touches only freed mapping; integer address passed to Linux, no old C++ dereference.

New/reference conditions start at 7; predicate loops use `FUTEX_WAIT_BITSET_PRIVATE`, one absolute monotonic one-second deadline. Proc confirms actual sleep/address before release, then resleep after old wake with predicate still 7. Five-millisecond control interval; reuse waits for recheck/resleep. Finally update both conditions to 8/wake normally. Twelve sequential repetitions/policy.

**Result:** all 36 controls pass; 72 waiters/36 old wakers join; final wakes find zero registrations; mappings unmapped.

| Policy | Late old wake returns | New waiter returns while condition is 7 | Final condition |
|---|---:|---:|---:|
| Retain old storage, new object elsewhere | 0 in 12/12 | 0 | 8 |
| Reuse exact address before draining old waker | 1 in 12/12 | 1 per case, then sleeps again | 8 |
| Drain old waker before reusing exact address | 0 in 12/12 | 0 | 8 |

Observed microseconds: unmap/remap/initialization 8.05–22.73 before drain, 9.83–49.72 after; old-waker release/join 29.91–139.28 (held duration excluded). Late wake finding new waiter 15.39–27.65; empty wakes 0.54–2.33. Release through observed resleep 115.07–324.97. Normal update/wake completion: candidates 23.38–114.72, references 20.90–155.44. Includes clock/syscall/scheduling; no retirement bound or per-call switch cost. Guest selected `kvm-clock`, later marked TSC unstable from inter-CPU skew; outliers retained.

| Rule | Functions newly admitted | Differential test |
|---|---:|---|
| Retain old address or drain actors before reuse | 0 | Native candidate/reference predicate-loop controls above |

**Open:** private keys identify address/address-space, not allocation generation. Empty queue does not exclude late users. Predicate recheck prevents false completion here; arbitrary stale references remain unproved. No BTF migration/code replacement, stale stores, old queued waiters, PI/shared futexes, allocator stress or general retirement proof. [Existing lesson](../../../../../archive/lessons/futex-address-and-wait-state.md#px1-futex-address-reuse).

[Compressed raw](../../../../../results/px1-futex-address-reuse-20261010a): console/build/identity/commands/analysis. Records 15/16 parsing removes four exact printk notices, including TSC notices; raw unchanged. Initial field-count error corrected to explicit schema. Image read in place; temporary executable/initramfs removed; no full batch. [Full report/reproduction/next question](../../../../../archive/history/2026-10-10-proto-futex-address-reuse-rounds.md). [Preservation audit](../../../../../results/docs-cleanup-futex-address-reuse-20261010.tar.gz).
