# A task's SIMD permission did not transfer to its masked hard interrupt

An availability query can stay true in the task while its nested interrupt
must refuse the same operation. Bottom-half masking alone exposed that
context-dependent distinction without any live task SIMD state.

## What happened

On 2026-10-10, the [native BH/FPU control](../../experiments/proto/archive/native-abi/interrupt-fpu-bh-masking/analysis.md)
completed 192 trials / 384 actual hard timer interrupts in four-vCPU KVM.
A CPU-1 worker held zero, one or two nested bottom-half masks, executed no
SIMD, and reported `irq_fpu_usable()` true at every task observation.

All 192 interrupt observations with a remaining mask reported false and
skipped SIMD. All 192 unmasked observations reported true, entered/exited
the kernel FPU scope, and produced both expected words. Releasing only the
inner of two masks left refusal intact in all 64 corresponding observations;
outer release restored permission in all 64. Task IRQs stayed enabled and
callbacks had IRQs disabled with actual hardirq state. Context restoration,
timeouts and expected-outcome checks passed; guest exit was zero.

## Root cause

The image's x86 availability function checks kernel FPU availability first.
Outside hardirq it returns true after that check. Inside hardirq it also
requires `softirq_count()` to be zero. Bottom-half disable increments that
count without starting a task FPU scope. This source inspection explains
why the same task-side true value coexists with interrupt-side false, and
why an inner release leaves the outer mask effective.
[Image-revision implementation](https://github.com/eunomia-bpf/ebpfos-linux/blob/b809cfaaf37b/arch/x86/kernel/fpu/core.c).
The previous [FPU ownership control](../../experiments/proto/archive/native-abi/interrupt-fpu-ownership/analysis.md)
changed masking and FPU ownership together; this experiment isolates masking.

## Options and trade-offs

Reusing a task-side permission value in the callback would permit SIMD in
all 192 entries where the fresh source check refuses it. Preserving that
check and the scope nesting costs their actual compiler closure and matches
the measured behavior. Replacing bottom-half disable with hardware IRQ
disable changes delivery and exclusion; it does not preserve the source
protocol. Deferring the operation until an allowed entry may fit a driver's
existing protocol, but this control does not implement such a change.
Permission values remain scalar observations, not entry-independent authority.

## Decision and rule location

Preserve entry-sensitive source predicates and nested exclusion state when
compiling machine operations. [Design P4/P7/P8](../../docs/design.md) owns faithful
machine behavior and correct contexts. No product rule, compiler pass,
verifier change or kernel path was introduced. This native non-RT x86
result supplies no BPF admission, NMI or PREEMPT_RT result, and no portable
interrupt-side FPU guarantee. The [generic API documentation](https://docs.kernel.org/core-api/floating-point.html)
only guarantees its critical-section calls from process context.

Raw `results/px3-interrupt-fpu-bh-masking-20261010-01/` remains compressed.
The linked README analyzes it and adjacent [388-row CSV](../../experiments/proto/archive/native-abi/interrupt-fpu-bh-masking/measurements.csv)
retains every stage, context count, verdict and timing. Its original archive
passes the full gzip checksum; no transport recovery or rerun occurred.
Native Linux #63, GCC 13.3.0, QEMU 8.2.2 / AMD EPYC 7R12. Wait timing includes
the requested timer; no compiled or physical-device latency follows.

## Notice it early

Query permission in both the task and actual interrupt, record remaining
mask depth and actual softirq/hardirq state, and test after inner and outer
release separately. Avoid task SIMD ownership when isolating the masking
predicate; join timers and the worker before releasing module code.

## Related lessons

- [Hard-interrupt FPU ownership](hardirq-simd-inherits-fpu-ownership.md).
- [Bottom-half disable versus serving softirq](bottom-half-disable-versus-softirq-entry.md).
- [Per-CPU pinning versus writer exclusion](percpu-pinning-versus-exclusion.md).
