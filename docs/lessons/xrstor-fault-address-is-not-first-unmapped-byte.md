# XRSTOR faults named the last AVX byte rather than the guard boundary

The [native fault-address prototype](../../experiments/proto/xrstor-fault-address/README.md)
moved the mapped XRSTOR64 source boundary through its header and AVX area.
In one AMD EPYC 7R12 / KVM guest, all 144 AVX selections with only
576/640/768 mapped bytes faulted with CR2 equal to source offset 831,
the last byte of the 832-byte enabled state area. That address is
255/191/63 bytes beyond the first unmapped byte, respectively. All
96 selections with AVX marked absent report the same endpoint. A fault
address need not name the first unmapped byte of this machine operation.

With the source entirely unmapped, 72 attempts report offset 0. With
512 legacy bytes mapped and the header unmapped, 72 report offset 512.
Complete mapped areas succeed in 144 calls, including a buffer ending
exactly at the guard; three shortened buffers succeed in 72 SSE-only
calls. This extends the
[absent-state footprint lesson](xrstor-absent-state-does-not-shorten-mapped-footprint.md)
with actual exception addresses rather than inferred ones.

CR2 is sampled inside the IRQ-disabled attempt/recovery assembly window.
All 216 successful attempts retain their incoming CR2; 144 still name
this probe's guard from an earlier fault. Four faults change its previous
value, while repeated faults write the same recorded address. The fault
marker and recovered vector 14 distinguish a current failure from stale
exception-address state. CR2 alone is not an outcome flag, and the
prototype does not restore it.

The [Intel memory-access description, section 13.13](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-1-manual.pdf#page=329)
allows accesses across the state components on which an execution operates.
This AMD/KVM result records reported addresses, not a memory-access trace
or a physical Intel result. The processor's address-selection mechanism,
error codes and full access order remain untraced. Compiler exception
handling must retain the actual address/status pair rather than substitute
a calculated first-unmapped address. No product rule was added.

The [analysis](../../experiments/proto/xrstor-fault-address/analysis.md)
cites `results/px3-xrstor-fault-address-20261010-01/`; adjacent
[508-row CSV](../../experiments/proto/xrstor-fault-address/measurements.csv)
retains all 504 cases, 216 successes, 288 faults, zero check failures and
exit 0. Executed sources and compressed raw remain available. No warning
occurred. Every case restores all four measured original YMM0 words and
MXCSR before C resumes; source memory, other registers, attempt flags
and context checks pass. All faulting snapshots retain observed state here,
but this finite control proves no general fault atomicity. Other FPU
registers, BPF admission, JIT, interrupts and boot handoff remain outside
its measured scope.
