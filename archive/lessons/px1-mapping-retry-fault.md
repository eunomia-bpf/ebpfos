# Final VMA close did not finish a pinned-file retry callback

Final VMA disappearance does not finish an entered callback when the source drops its fault lock and retains a separate file reference. That pin keeps the file usable through sleep, without keeping the removed VMA usable. [Measured ownership distinction](../../experiments/proto/archive/process-versions/mapping-retry-fault/analysis.md).

## What happened

On 2026-10-10, [0c3634bc](https://github.com/eunomia-bpf/ebpfos/commit/0c3634bc) published the native control and CSV. The guest was Linux 7.1.8 #63 with four vCPUs/512 MiB, GCC 13.3.0/GNU ld 2.42 and a static C++17 client; no BPF compiler, verifier or replacement ran. [Exact identity](../../experiments/proto/archive/process-versions/mapping-retry-fault/analysis.md).

The [native KVM prototype](../../experiments/proto/archive/process-versions/mapping-retry-fault/README.md)
compares an original fault retaining mmap's read lock with one taking
get_file before unlocking and sleeping. All 32 cases pass. In all sixteen
retry cases unmap closes the VMA before releasing the callback's gate.
The original reader remains live with one explicit file reference and zero
VMAs. The resumed callback validates original file state without touching
the removed VMA, puts its pin and returns VM_FAULT_RETRY. All sixteen native
get_user loads safely return EFAULT for the hole. Locked controls finish
their original faults before close and read original magic.

## Root cause

The trap is using final VMA close as universal callback quiescence. Dropping
the fault lock allows teardown to finish while original code still sleeps.
The file pin retains the reader endpoint and file operations, not the VMA.
Save needed state before unlocking; after unlocking, use separately held
objects and ask the caller to find the mapping again. Neither a rebinding
nor a callback counter implies that an old machine frame has returned.

Local [`maybe_unlock_mmap_for_io`](../../kernel/mm/internal.h) pins the file
before releasing the fault lock on an allowed first attempt.
[`filemap_fault`](../../kernel/mm/filemap.c) puts that pin and returns
VM_FAULT_RETRY after lock-dropping work. The
[`fault core`](../../kernel/mm/memory.c) explicitly allows VMA destruction
after a lock-dropping callback. The fixture models that source pattern;
it performs no real file I/O or restart transformation.

The [analysis](../../experiments/proto/archive/process-versions/mapping-retry-fault/analysis.md) and
[32-row CSV](../../experiments/proto/archive/process-versions/mapping-retry-fault/measurements.csv)
cite `results/px1-mapping-retry-fault-20261010a/`, retained compressed.
Retry-case unmap bodies take 7.69–20.95 µs; callbacks resume
10.095–15.656 ms or 40.132–40.296 ms after close, under intentional gates.
Locked unmap bodies take 10.179–10.570 ms or 40.248–40.644 ms.
All 32 objects and 96 pages are freed and all sixteen pins put. One exact
mouse-message split is joined only for extraction; raw retains the complete
message and the unattributed long wake-to-resume interval. These are
controlled fixture times, not latency bounds or pure munmap syscall costs.
Writer/control files independently pin native code; no eBPF switch,
migration or old-code reclamation ran. LS owns the index.

## Options and trade-offs

Keeping the read lock protects this VMA and makes teardown wait, preserving the locked control's source behavior at a delay dominated by its sleep. Pinning the file and dropping the lock permits teardown while retaining the entered callback's original endpoint; it requires saved state and retry rather than later VMA dereference. Treating last close as a universal join is cheaper but contradicts all sixteen retry cases. A proposed compiled restart must preserve those separate owners, lock transitions and caller retry semantics, at runtime/compiler effort; this native experiment implements no such transformation. Stock admission does not prove callback retirement, and the 10/40 ms gates provide no general latency bound. [Paths and limits](../../experiments/proto/archive/process-versions/mapping-retry-fault/analysis.md), [design Safety](../../docs/design.md).

## Decision and rule location

[Design Safety](../../docs/design.md) owns whole-call versions, quiescence and defined waits/restarts. The fixture preserves the source file-pin/retry protocol and joins both client threads before final allocation cleanup. Native code remains independently pinned; no old-code retirement or product rule is selected. [Actual cleanup](../../experiments/proto/archive/process-versions/mapping-retry-fault/analysis.md).

## Notice it early

Track which owner supplies each file reference, not only its count: both branches have one reference while one has a VMA and the other only a pin. Inspect what is saved before unlock and forbid later use of the destroyed VMA. Record callback, close, unmap and thread-return observations separately; a pre-return callback counter is no frame join. [Complete ownership snapshots](../../experiments/proto/archive/process-versions/mapping-retry-fault/measurements.csv).

## Related lessons

[Locked sleeping fault](px1-mapping-sleeping-fault.md), [retry re-finds a replacement](px1-mapping-retry-rebind.md), [running callback joins](px1-mapping-running-work.md), [switching proof scope](switching-proof-scope.md).
