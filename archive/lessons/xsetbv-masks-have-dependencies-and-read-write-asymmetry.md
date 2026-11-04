# XSETBV masks have dependencies and read/write index asymmetry

Supported processor-state bits do not form an arbitrary valid write mask.
Mandatory and dependent bits, writable indices and failure effects remain
part of the instruction's contract even when a related read succeeds.

## What happened

On 2026-10-10 [35fa2f72](https://github.com/eunomia-bpf/ebpfos/commit/35fa2f725750a6587a238c1248a639308a22f2ae)
published the following control.

The [native XSETBV prototype](../../experiments/proto/archive/native-abi/xsetbv-feature-dependencies/README.md)
ran 224 calls in one four-vCPU KVM guest, including 112 hard timers. Its
analysis cites `results/px3-xsetbv-feature-dependencies-20261010-01/`; the
adjacent [228-row CSV](../../experiments/proto/archive/native-abi/xsetbv-feature-dependencies/measurements.csv)
retains full input registers, observed/restored masks, vectors and contexts.

CPUID's supported XCR0 mask and the original enabled mask were both 7.
Masks 1, 3 and 7 succeeded in all 96 writes. Zero and mask 5 were subsets
of that supported mask, yet failed in all 64 attempts: mandatory x87 state
cannot be cleared, and AVX cannot be enabled without SSE. Setting bit 63
failed in another 32. Optional index-1 reading succeeded at setup with
value 2, but all 32 index-1 writes failed even with the original legal mask.
Every failed write retained the original XCR0. All 112 clean/dirty upper
parent-register pairs had identical outcomes.

The actual guest is Linux 7.1.8-b809cfaaf37b-dirty #63, GCC 13.3.0/GNU
ld 2.42, QEMU 8.2.2 on AMD EPYC 7R12. The
[saved assessment](../history/data/px3-xsetbv-feature-dependencies-20261010-01.md)
retains complete attempted/observed/restored state. One hard callback also
has a soft-IRQ bit; that overlapping work is untraced. Exception error codes
and FPU data were not measured.

## Root cause

The [Intel XSETBV reference](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-2c-manual.pdf#page=624)
distinguishes the valid index, low register halves, mandatory bit and dependent
bits. Frozen Linux `b809cfaaf37b:arch/x86/include/asm/fpu/xcr.h`, retained in
raw source, passes both halves of the full 64-bit value to the instruction.
Linux's existing `EX_TYPE_FAULT` recovery supplied vector 13 through RAX;
full RDX/RCX inputs and flags survived. All full original XCR0 and context
checks passed after restoration inside each assembly window.

A supported-bit subset test omits dependency constraints. A readable index
does not establish a write contract. These distinctions were independently
varied in the native fixture; no failed write was reinterpreted as successful
narrowing or restoration of unobserved FPU contents.

## Options and trade-offs

These compiler choices are inferred from the [control](../../experiments/proto/archive/native-abi/xsetbv-feature-dependencies/README.md).
Checking only unsupported bits is simpler and misclassifies masks 0 and 5.
Dropping the upper value half would turn the bit-63 failure into another
operation. Reusing XGETBV's valid indices also loses the index-1 write fault.
Preserving source initialization dependencies, full low EDX:EAX operands and
the exception continuation costs instruction/control-state analysis, while
ignoring unused parent halves follows the measured pairs. A KOperation
still requires its proof contract and normal verifier admission; the native
control establishes no BPF implementation. [Design P1/P3/P4/P8](../../docs/design.md)
requires those source effects with unchanged budgets. Window timings include
attempt/restoration writes, reads, snapshots and clocks, not isolated cycles
or compiled/native performance.

## Decision and rule location

For compiler and bootstrap semantics, supported bits are not an arbitrary
validity mask: preserve the source's dependency checks, initialization order
and failure continuation. Readability does not imply writability of an index.
A failed write's retained control state and software recovery effects differ
from a successful narrowed write. This follows [design.md](../../docs/design.md)'s
instruction semantics and adds no verifier rule. The control did not test
BPF admission, boot handoff, FPU register contents, ownership transfer or an
NMI protocol; restoring XCR0 here is not evidence of full FPU-data restoration.

The [probe](../../experiments/proto/archive/native-abi/xsetbv-feature-dependencies/probe.c) and
adjacent CSV own these native observations. [Design Compilation and Bootstrap](../../docs/design.md)
own faithful instruction/section semantics and initialization order; no
product write-mask shortcut or new verifier rule is established here.

## Notice it early

Include supported subsets that violate a dependency, a legal changed mask,
an unsupported high bit and a readable but unwritable index. Vary ignored
parent halves separately from the full write value. Check retained state
after failure and restored state before C resumes; record recovery registers
separately from architectural inputs and FPU-data contents.

## Related lessons

[XGETBV control state](xgetbv-needs-control-state-and-index-specific-semantics.md),
[WRMSR widths](wrmsr-parent-bits-and-msr-bits-have-different-contracts.md),
[safe MSR recovery](msr-safe-fault-status.md).
