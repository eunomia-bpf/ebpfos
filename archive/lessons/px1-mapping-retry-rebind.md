# A pinned file did not bind the address used by native retry

Retaining the original callback's file does not bind the address the caller looks up after retry. One load can finish an old callback and then fault through a newly installed VMA, with each object keeping its own original methods. [Native relookup control](../../experiments/proto/archive/process-versions/mapping-retry-rebind/analysis.md).

## What happened

On 2026-10-10, [b7d84086](https://github.com/eunomia-bpf/ebpfos/commit/b7d84086) published the control and CSV. Native Linux 7.1.8 #63 ran with four vCPUs/512 MiB, GCC 13.3.0/GNU ld 2.42 and a static C++17 client. No BPF load, compiled restart, migration or old-code retirement occurred. [Identity and scope](../../experiments/proto/archive/process-versions/mapping-retry-rebind/analysis.md).

The [native KVM prototype](../../experiments/proto/archive/process-versions/mapping-retry-rebind/README.md)
unmaps an original VMA while its file fault sleeps with a get_file reference,
then installs another file at exactly the same address. All 32 cases pass.
The original callback resumes through its original file, validates original
state, puts the pin and returns VM_FAULT_RETRY. The native load reads
replacement bytes in every case. Sixteen cold replacements receive a new
fault with TRIED; sixteen prefaulted replacements need no further callback.
All 64 objects, 192 pages and 32 file pins are released.

## Root cause

The trap is treating a file pin as a binding of the next address lookup.
The pin protects the entered callback's file and private endpoint; it does
not retain the removed VMA at that address. Linux re-finds the current VMA
and uses its object's methods. An original callback and a later retry can
therefore use different objects during one user load, while each callback
itself finishes in its own implementation.

The separate [numeric address versus field migration lesson](retry-byte-address-versus-field-migration.md) records the different-layout counterexample: relookup preserves the original byte address, whose replacement bytes need not represent the same conceptual field. This is address reuse, not BTF migration. [Observed values](../../experiments/proto/archive/process-versions/mapping-retry-rebind/analysis.md).

Local [`x86 fault handling`](../../kernel/arch/x86/mm/fault.c) sets
FAULT_FLAG_TRIED and re-finds VMA after VM_FAULT_RETRY.
[`Fault core`](../../kernel/mm/memory.c) returns early on retry; it does not
install a page from the removed VMA. The original pin follows the pattern in
[`maybe_unlock_mmap_for_io`](../../kernel/mm/internal.h). The writer retains
allocation independently and writer/control files pin native code. Callback
counters alone do not establish machine-frame quiescence; no old-code
reclamation or eBPF switch was performed.

The [analysis](../../experiments/proto/archive/process-versions/mapping-retry-rebind/analysis.md) and
[32-row CSV](../../experiments/proto/archive/process-versions/mapping-retry-rebind/measurements.csv)
cite `results/px1-mapping-retry-rebind-20261010a/`, retained compressed.
Native old unmap bodies take 3.07–21.91 µs; replacement mmap takes
2.46–13.80 µs. Intentional 10/40 ms gates dominate read elapsed time. Raw
retains the TSC-instability diagnostic, three exactly joined serial splits
and the long full unmap ioctl including its entry wait. These are limited
fixture timings, not benchmark rankings, migration pauses or latency bounds.
No restart transformation or BTF layout migration ran. LS owns the index.

## Options and trade-offs

Reusing the saved original object for the retry avoids another lookup but changes all measured replacement reads. Re-finding the current VMA preserves Linux virtual-address and method selection, at the source's locking/fault work; the original pin still protects only the already-entered callback. Pinning the VMA/address across the whole sleep would block the tested replacement and change the source protocol. A compiled restart needs distinct captured owners and new lookup state, with compiler/runtime effort and no demonstrated stock or timing benefit here. A numerically unchanged address supplies no general lifetime authority. [Source paths and result](../../experiments/proto/archive/process-versions/mapping-retry-rebind/analysis.md), [design P4/P5](../../docs/design.md).

## Decision and rule location

[Design P4 and Safety](../../docs/design.md) requires faithful restart and whole-call behavior. Preserve the entered callback's referenced file separately from the caller's next VMA lookup. This fixture uses native retry, not a landed eBPF runtime rule or migration. [Actual protocol](../../experiments/proto/archive/process-versions/mapping-retry-rebind/analysis.md).

## Notice it early

Replace the mapping while an original callback sleeps, keep its file reference alive, and check original callback identity separately from the retry's bytes and methods. Include cold and prefaulted replacements: absence of a second callback need not mean the original mapping survived. Distinguish full ioctl time waiting for entry from actual teardown; the recorded long case is not a migration pause. [32-case extract](../../experiments/proto/archive/process-versions/mapping-retry-rebind/measurements.csv).

## Related lessons

[Pin outlives VMA close](px1-mapping-retry-fault.md), [numeric address and field identity](retry-byte-address-versus-field-migration.md), [descriptor rebinding during entered pipe calls](px1-pipe-inflight-fd-rebind.md), [RCU reload versus saved pointer](rcu-protection-does-not-freeze-parent.md).
