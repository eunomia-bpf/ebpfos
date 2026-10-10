# Component boundaries were mistaken for loaded BPF subprogram boundaries

The stock verifier sees subprograms formed by actual pseudo-call targets after relocation, not the project’s component layout. A structural check on different bytes can reject or repair a program nobody loads.

## What happened

On 2026-09-24 [commit d19f61b2](https://github.com/eunomia-bpf/ebpfos/commit/d19f61b2) corrected a 25-boundary count to six using pseudo-call targets and proposed goto +0. [commit 018b8891](https://github.com/eunomia-bpf/ebpfos/commit/018b8891) then withdrew both the repair and count: jumps are range-checked before termination, and five placeholder calls become kfunc calls before load. Only one real fall-through remained. A 252-instruction clone repaired a retained unit offline; the fresh KVM unit needed zero clones and rejected later on pointer arithmetic. The guest therefore did not exercise the clone path.

## Root cause

The diagnostic partitioned an intermediate artifact and modeled the verifier checks in the wrong order. The corrective commit explicitly establishes both errors.

## Options and trade-offs

A component-layout check is cheap but asks the wrong structural question. Repairing bytecode can hide structure and is prohibited today. Faithful LLVM extraction and linking must produce legal real call boundaries and complete callees, with stock admission on the final load bytes; that requires compiler effort. The offline clone is historical evidence, not authorized product lowering or measured performance.

## Decision and rule location

[AGENTS.md](../../AGENTS.md) prohibits structure-hiding bytecode rewriting; [design P2–P4](../design.md) owns closure compilation. The old packer is retired; general legal BPF call structure remains open.

## Notice it early

Inspect the bytes passed to BPF_PROG_LOAD after relocations and the kernel’s real check order. State separately whether a guest exercised a claimed repair.
