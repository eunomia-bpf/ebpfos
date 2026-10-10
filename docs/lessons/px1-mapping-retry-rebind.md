# A pinned file did not bind the address used by native retry

The [native KVM prototype](../../experiments/proto/mapping-retry-rebind/README.md)
unmaps an original VMA while its file fault sleeps with a get_file reference,
then installs another file at exactly the same address. All 32 cases pass.
The original callback resumes through its original file, validates original
state, puts the pin and returns VM_FAULT_RETRY. The native load reads
replacement bytes in every case. Sixteen cold replacements receive a new
fault with TRIED; sixteen prefaulted replacements need no further callback.
All 64 objects, 192 pages and 32 file pins are released.

The trap is treating a file pin as a binding of the next address lookup.
The pin protects the entered callback's file and private endpoint; it does
not retain the removed VMA at that address. Linux re-finds the current VMA
and uses its object's methods. An original callback and a later retry can
therefore use different objects during one user load, while each callback
itself finishes in its own implementation.

Byte-address meaning also survives layout differences. Same-layout controls
read the replacement's distinct page marker. In different-layout controls,
the original magic address points into replacement payload, and the native
load reads that payload word. Reusing the saved original object for lookup,
or relocating the saved pointer to follow the magic field, would change
these measured Linux results. This is address reuse, not state migration.

Local [`x86 fault handling`](../../kernel/arch/x86/mm/fault.c) sets
FAULT_FLAG_TRIED and re-finds VMA after VM_FAULT_RETRY.
[`Fault core`](../../kernel/mm/memory.c) returns early on retry; it does not
install a page from the removed VMA. The original pin follows the pattern in
[`maybe_unlock_mmap_for_io`](../../kernel/mm/internal.h). The writer retains
allocation independently and writer/control files pin native code. Callback
counters alone do not establish machine-frame quiescence; no old-code
reclamation or eBPF switch was performed.

The [analysis](../../experiments/proto/mapping-retry-rebind/analysis.md) and
[32-row CSV](../../experiments/proto/mapping-retry-rebind/measurements.csv)
cite `results/px1-mapping-retry-rebind-20261010a/`, retained compressed.
Native old unmap bodies take 3.07–21.91 µs; replacement mmap takes
2.46–13.80 µs. Intentional 10/40 ms gates dominate read elapsed time. Raw
retains the TSC-instability diagnostic, three exactly joined serial splits
and the long full unmap ioctl including its entry wait. These are limited
fixture timings, not benchmark rankings, migration pauses or latency bounds.
No restart transformation or BTF layout migration ran. LS owns the index.
