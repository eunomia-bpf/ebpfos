# Sleeping under mmap's read lock delays original VMA teardown

Closing an entry or rebinding its callback does not remove a sleeping frame's old layout and lock use. On the measured ordinary fault path, mmap's read lock keeps the original VMA alive and delays teardown until the fault returns. [Path and observations](../../experiments/proto/archive/process-versions/mapping-sleeping-fault/analysis.md).

## What happened

On 2026-10-10, [08176d66](https://github.com/eunomia-bpf/ebpfos/commit/08176d66) published this native control and extract. It used the existing four-vCPU, 512 MiB Linux 7.1.8 #63 guest, GCC 13.3.0/GNU ld 2.42 and a static C++17 client; no eBPF or stock load ran. [Identity](../../experiments/proto/archive/process-versions/mapping-sleeping-fault/analysis.md).

The [native KVM prototype](../../experiments/proto/archive/process-versions/mapping-sleeping-fault/README.md)
holds an original file fault asleep while another thread calls vm_munmap.
All sixteen cold cases retain one reader/VMA with no completed fault or close
at timer wake. Original fault completion precedes close; the unmap body takes
10.133–10.306 ms with intentional 10 ms holds, or 40.182–42.801 ms with
40 ms holds. Sixteen prefaulted controls take 5.65–64.67 µs. All 32 cases
pass; all 32 objects and 96 pages are freed with no early close.

## Root cause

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

The [analysis](../../experiments/proto/archive/process-versions/mapping-sleeping-fault/analysis.md)
and [32-row CSV](../../experiments/proto/archive/process-versions/mapping-sleeping-fault/measurements.csv)
cite `results/px1-mapping-sleeping-fault-20261010a/`, retained compressed.
All reads succeeded; an allowed cold get_user EFAULT race after lock release
was not observed. Controlled pauses and long scheduling observations are
retained, not latency bounds. One exact watchdog-interrupted serial row is
joined only for parsing; the complete diagnostic remains in raw. No eBPF
switch, migration, restart transformation or code reclamation ran. LS owns
the index.

## Options and trade-offs

Waiting for the source lock holder retains the original fault, layout and reader lifetime, but extends teardown by the sleeping operation. Declaring descriptor close or a counter increment to be frame quiescence is cheap and contradicts this path. A proposed compiled restart could avoid indefinite old-version pinning only if it preserves the outstanding caller's fault, lock transition and effects; simply dropping the lock or restarting under a new layout changes source behavior. Establishing that protocol costs runtime/compiler work, and neither stock memory checking nor this native experiment proves it. The recorded 10/40 ms pauses are fixture costs, not general switch latency bounds. [Limits](../../experiments/proto/archive/process-versions/mapping-sleeping-fault/analysis.md), [design restart and quiescence obligations](../../docs/design.md).

## Decision and rule location

[Design Safety](../../docs/design.md) owns whole-call versions, quiescence and defined restart points; [CONTRIBUTING.md](../../CONTRIBUTING.md) requires honest execution scope. This fixture retains the source lock and native ownership through cleanup. It implements no restart, migration or old-code retirement rule. [Actual path](../../experiments/proto/archive/process-versions/mapping-sleeping-fault/analysis.md).

## Notice it early

Record fault entry, held lock, timer release, original close and unmap return separately. Arrange release independently of userspace page faults while a writer waits. Check retry/lock-dropping paths separately before generalizing, and do not turn a pre-return completion count into a machine-frame join. Warm reads here finish before unmap; they supply no overlapping resident-read result. [Measured ordering and excluded paths](../../experiments/proto/archive/process-versions/mapping-sleeping-fault/analysis.md).

## Related lessons

[Running work and later writes](px1-mapping-running-work.md), [mapping's original owners](px1-mapping-split-owners.md), [sleeping original pipe call](px1-sleeping-pipe-views.md), [switching proof scope](switching-proof-scope.md).
