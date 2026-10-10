# Final VMA close did not finish a pinned-file retry callback

The [native KVM prototype](../../experiments/proto/mapping-retry-fault/README.md)
compares an original fault retaining mmap's read lock with one taking
get_file before unlocking and sleeping. All 32 cases pass. In all sixteen
retry cases unmap closes the VMA before releasing the callback's gate.
The original reader remains live with one explicit file reference and zero
VMAs. The resumed callback validates original file state without touching
the removed VMA, puts its pin and returns VM_FAULT_RETRY. All sixteen native
get_user loads safely return EFAULT for the hole. Locked controls finish
their original faults before close and read original magic.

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

The [analysis](../../experiments/proto/mapping-retry-fault/analysis.md) and
[32-row CSV](../../experiments/proto/mapping-retry-fault/measurements.csv)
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
