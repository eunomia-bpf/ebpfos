# Weak alignment split a full-width per-CPU read

Lowering a machine read to LLVM memory operations must carry real source alignment as well as its value type. Otherwise the backend may emit a different memory-access sequence.

## What happened

On 2026-10-10 [84fbdb97](https://github.com/eunomia-bpf/ebpfos/commit/84fbdb97) records an eight-byte GS source read lowered with alignment one and split into byte loads. Using the source object’s alignment restored the full-width access. The [preparer](../../tests/typed-kernel-memory/prepare.cpp) combines symbol alignment with the constant offset. Final BPF and JIT exports are in `results/u-typed-memory-20261010.tar.gz`; [the report](../../tests/typed-kernel-memory/README.md) distinguishes load-only per-CPU observations from the 64 executed device-pointer cases.

The same compiler fact appeared on 2026-09-18: [473f12ef](https://github.com/eunomia-bpf/ebpfos/commit/473f12ef) compared an i64 access with alignment one (22 BPF instructions) against alignment eight (one). [a59d3700](https://github.com/eunomia-bpf/ebpfos/commit/a59d3700) records wide memory primitives reducing memset from 101 to 37, memcpy from 90 to 57 and memmove from 89 to 56 instructions. These are emitted-code observations from the old route, not a Linux throughput measurement or proof of dynamic extents. Retaining genuine alignment can improve emission; inventing alignment remains unsound.

The September 8 [pointer-load repair](https://github.com/eunomia-bpf/ebpfos/blob/04cb96a0/results/pointer-load-alignment-20260908/repair-evidence.md) predates those comparisons. The old lowering forced align 1 even for aligned volatile source reads; the same align-8 input emitted eight byte reads before repair and one 64-bit read after it. The regenerated image grouped 1,664 source loads, including 71 volatile loads, by actual alignment/volatility. Forty-nine host tests passed. The real four-vCPU compiler run still failed its scalar boot-pointer dereference after 18 processed instructions, raw results/upstream-jit-busybox-compiler-20260908-aligned-pointer-loads-v58/. This fixes access shape, not pointee lifetime, authority or workload admission.

## Root cause

The diagnostic discarded a source alignment fact while materializing the helper-selected address. The backend therefore lacked the fact needed for its full-width access.

## Options and trade-offs

Inventing stronger alignment is unsound; conservatively weakening a known alignment can change instruction width and possibly concurrent observations (the latter is an inference, not a tested race here). Retaining the actual object-and-offset alignment costs little and preserves the source access shape. Keeping the GS operation as a faithful KOperation needs separate emission evidence. P1/P4 require both; stock verification remains unchanged, and no throughput benefit was measured.

## Decision and rule location

[Design Compilation/P4](../design.md) owns faithful memory operations. The diagnostic’s [C++ preparation](../../tests/typed-kernel-memory/prepare.cpp) carries actual alignment; it is not a product per-CPU rollout.

## Notice it early

Compare emitted access widths and volatility with the source operation, including offset alignment. A matching scalar value in a private fixture cannot establish SMP access semantics.

## Related lessons

[source alignment versus verifier storage](source-alignment-versus-verifier-storage.md), [machine flags and atomicity](machine-flags-and-atomicity.md), [percpu pointer cpu identity](percpu-pointer-cpu-identity.md).
