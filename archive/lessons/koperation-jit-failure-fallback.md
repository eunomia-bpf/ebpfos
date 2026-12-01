# JIT failure could expose restored KOperation calls to the interpreter

A successful simulation check does not make the restored KOperation pseudo-call an interpreter instruction. If native code generation fails later, falling back to the ordinary interpreter can execute a representation for which that executor has no implementation. [Complete runtime-selection repair](https://github.com/eunomia-bpf/ebpfos-linux/commit/79cfe344aabb8f506608b83a55c4ded08b8e2a3a).

## What happened

On 2026-08-21 [79cfe344](https://github.com/eunomia-bpf/ebpfos-linux/commit/79cfe344aabb8f506608b83a55c4ded08b8e2a3a) added `bpf_prog_has_kop_call()` to the predicate requiring JIT execution in `__bpf_prog_select_runtime()`. The descriptor remains after verification restores the original pair, so a later JIT failure must reject rather than select `___bpf_prog_run`. The [complete call-argument fixup function](https://github.com/eunomia-bpf/ebpfos-linux/blob/79cfe344aabb8f506608b83a55c4ded08b8e2a3a/kernel/bpf/fixups.c) already rejects KOperation calls on its non-JIT path. The repair closes the separate runtime-selection path; no retained crash or actual successful interpreter execution is asserted.

The new KUnit assertion constructs a descriptor table and checks that the predicate recognizes its KOperation. Parent [3b28f260](https://github.com/eunomia-bpf/ebpfos/commit/3b28f2608401027d0b965970961722a625d0e40c) prints `interpreter_fallback=REJECT` after its three CFG rejection cases. The [whole C fixture](https://github.com/eunomia-bpf/ebpfos/blob/3b28f2608401027d0b965970961722a625d0e40c/cmd/ebpfos-koperation-test.c) does not disable JIT or inject a code-generation failure. That label records intended policy, not a separate executed fallback control. No raw JIT-failure run was recovered in this cross-check. [Predicate and KUnit changes](https://github.com/eunomia-bpf/ebpfos-linux/commit/79cfe344aabb8f506608b83a55c4ded08b8e2a3a).

## Root cause

The old runtime predicate knew normal kfunc calls require JIT, but did not include the new descriptor class. Proof verification and executable representation were separate phases; one phase's success did not establish the later executor's capability. This explanation follows the repair's source comment and predicate change. [Patch](https://github.com/eunomia-bpf/ebpfos-linux/commit/79cfe344aabb8f506608b83a55c4ded08b8e2a3a).

## Options and trade-offs

Rejecting a missing/failed native JIT preserves the machine-operation contract and sacrifices availability for that load at small predicate effort. Executing an expanded simulation instead would require a genuinely retained executable simulation and removal of incompatible descriptors, plus an argument that it preserves the operation's actual hardware effects; the August source explicitly says that path is not implemented. Adding a private interpreter duplicates execution machinery and is excluded today. Treating verification as permission to select any executor is cheap but ignores the observed source gap. No performance or stock-admission gain follows. [Runtime selection and explanatory comment](https://github.com/eunomia-bpf/ebpfos-linux/commit/79cfe344aabb8f506608b83a55c4ded08b8e2a3a).

## Decision and rule location

The historical implementation chose rejection when JIT is required but unavailable. Today's [Design Compilation/Bootstrap](../../docs/design.md) places machine-operation emission in the normal JIT and compiles the verifier/JIT themselves; [CONTRIBUTING.md](../../CONTRIBUTING.md) excludes a project-specific interpreter, JIT or cache. This records a real selection contract without adopting August's native control-plane architecture. [Historical design](https://github.com/eunomia-bpf/ebpfos/blob/3b28f2608401027d0b965970961722a625d0e40c/docs/design.md).

## Notice it early

Review failure paths after successful verification, including the later executor-selection predicate. A proposed control would exercise an unavailable JIT and a failed requested JIT separately, requiring rejection before invocation; neither was executed in this audit. Keep the fixture's fixed fallback label separate from its actual branch-rejection observations. [Source predicate](https://github.com/eunomia-bpf/ebpfos-linux/commit/79cfe344aabb8f506608b83a55c4ded08b8e2a3a), [whole fixture](https://github.com/eunomia-bpf/ebpfos/blob/3b28f2608401027d0b965970961722a625d0e40c/cmd/ebpfos-koperation-test.c).
