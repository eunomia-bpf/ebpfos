# XRSTOR faults named the last AVX byte rather than the guard boundary

A fault address is an observed machine result, not a calculated mapping boundary, and a saved exception register can outlive the fault that set it. Using either as a guessed status/address pair changes recovery semantics. The [native fault-address analysis](../../experiments/proto/archive/native-abi/xrstor-fault-address/analysis.md) measures both distinctions.

## What happened

On 2026-10-10, GCC 13.3, QEMU 8.2.2 and native Linux 7.1.8-b809cfaaf37b-dirty #63 ran this control in four-vCPU AMD/KVM. Its source, instruction snapshots and CSV retain actual exception status alongside CR2; the observations below are bounded to that guest.

The [native fault-address prototype](../../experiments/proto/archive/native-abi/xrstor-fault-address/README.md)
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

The [analysis](../../experiments/proto/archive/native-abi/xrstor-fault-address/analysis.md)
cites `results/px3-xrstor-fault-address-20261010-01/`; adjacent
[508-row CSV](../../experiments/proto/archive/native-abi/xrstor-fault-address/measurements.csv)
retains all 504 cases, 216 successes, 288 faults, zero check failures and
exit 0. Executed sources and compressed raw remain available. No warning
occurred. Every case restores all four measured original YMM0 words and
MXCSR before C resumes; source memory, other registers, attempt flags
and context checks pass. All faulting snapshots retain observed state here,
but this finite control proves no general fault atomicity. Other FPU
registers, BPF admission, JIT, interrupts and boot handoff remain outside
its measured scope.

## Root cause

The faulty inference substitutes a logical boundary for a processor-reported address, or treats retained CR2 as a current-fault flag. The [504-case report](../../experiments/proto/archive/native-abi/xrstor-fault-address/analysis.md) disproves those substitutions here. The mechanism selecting the endpoint and the full access sequence remain untraced.

## Options and trade-offs

Synthesizing the first unmapped address simplifies a model but disagrees with the measured exception result. Clearing CR2 in the observer changes machine state and cannot recover the missing status. Capturing actual address and recovery vector in the same assembly window preserves the source effect, at observation and machine-state implementation effort. It fits [Design P2/P4](../../docs/design.md#required-properties); typed memory bounds and stock load acceptance would still need separate evidence. The recorded windows include snapshots and original restoration, so they measure no isolated instruction or compiled overhead.

## Decision and rule location

No compiler rule was selected. [Design Architecture](../../docs/design.md#architecture) requires preserving the operation and Linux exception recovery; [the producer](../../experiments/proto/archive/native-abi/xrstor-fault-address/analysis.md) retains the measured address/status pairs.

## Notice it early

Vary the mapped prefix, include success after a fault, and record incoming CR2, actual trap vector and outgoing CR2 before ordinary C. The [508-row CSV](../../experiments/proto/archive/native-abi/xrstor-fault-address/measurements.csv) keeps success with stale addresses separate from faults.

## Related lessons

[Source mapping](xrstor-absent-state-does-not-shorten-mapped-footprint.md), [header format](xrstor-selection-keeps-header-and-mxcsr-obligations.md), [fault status and stores](fault-status-store-effects.md), [machine effects](machine-flags-and-atomicity.md).
