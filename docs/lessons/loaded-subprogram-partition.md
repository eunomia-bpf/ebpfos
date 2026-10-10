# Component boundaries were mistaken for loaded BPF subprogram boundaries

The stock verifier sees subprograms formed by actual pseudo-call targets after relocation, not the project’s component layout. A structural check on different bytes can reject or repair a program nobody loads.

## What happened

On 2026-09-24 [commit d19f61b2](https://github.com/eunomia-bpf/ebpfos/commit/d19f61b2) corrected a 25-boundary count to six using pseudo-call targets and proposed goto +0. [commit 018b8891](https://github.com/eunomia-bpf/ebpfos/commit/018b8891) then withdrew both the repair and count: jumps are range-checked before termination, and five placeholder calls become kfunc calls before load. Only one real fall-through remained. A 252-instruction clone repaired a retained unit offline; the fresh KVM unit needed zero clones and rejected later on pointer arithmetic. The guest therefore did not exercise the clone path.

The September 22 [fd084d33 patch](https://github.com/eunomia-bpf/ebpfos/commit/fd084d332235663a9f4936edf6286f244f5a7fac) had already corrected the adapter variant: the first component body reached by fall-through from instruction zero belongs to the main program, rather than beginning another callable subprogram. Its fixture changed the candidate entries from `[0, 5, 190, 224]` to `[0, 190, 224]`. That is a committed layout control, with no independent KVM result claimed by this patch. The later September 24 audit still had to derive boundaries from the final relocated pseudo-calls; neither component order nor this fixture list was the final verifier partition.

The 2026-09-24 [4c9f758d patch](https://github.com/eunomia-bpf/ebpfos/commit/4c9f758d8a09a3bbc869bcd24defa7c04cb086f7) fixed the complementary unresolved-marker case in role closure discovery and relocation. This old format encoded an unresolved kfunc with pseudo-call immediate -1; interpreting it as a resolved relative subprogram call made its apparent target the call instruction itself. Both scanners now left that marker for its real relocation. A committed six-instruction fixture has a real call from the first three-instruction body to the second, whose first instruction is the placeholder; extraction must retain both bodies and leave the program bytes unchanged. This is a host layout assertion, with no new guest or admission result. It is evidence about this request format, not a universal rule that every relative immediate -1 denotes a kfunc.

On 2026-09-25 [b0fb48f9](https://github.com/eunomia-bpf/ebpfos/commit/b0fb48f99d1ba4de3b22bc922451f74208f42b75) corrected another mismatch between listed members and final loaded control flow. After call restoration and fall-through handling, an uncalled body could remain after EXIT without being a real subprogram target. The patch walks emitted control flow from instruction zero, follows real local calls and both conditional successors, and treats kfuncs separately. It removes only wholly unreachable members; a partially unreachable member remains an explicit refusal. It then rebases local calls and jumps, restoration coordinates, member entries and call sites, and recomputes the remaining unresolved-call counts. The [committed fixture](https://github.com/eunomia-bpf/ebpfos/blob/b0fb48f99d1ba4de3b22bc922451f74208f42b75/tests/target-upstream-jit-request/test_component_verifier_unit.py) starts with five instructions: a root calls instruction four across a two-instruction dead member. It requires three retained instructions, restoration `[0, 1, 4]`, and a rebased relative call immediate of one. These are host byte-layout assertions, not a retained passing invocation, KVM load or source-equivalence result.

## Root cause

The diagnostic partitioned an intermediate artifact and modeled the verifier checks in the wrong order. The role scanner also confused an unresolved relocation marker with an already resolved call edge. The corrective commit explicitly establishes both errors.

Inference from the [September 25 patch](https://github.com/eunomia-bpf/ebpfos/commit/b0fb48f99d1ba4de3b22bc922451f74208f42b75): earlier member discovery was no longer an exact description after emitted-call and CFG changes. A listed component could contribute dead bytes without creating a real callable boundary. Removing that body also changes coordinates and report denominators; updating only the instruction stream would leave stale layout or relocation claims.

## Options and trade-offs

A component-layout check is cheap but asks the wrong structural question. Repairing bytecode can hide structure and is prohibited today. Faithful LLVM extraction and linking must produce legal real call boundaries and complete callees, with stock admission on the final load bytes; that requires compiler effort. The offline clone is historical evidence, not authorized product lowering or measured performance.

Preserving a main body reached by ordinary fall-through requires different treatment from a callable entry. Generic LLVM linking can preserve that control flow without manufacturing an extra subprogram boundary; a layout-only split is inexpensive and can break the executed body. This adds no permission to restore the old Python role packer. [September 22 patch](https://github.com/eunomia-bpf/ebpfos/commit/fd084d332235663a9f4936edf6286f244f5a7fac).

Keeping every selected member simplifies layout bookkeeping but may retain code that the loaded entry never reaches. Proving a function unreachable in LLVM and allowing ordinary compilation/linking to omit it preserves source semantics with call/escape analysis effort. The historical whole-member byte pruning required careful branch, wide-immediate and coordinate handling, and supplied no timing or stock-admission comparison. It is evidence of the old packer's defect, not an available current implementation route: [Design Not part of the design](../design.md) excludes post-codegen BPF rewriting. Reachability must include real direct, indirect and externally entered targets before omitted code can be called dead; the small local-call fixture proves no whole-kernel closure.

## Decision and rule location

[AGENTS.md](../../AGENTS.md) prohibits structure-hiding bytecode rewriting; [design P2–P4](../design.md) owns closure compilation. The old packer is retired; general legal BPF call structure remains open.

## Notice it early

Inspect the bytes passed to BPF_PROG_LOAD after relocations and the kernel’s real check order. Keep unresolved call relocations distinct from real local-call displacements; exercise a placeholder at a nonzero subprogram entry before deriving a closure. State separately whether a guest exercised a claimed repair.

Check for bytes retained after an exit without a real call target, and compare the final loaded CFG with the component inventory. Include a real callee beyond a dead member to catch stale relative displacements and stale restoration coordinates; retain unresolved dependency counts after pruning. [September 25 fixture and source repair](https://github.com/eunomia-bpf/ebpfos/commit/b0fb48f99d1ba4de3b22bc922451f74208f42b75).
