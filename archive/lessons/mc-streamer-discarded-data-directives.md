# MC callbacks silently discarded source bytes before instruction binding

A parsed assembly stream is not an exact instruction binding if streamer callbacks discard data or padding. Comparing only the surviving opcode can accept extra source bytes as one KOperation.

## What happened

On 2026-10-05, a7d5474a reproduced seven streams incorrectly accepted as RDTSC: .zero, .space, .fill, .org, .p2align, .nops and .uleb128. Default MCStreamer callbacks had discarded them. The encoder refused unresolved directives and symbolic data; exact literal .byte/.short and ordinary instruction encodings remained supported. Nine host tests passed; canonical headers and 4,615 intrinsic rows were unchanged. A four-vCPU KVM fixture executed 64 times, matching six native sequences; a scalar-address fixture remained rejected. No canonical root gained. Raw: results/q-kop-directive-encoding-20261005/. [Dated source-directive record](https://github.com/eunomia-bpf/ebpfos/blob/a7d5474a/archive/experiments/p-planner/kop-opcodes/STATUS.md), [commit](https://github.com/eunomia-bpf/ebpfos/commit/a7d5474a).

## Root cause

The source record identifies byte-discarding default callbacks before comparison. Inference: parser success was mistaken for complete byte consumption. [Dated source-directive record](https://github.com/eunomia-bpf/ebpfos/blob/a7d5474a/archive/experiments/p-planner/kop-opcodes/STATUS.md), [commit](https://github.com/eunomia-bpf/ebpfos/commit/a7d5474a).

## Options and trade-offs

Rejecting unsupported data directives preserves source fidelity and stock verification with small compiler effort. Implementing every directive can expand coverage but must preserve section placement and symbolic semantics. Silently ignoring them is less work and can bind another instruction stream. The exact MC binding fits today's single-instruction KOperations; no BusyBox or performance gain was measured. [Dated source-directive record](https://github.com/eunomia-bpf/ebpfos/blob/a7d5474a/archive/experiments/p-planner/kop-opcodes/STATUS.md), [commit](https://github.com/eunomia-bpf/ebpfos/commit/a7d5474a).

## Decision and rule location

The C++ encoder retained literal bindings and refused unresolved emitted data. [Design KOperations and Compilation](../../docs/design.md) owns exact instruction meaning; [explicit relocations](explicit-relocations.md) covers the separate unresolved relocation obligation. The observed acceptance bug was fixed; complete assembly data/section coverage remains **open**. [Dated source-directive record](https://github.com/eunomia-bpf/ebpfos/blob/a7d5474a/archive/experiments/p-planner/kop-opcodes/STATUS.md), [commit](https://github.com/eunomia-bpf/ebpfos/commit/a7d5474a).

## Notice it early

Add source streams with padding before or after a supported opcode, symbolic byte expressions and LEB data. Require that every emitted byte or unresolved directive is accounted for before binding. [Dated source-directive record](https://github.com/eunomia-bpf/ebpfos/blob/a7d5474a/archive/experiments/p-planner/kop-opcodes/STATUS.md), [commit](https://github.com/eunomia-bpf/ebpfos/commit/a7d5474a).

The [combined-CR3 candidate record](../history/data/p-combined-cr3-20261010.md) supplies a later host recurrence. Its saved negative control includes a read/write pair followed by `__ex_table` section/data directives; matching only the two decoded instructions unexpectedly rewrites it to a reload operation. The original positive input compiles, while this refusal control fails. Section metadata must remain part of the source contract or be explicitly refused; the saved candidate is not validated by its opcode count.

On 2026-10-10, [8dfb8392](https://github.com/eunomia-bpf/ebpfos/commit/8dfb839293c54d55bc5584c273ab4f3ab56d34f9) completes that separate attempt with strict MC parsing. Its [27 new host shapes and six existing refusal methods](../../experiments/p-asm-files/combined-cr3-20261010.csv) pass, including the section/data negative. The [completed archive analysis](../history/data/p-combined-cr3-20261010.tar.gz.md) retains initial and final controls in `results/p-combined-cr3-20261010.tar.gz`. One scoped original admits on the canonical guest; 1,024 matching family pairs execute separately on retained L1. Neither result validates the discarded-data candidate or proves arbitrary exception-table coverage. The [combined-site lesson](combined-cr3-source-site-contract.md) owns the operand and execution-image limits; strict refusal avoids extra metadata-lifting effort while preserving this source-contract boundary.

## Related lessons

[Combined CR3 sites](combined-cr3-source-site-contract.md), [exception-table types](exception-table-types.md), [explicit relocations](explicit-relocations.md), [source binding before gain](mc-rule-without-image-binding.md).

The [retention-symbol follow-up/CSV](../archive/experiments/sc-static-calls/RETENTION-SYMBOLS-20261013.md)
observes the same silent-callback trap for `.weakref` and `.symver`: its first
candidate deletes a referenced retention marker in both controls. The reader
now retains MCContext's parsed symbols, including assembler-local names when
checking storage. Both alias controls retain the marker; 31 existing/extended
caller-reference controls pass. No opcode semantics or admission is granted.
Initial outputs remain in `results/sc-retention-symbols-20261013/evidence.tar.gz`.

## Local-control effect proof, 2026-10-14

The [SC local-control check/CSV](../archive/experiments/sc-static-calls/LOCAL-CONTROL-EFFECTS-20261014.md) initially drops the annotation prerequisite too broadly: an existing padding-only negative then gains an effect proof. The final case requires actual decoded branches and checks every explicit alignment-fill byte; the MC suite retains padding, byte, store, invalid-target and stack refusals. NOP alignment must be safe at every source placement, not merely emit no bytes when the diagnostic object starts at offset zero. Initial candidate, failed builds, corrected source and successful controls are retained in `results/sc-local-control-effects-20261014/evidence.tar.gz`. This is an effect classification, with no new instruction lowering or KVM.
