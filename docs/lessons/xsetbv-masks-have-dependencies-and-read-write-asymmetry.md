# XSETBV masks have dependencies and read/write index asymmetry

The [native XSETBV prototype](../../experiments/proto/xsetbv-feature-dependencies/README.md)
ran 224 calls in one four-vCPU KVM guest, including 112 hard timers. Its
analysis cites `results/px3-xsetbv-feature-dependencies-20261010-01/`; the
adjacent [228-row CSV](../../experiments/proto/xsetbv-feature-dependencies/measurements.csv)
retains full input registers, observed/restored masks, vectors and contexts.

CPUID's supported XCR0 mask and the original enabled mask were both 7.
Masks 1, 3 and 7 succeeded in all 96 writes. Zero and mask 5 were subsets
of that supported mask, yet failed in all 64 attempts: mandatory x87 state
cannot be cleared, and AVX cannot be enabled without SSE. Setting bit 63
failed in another 32. Optional index-1 reading succeeded at setup with
value 2, but all 32 index-1 writes failed even with the original legal mask.
Every failed write retained the original XCR0. All 112 clean/dirty upper
parent-register pairs had identical outcomes.

The [Intel XSETBV reference](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-2c-manual.pdf#page=624)
distinguishes the valid index, low register halves, mandatory bit and dependent
bits. Frozen Linux `b809cfaaf37b:arch/x86/include/asm/fpu/xcr.h`, retained in
raw source, passes both halves of the full 64-bit value to the instruction.
Linux's existing `EX_TYPE_FAULT` recovery supplied vector 13 through RAX;
full RDX/RCX inputs and flags survived. All full original XCR0 and context
checks passed after restoration inside each assembly window.

For compiler and bootstrap semantics, supported bits are not an arbitrary
validity mask: preserve the source's dependency checks, initialization order
and failure continuation. Readability does not imply writability of an index.
A failed write's retained control state and software recovery effects differ
from a successful narrowed write. This follows [design.md](../design.md)'s
instruction semantics and adds no verifier rule. The control did not test
BPF admission, boot handoff, FPU register contents, ownership transfer or an
NMI protocol; restoring XCR0 here is not evidence of full FPU-data restoration.
