# XGETBV needs OS control state and index-specific semantics

Advertised instruction support does not establish the current OS enable state
or the meaning of every index. Treating every read as one enabled mask loses
dynamic state and the source's failure continuation.

## What happened

On 2026-10-10 [16b5770b](https://github.com/eunomia-bpf/ebpfos/commit/16b5770b2843eadb1645b6d6130965d2ab3a5e45)
published the following control.

The [native XGETBV prototype](../../experiments/proto/archive/native-abi/xgetbv-control-state/README.md)
ran 256 calls in one four-vCPU KVM guest, including 128 hard timers. Its
analysis cites `results/px3-xgetbv-control-state-20261010-01/`; the adjacent
[260-row CSV](../../experiments/proto/archive/native-abi/xgetbv-control-state/measurements.csv)
retains complete register/control-state results, vectors, contexts and timings.

XSAVE and optional XGETBV index 1 were supported. With CR4.OSXSAVE enabled,
index 0 returned 7 in all 32 calls and index 1 returned 2 in all 32. The
latter describes in-use state, not the OS-enabled mask. Invalid indices
2 and `0xffffffff` recovered with vector 13 in all 64 calls. Clearing
OSXSAVE changed every index, including valid 0 and 1, to vector 6 in all
128 calls. Nonzero RCX upper halves changed none of the paired exception
classes. Every full original CR4, XCR0 check, flag and context was restored.
No warning, timeout or semantic failure occurred.

The actual guest is Linux 7.1.8-b809cfaaf37b-dirty #63, GCC 13.3.0/GNU
ld 2.42, QEMU 8.2.2 on AMD EPYC 7R12. IRQ-disabled windows restore CR4
before C resumes, followed by independent CR4/XCR0 checks. The
[saved assessment](../history/data/px3-xgetbv-control-state-20261010-01.md)
retains setup, full registers, actual vectors and unmeasured error codes.

## Root cause

The [Intel instruction reference](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-2c-manual.pdf#page=592)
distinguishes the OSXSAVE enable bit, index selection and optional in-use
subset. Linux's actual `EX_TYPE_FAULT` handler returned the vectors through
RAX. Frozen `b809cfaaf37b:arch/x86/mm/extable.c`, retained in raw source, writes
that field explicitly. Full RDX remained the original sentinel on faults,
whereas successful instructions cleared both result parents' upper halves.
Thus an exception continuation cannot be modeled as a successful zero read.

Capability, OS enable state and indexed state are separate contracts. The
producer varies enable state and index independently; the dynamic in-use
subset and exception precedence are observed, not derived from a feature bit.
The cause of timing outliers was not traced.

## Options and trade-offs

These compiler choices are inferred from the [control](../../experiments/proto/archive/native-abi/xgetbv-control-state/README.md).
Using CPUID alone is cheap but admits a read that faults with OS support
disabled. Replacing index 1 by index 0 reduces state modeling effort and changes
the value. Treating recovery as a zero result loses the Linux handler's writes
and surviving registers. Preserving the actual index, source initialization
order and exception-table continuation requires control-state and section
analysis in the MC lifter. A KOperation still needs its per-instruction contract
and ordinary verifier checks; this native experiment supplies neither BPF
admission nor a proof of that implementation. This effort fits
[Design P1/P3/P4/P8](../../docs/design.md) without a budget change. Timings include CR4
writes/reads, snapshots, recovery and clocks; they isolate no opcode cost.

## Decision and rule location

For compilation and bootstrap, preserve the source's feature/control-state
initialization before these reads, the chosen index and its exception-table
contract. CPUID capability alone does not make the read safe, and index 1
cannot be substituted with index 0's enabled mask or assumed constant across
FPU-state changes. This follows [design.md](../../docs/design.md)'s instruction and
bootstrap semantics; it adds no verifier rule. This was native AMD/KVM
execution, without BPF admission, boot handoff, XCR writes, FPU ownership
changes or an NMI protocol test.

The [probe](../../experiments/proto/archive/native-abi/xgetbv-control-state/probe.c) and its
adjacent CSV own the native observation. [Design Compilation and Bootstrap](../../docs/design.md)
own faithful instruction/section interpretation and OS initialization. No
product constant-mask lowering or new verifier rule is established here.

## Notice it early

Vary capability, OS enable state and valid/invalid indices separately. Record
the full successful result and fault continuation, including registers that
the handler leaves unchanged. Restore control state before ordinary code and
check it independently. Keep the actual machine identity and distinguish
control-state restoration from FPU-data or ownership correctness.

## Related lessons

[XSETBV dependencies](xsetbv-masks-have-dependencies-and-read-write-asymmetry.md),
[TSC_AUX initialization](tsc-aux-label-needs-cpu-initialization-contract.md),
[WRMSR widths](wrmsr-parent-bits-and-msr-bits-have-different-contracts.md).
