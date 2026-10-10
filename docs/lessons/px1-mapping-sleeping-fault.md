# Sleeping under mmap's read lock delays original VMA teardown

The [native KVM prototype](../../experiments/proto/mapping-sleeping-fault/README.md)
holds an original file fault asleep while another thread calls vm_munmap.
All sixteen cold cases retain one reader/VMA with no completed fault or close
at timer wake. Original fault completion precedes close; the unmap body takes
10.133–10.306 ms with intentional 10 ms holds, or 40.182–42.801 ms with
40 ms holds. Sixteen prefaulted controls take 5.65–64.67 µs. All 32 cases
pass; all 32 objects and 96 pages are freed with no early close.

The trap is treating descriptor closure or callback rebinding as quiescence
of a sleeping frame. This native get_user fault keeps mmap's read lock;
unmap needs the write lock before detachment. The VMA retains the original
reader even after descriptor closure. The sleep therefore delays teardown
and still uses the original layout. Restarting it cannot simply discard
the lock or the outstanding caller's fault. A kernel timer releases the
gate without depending on a userspace task faulting while unmap waits.

Local [`x86 fault handling`](../../kernel/arch/x86/mm/fault.c) sends
kernel-mode faults to the mmap-lock path. Recorded flags 0xa14 contain
neither USER nor VMA_LOCK. The method returns normally, without dropping
the lock or returning VM_FAULT_RETRY. This does not establish the lifetime
rules of retry faults or per-VMA user faults. A counter increment inside
the callback is not by itself evidence that its machine frame is gone.

[`vm_munmap and munmap`](../../kernel/mm/mmap.c) share __vm_munmap, whose
[`implementation`](../../kernel/mm/vma.c) takes mmap_write_lock_killable
for both. The Boolean argument controls downgrade/release during cleanup,
not killable versus unkillable acquisition. This experiment measures the
helper wrapper; it does not measure syscall cost or signal behavior. Native
code is independently pinned by writer/control files and is never retired.

The [analysis](../../experiments/proto/mapping-sleeping-fault/analysis.md)
and [32-row CSV](../../experiments/proto/mapping-sleeping-fault/measurements.csv)
cite `results/px1-mapping-sleeping-fault-20261010a/`, retained compressed.
All reads succeeded; an allowed cold get_user EFAULT race after lock release
was not observed. Controlled pauses and long scheduling observations are
retained, not latency bounds. One exact watchdog-interrupted serial row is
joined only for parsing; the complete diagnostic remains in raw. No eBPF
switch, migration, restart transformation or code reclamation ran. LS owns
the index.
