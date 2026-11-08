# Weak alignment split a full-width per-CPU read

Lowering a machine read to LLVM memory operations must carry real source alignment as well as its value type. Otherwise the backend may emit a different memory-access sequence.

## What happened

On 2026-10-10 [84fbdb97](https://github.com/eunomia-bpf/ebpfos/commit/84fbdb97) records an eight-byte GS source read lowered with alignment one and split into byte loads. Using the source object’s alignment restored the full-width access. The [preparer](../../tests/typed-kernel-memory/prepare.cpp) combines symbol alignment with the constant offset. Final BPF and JIT exports are in `results/u-typed-memory-20261010.tar.gz`; [the report](../../tests/typed-kernel-memory/README.md) distinguishes load-only per-CPU observations from the 64 executed device-pointer cases.

The same compiler fact appeared on 2026-09-18: [473f12ef](https://github.com/eunomia-bpf/ebpfos/commit/473f12ef) compared an i64 access with alignment one (22 BPF instructions) against alignment eight (one). [a59d3700](https://github.com/eunomia-bpf/ebpfos/commit/a59d3700) records wide memory primitives reducing memset from 101 to 37, memcpy from 90 to 57 and memmove from 89 to 56 instructions. These are emitted-code observations from the old route, not a Linux throughput measurement or proof of dynamic extents. Retaining genuine alignment can improve emission; inventing alignment remains unsound.

The September 8 [pointer-load repair](https://github.com/eunomia-bpf/ebpfos/blob/04cb96a0/results/pointer-load-alignment-20260908/repair-evidence.md) predates those comparisons. The old lowering forced align 1 even for aligned volatile source reads; the same align-8 input emitted eight byte reads before repair and one 64-bit read after it. The regenerated image grouped 1,664 source loads, including 71 volatile loads, by actual alignment/volatility. Forty-nine host tests passed. The real four-vCPU compiler run still failed its scalar boot-pointer dereference after 18 processed instructions, raw results/upstream-jit-busybox-compiler-20260908-aligned-pointer-loads-v58/. This fixes access shape, not pointee lifetime, authority or workload admission.

The complete [September 8 repair and authored control](https://github.com/eunomia-bpf/ebpfos/commit/04cb96a0db67704dc898018f72528115fb465879) distinguish three inputs: volatile align 8, volatile align 1 and an ordinary load with omitted alignment. The emitted helper keeps the explicit alignment when present and keeps it omitted for the ABI case; it does not replace omission with an invented numeric guarantee. The fixture compiles actual BPF and checks eight `0x71` byte loads for align 1 versus one `0x79` doubleword load for the other two inputs. The [retained before/after extract](https://github.com/eunomia-bpf/ebpfos/blob/04cb96a0db67704dc898018f72528115fb465879/results/pointer-load-alignment-20260908/compiler-differential.json) records 23 versus two helper instructions for its align-8 input. That is emitted code size, not measured latency, atomicity or a concurrent torn-pointer observation.

The [full-image extract](https://github.com/eunomia-bpf/ebpfos/blob/04cb96a0db67704dc898018f72528115fb465879/results/pointer-load-alignment-20260908/image-evidence.json) accounts for the 1,664 source loads as 12 ordinary align-16, one ordinary align-64, 1,580 ordinary align-8 and 71 volatile align-8 loads. Each of these four generated helper bodies has a doubleword read and return. None of these image groups is the omitted-alignment or align-1 case from the authored control. The [generation log](https://github.com/eunomia-bpf/ebpfos/blob/04cb96a0db67704dc898018f72528115fb465879/results/pointer-load-alignment-20260908/generator.log) explicitly retains execution_ready=0; source-image accounting is not 1,664 independent guest reads or a workload result.

The [whole failed guest stream](https://github.com/eunomia-bpf/ebpfos/blob/04cb96a0db67704dc898018f72528115fb465879/results/upstream-jit-busybox-compiler-20260908-aligned-pointer-loads-v58/stdout.log) contains the repaired doubleword read at instruction 139613, whose result the verifier still records as scalar. The later offset-56 dereference at 142407 refuses with `R0 invalid mem access 'scalar'`; two such helper returns and null comparisons did not supply a typed pointee. It reports errno 13 and guest failure after 18 processed instructions. The [identity record](https://github.com/eunomia-bpf/ebpfos/blob/04cb96a0db67704dc898018f72528115fb465879/results/upstream-jit-busybox-compiler-20260908-aligned-pointer-loads-v58/identity.txt) names modified kernel b9f21ad1, donor_assisted=true and zero_donor=false. The boot stream confirms four online CPUs and the native runtime. The [status extract](https://github.com/eunomia-bpf/ebpfos/blob/04cb96a0db67704dc898018f72528115fb465879/results/upstream-jit-busybox-compiler-20260908-aligned-pointer-loads-v58/status.txt) says failed even though QEMU exited zero, as the [separate outcome lesson](qemu-exit-ignored-after-success-markers.md) explains. No unchanged-stock-kernel success, emitted JIT artifact or BusyBox execution follows from the repaired access shape.

## Root cause

The diagnostic discarded a source alignment fact while materializing the helper-selected address. The backend therefore lacked the fact needed for its full-width access.

## Options and trade-offs

Inventing stronger alignment is unsound; conservatively weakening a known alignment can change instruction width and possibly concurrent observations (the latter is an inference, not a tested race here). Retaining the actual object-and-offset alignment costs little and preserves the source access shape. Keeping the GS operation as a faithful KOperation needs separate emission evidence. P1/P4 require both; stock verification remains unchanged, and no throughput benefit was measured.

For the retired direct-symbol pointer-load helper, separating bodies by source alignment and volatility preserves those particular IR facts at small grouping effort and adds generated helpers. Explicitly unaligned sources still need the backend's legal sequence; assigning them align 8 merely to reduce instructions would invent a source guarantee. The retained control covers those three shapes, while the full image supplies four different observed groups. General assembly lowering must derive alignment from the actual object and displacement and preserve every relevant source observation; this diagnostic text matcher is not today's C++ product architecture. Complete typed storage and pointer-use admission remains a separate memory-model obligation. No measured performance or admission gain is claimed for the extra helper groups. [Repair and control](https://github.com/eunomia-bpf/ebpfos/commit/04cb96a0db67704dc898018f72528115fb465879), [image groups](https://github.com/eunomia-bpf/ebpfos/blob/04cb96a0db67704dc898018f72528115fb465879/results/pointer-load-alignment-20260908/image-evidence.json), [current compilation and memory model](../../docs/design.md).

## Decision and rule location

[Design Compilation/P4](../../docs/design.md) owns faithful memory operations. The diagnostic’s [C++ preparation](../../tests/typed-kernel-memory/prepare.cpp) carries actual alignment; it is not a product per-CPU rollout.

## Notice it early

Compare emitted access widths and volatility with the source operation, including offset alignment. A matching scalar value in a private fixture cannot establish SMP access semantics.

Check explicit and omitted alignment separately in the emitted code, and report full-image group counts separately from fixture cases. Then follow the loaded value into its actual dereference: one wide load can still yield a scalar with no typed object authority. A concurrency control for torn reads remains an unexecuted proposal in the September record, rather than an inference promoted to a measured defect. [Actual fixture and repaired matcher](https://github.com/eunomia-bpf/ebpfos/commit/04cb96a0db67704dc898018f72528115fb465879), [actual failed use](https://github.com/eunomia-bpf/ebpfos/blob/04cb96a0db67704dc898018f72528115fb465879/results/upstream-jit-busybox-compiler-20260908-aligned-pointer-loads-v58/stdout.log).

## Related lessons

[source alignment versus verifier storage](source-alignment-versus-verifier-storage.md), [machine flags and atomicity](machine-flags-and-atomicity.md), [percpu pointer cpu identity](percpu-pointer-cpu-identity.md).

## Aggregate observer crossed scalar fields

The [October 11 GS store control](../archive/experiments/u-imports/percpu-stores-20261011.md)
verified all four exact stores, then rejected an optimized eight-byte observation
spanning byte/neighbor/half/word members: `access beyond the end of member byte`.
The instruction-family control now observes each field with its explicit volatile
source width, identically in native and BPF arms. This repairs the diagnostic,
not general aggregate-copy lowering; stock BTF checks remain intact. Raw failed
`retry-libbpf/` and successful `final-fields/` attempts are retained under
`results/u-percpu-stores-20261011/`.
