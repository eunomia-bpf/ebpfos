# Component boundaries were mistaken for loaded BPF subprogram boundaries

The stock verifier sees subprograms formed by actual pseudo-call targets after relocation, not the project’s component layout. A structural check on different bytes can reject or repair a program nobody loads.

## What happened

On 2026-09-24 [commit d19f61b2](https://github.com/eunomia-bpf/ebpfos/commit/d19f61b2) corrected a 25-boundary count to six using pseudo-call targets and proposed goto +0. [commit 018b8891](https://github.com/eunomia-bpf/ebpfos/commit/018b8891) then withdrew both the repair and count: jumps are range-checked before termination, and five placeholder calls become kfunc calls before load. Only one real fall-through remained. A 252-instruction clone repaired a retained unit offline; the fresh KVM unit needed zero clones and rejected later on pointer arithmetic. The guest therefore did not exercise the clone path.

The September 22 [fd084d33 patch](https://github.com/eunomia-bpf/ebpfos/commit/fd084d332235663a9f4936edf6286f244f5a7fac) had already corrected the adapter variant: the first component body reached by fall-through from instruction zero belongs to the main program, rather than beginning another callable subprogram. Its fixture changed the candidate entries from `[0, 5, 190, 224]` to `[0, 190, 224]`. That is a committed layout control, with no independent KVM result claimed by this patch. The later September 24 audit still had to derive boundaries from the final relocated pseudo-calls; neither component order nor this fixture list was the final verifier partition.

The 2026-09-24 [4c9f758d patch](https://github.com/eunomia-bpf/ebpfos/commit/4c9f758d8a09a3bbc869bcd24defa7c04cb086f7) fixed the complementary unresolved-marker case in role closure discovery and relocation. This old format encoded an unresolved kfunc with pseudo-call immediate -1; interpreting it as a resolved relative subprogram call made its apparent target the call instruction itself. Both scanners now left that marker for its real relocation. A committed six-instruction fixture has a real call from the first three-instruction body to the second, whose first instruction is the placeholder; extraction must retain both bodies and leave the program bytes unchanged. This is a host layout assertion, with no new guest or admission result. It is evidence about this request format, not a universal rule that every relative immediate -1 denotes a kfunc.

## Root cause

The diagnostic partitioned an intermediate artifact and modeled the verifier checks in the wrong order. The role scanner also confused an unresolved relocation marker with an already resolved call edge. The corrective commit explicitly establishes both errors.

## Options and trade-offs

A component-layout check is cheap but asks the wrong structural question. Repairing bytecode can hide structure and is prohibited today. Faithful LLVM extraction and linking must produce legal real call boundaries and complete callees, with stock admission on the final load bytes; that requires compiler effort. The offline clone is historical evidence, not authorized product lowering or measured performance.

Preserving a main body reached by ordinary fall-through requires different treatment from a callable entry. Generic LLVM linking can preserve that control flow without manufacturing an extra subprogram boundary; a layout-only split is inexpensive and can break the executed body. This adds no permission to restore the old Python role packer. [September 22 patch](https://github.com/eunomia-bpf/ebpfos/commit/fd084d332235663a9f4936edf6286f244f5a7fac).

## Decision and rule location

[AGENTS.md](../../AGENTS.md) prohibits structure-hiding bytecode rewriting; [design P2–P4](../design.md) owns closure compilation. The old packer is retired; general legal BPF call structure remains open.

## Notice it early

Inspect the bytes passed to BPF_PROG_LOAD after relocations and the kernel’s real check order. Keep unresolved call relocations distinct from real local-call displacements; exercise a placeholder at a nonzero subprogram entry before deriving a closure. State separately whether a guest exercised a claimed repair.
