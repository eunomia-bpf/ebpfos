# Hard-interrupt SIMD permission depended on the interrupted FPU scope

Non-sleepable entry with IRQs disabled did not identify whether SIMD
registers were available. Integer SIMD moves still used the caller's
architectural floating-point register state.

## What happened

On 2026-10-10, the [native interrupt/FPU control](../../experiments/proto/archive/native-abi/interrupt-fpu-ownership/analysis.md)
completed two four-vCPU KVM runs, each with 192 cases and actual hard timer
interrupts. Both ordinary-kernel controls permitted 64 interrupt-side FPU
begin/end pairs and produced the expected callback words. Over an active
kernel FPU scope, all 64 guarded callbacks refused SIMD and preserved both
caller XMM0 words. All 64 deliberate guard bypasses instead overwrote both
caller words with the interrupt's pattern.

Across both runs, 256 caller words survived the guarded controls and 256
changed in the deliberate negatives. All entries were hard interrupts on
CPU 1 with IRQs disabled. Context restoration, expected-outcome checks and
timeouts passed, with zero guest exits. No warning or clock notice occurred.
The second carrier explicitly joins its worker before permitting module
removal; the first source and its successful observations remain retained.

## Root cause

The image's `irq_fpu_usable()` checks per-CPU kernel FPU availability, and
for hard interrupts additionally requires an unmasked bottom-half state.
The kernel FPU critical section marks the registers unavailable and masks
bottom halves. A normal hardware interrupt does not preserve the live
kernel XMM scratch for a callback that disregards those conditions.
[Image-revision x86 FPU code](https://github.com/eunomia-bpf/ebpfos-linux/blob/b809cfaaf37b/arch/x86/kernel/fpu/core.c).
Source inspection explains the predicate; both exclusion conditions changed
together in this experiment, so their individual effect was not isolated.
The direct register snapshots establish the measured scratch corruption.

## Options and trade-offs

Respecting the source's permission test preserves the interrupted scratch,
but requires deferring any operation that needs unavailable registers.
Unconditionally using SIMD in these entries changed every live caller word
in the negative controls. Saving/restoring a selected register might look
sufficient for this one move, but would require a valid source protocol for
the full architectural state and nested contexts; it was not tested here.
Preserving FPU critical sections and their context predicates costs their
actual compiler closure and retains the Linux behavior. A bounds check on
the two memory words cannot establish ownership of XMM0.

## Decision and rule location

Preserve source-defined machine-register ownership, entry predicates and
exclusion scopes. [Design P4/P7/P8](../../docs/design.md) owns faithful machine
operations and correct contexts. No product rule, compiler pass, verifier
change or kernel path was introduced. These native x86 observations are
not BPF admission or a portable interrupt-side FPU API guarantee; the
[generic API](https://docs.kernel.org/core-api/floating-point.html) only
guarantees its critical-section calls from process context. NMI nesting,
full FP-state preservation and userspace state were not tested.

Raw `results/px3-interrupt-fpu-ownership-20261010-01/` and
`results/px3-interrupt-fpu-ownership-20261010-02/` remain compressed. The
linked README analyzes both and adjacent [392-row CSV](../../experiments/proto/archive/native-abi/interrupt-fpu-ownership/measurements.csv)
retains all 384 cases/interrupts, actual context counts, timings and zero
exits. Both original archives pass full gzip checksums; no transport
recovery occurred. Native Linux #63, GCC 13.3.0, QEMU 8.2.2 / AMD EPYC 7R12.
Wait timings include the 500 µs timer; no compiled or physical latency follows.

## Notice it early

Hold a distinct SIMD value live in an interrupted FPU scope, compare a
permission-respecting callback against a private-scratch negative, and
snapshot the caller after return. Record actual hardirq, softirq, preemption
and IRQ states; join timer callbacks and the worker before module removal.

## Related lessons

- [Native compiler attributes and early SIMD](native-bridge-target-attributes.md).
- [Hard IRQ entry over softirq state](hardirq-nests-over-softirq.md).
- [Nested stack scratch preservation](stack-barrier-nested-entry.md).
