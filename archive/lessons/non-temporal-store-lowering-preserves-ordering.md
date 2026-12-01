# A non-temporal store cannot become an ordinary store

Lifting MOVNTI to an ordinary LLVM store would preserve a simple final-value test while losing the source instruction's non-temporal write behavior and ordering requirements. The compiler must carry the actual machine operation, its destination footprint and the source fence separately; a missing emitter must not be disguised as a pointer or verifier repair. This distinction follows the [implemented MC rule](https://github.com/eunomia-bpf/ebpfos/commit/fdd7586d856296a7faf962248c51e8dfb2b69673) and the separate [native publication control](non-temporal-stores-before-completion.md).

## What happened

On 2026-10-10, [fdd7586d](https://github.com/eunomia-bpf/ebpfos/commit/fdd7586d856296a7faf962248c51e8dfb2b69673) added MC-opcode lowering for ordinary 32- and 64-bit MOVNTI. The [batch report](../../experiments/p-asm-files/BATCH.md) and [139-row extract](../../experiments/p-asm-files/ntstores-20261010.csv) cite `results/p-ntstores-20261010/`, archived as `results/p-ntstores-20261010.tar.gz`. The original `__memcpy_flushcache` changed from a first-site assembly refusal to a 172-instruction object. Loading stopped at missing `boot_cpu_data` BTF before stock instruction checking; the Linux body never executed and earned zero original admissions. The unchanged 120-function MC census retained 34 definitions, 47 aliases, 39 unavailable functions, one additional caller-context definition and 79 inline bindings.

The family control compared 1,024 separate native/BPF KVM cases, both widths, unaligned destinations, guard observations, full input registers and CF/ZF/SF/OF/PF. It retained the source SFENCE. Stock checking processed 828 instructions; NULL and an eight-byte store at offset 25 in a 32-byte map rejected. Eight host MC controls covered four width/address positives and missing descriptor, LOCK, GS and 32-bit-address refusals; protected-store and REP checks also passed. The [report](../../experiments/p-asm-files/BATCH.md) identifies LLVM 18.1.3, canonical native Linux #10 and derived Linux #1, with unchanged verifier rules and budgets. These checks establish the reported bounded data/flag behavior, not concurrent publication, cache effects, arbitrary faults or WK gain.

## Root cause

The [emitter patch](https://github.com/eunomia-bpf/ebpfos/blob/fdd7586d/tools/componentizer/plan/asm_function_lifter.h) explicitly preserves registers and flags, attaches a four/eight-byte write footprint, and leaves ordering at the source fence. The inference is that substituting a normal IR store would discard a machine effect that ordinary value transport does not express. The family baseline's first TEST diagnostic likewise did not identify every missing instruction in its sequence; the [extract](../../experiments/p-asm-files/ntstores-20261010.csv) retains both that failure and the MOVNTI repair.

## Options and trade-offs

- **Ordinary LLVM store:** simplest emission and potentially fewer calls, but loses the source streaming-write effect. Equal final bytes after SFENCE cannot justify it under [design P4](../../docs/design.md#required-properties).
- **Add a fence automatically:** may make a publication fixture appear correct, but strengthens source ordering and adds an unmeasured cost. It does not preserve the source instruction sequence or establish a generic Linux transformation.
- **One KOperation per actual width, with a typed footprint and the original fence:** the implemented choice preserves machine meaning and lets stock argument checks reject the measured NULL/out-of-bounds cases. It requires matching image descriptors/BTF and compiler work; the family report supplies no universal cost result. This fits [design P1–P4](../../docs/design.md#required-properties), while the unadmitted original remains an obligation.
- **Leave unsupported contexts unresolved:** keeps LOCK, GS and unsupported address forms honest, at the cost of incomplete compilation. The [host controls](https://github.com/eunomia-bpf/ebpfos/blob/fdd7586d/tools/componentizer/plan/test_asm_ntstore.py) test these refusals rather than silently generalizing the ordinary form.

## Decision and rule location

The rule lives in the [MC lifter](https://github.com/eunomia-bpf/ebpfos/blob/fdd7586d/tools/componentizer/plan/asm_function_lifter.h) and [KOperation recipes](https://github.com/eunomia-bpf/ebpfos/blob/fdd7586d/tools/componentizer/plan/koperation_data.h); [design.md](../../docs/design.md#compilation) owns instruction-faithful compilation and [CONTRIBUTING.md](../../CONTRIBUTING.md) owns unchanged verifier semantics. WK admission remains pending in the cited report; this lesson adds no product rule or execution claim.

## Notice it early

Use the [family driver](https://github.com/eunomia-bpf/ebpfos/blob/fdd7586d/archive/experiments/p-inline-asm/ntstore_driver.c) to inspect width, address, flags and registers, then separately inspect publication ordering and the complete original load. A passing post-fence value comparison and emitted source object must not substitute for either check. This is a proposed review method grounded in the distinct recorded outcomes.

## Related lessons

[Streaming-store completion](non-temporal-stores-before-completion.md), [machine flags and atomicity](machine-flags-and-atomicity.md), [missing image bindings](mc-rule-without-image-binding.md), [operand footprint versus call effects](operand-footprint-not-call-effects.md), and [first emitted failure attribution](first-emitted-failure-attribution.md).
