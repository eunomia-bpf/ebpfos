# Component extraction lost required private source bodies

A compiler cut can retain a helper precisely because no callable outside implementation exists. Later extraction must preserve that helper and follow its real callees; component membership and public exports alone do not describe the executable closure.

## What happened

On 2026-10-05 [b0864fc7](https://github.com/eunomia-bpf/ebpfos/commit/b0864fc7) repaired a linker that deleted a helper marked `ebpfos.cut.retain`, producing an unresolved `.text` extern that libbpf refused. A private helper without native FUNC BTF also incorrectly needed an independent native entry. The correction distinguished unit roots from component exports and retained the body inside its caller. Two KVM loads admitted the two unique fixture members, without invocation or publication. Raw: `results/lk-retained-members-20261005.tar.gz`.

Later [858daaa5](https://github.com/eunomia-bpf/ebpfos/commit/858daaa5) fixed discovery that scanned only cut roots: a two-level helper chain invented a native `local_two` import and omitted the real `bar` dependency inside `local_one`. Traversal through reachable retained bodies recovered that dependency while keeping existing component boundaries. The typed two-entry object refused before verification because the guest lacked a native `bar` attach target. A separate ordinary one-entry fixture admitted four members in KVM but was not invoked. The complete [LK status](../history/toolchain-before-end-state/lk-native-routes/STATUS.md) records both repairs and those limits. Raw: `results/lk-retained-graph-20261005.tar.gz`.

## Root cause

The reports identify extraction and graph discovery using explicit member/root lists while ignoring compiler-retained local definitions. Inference: a public interface inventory was mistaken for the complete source call closure.

## Options and trade-offs

Dropping private helpers makes objects smaller but breaks Linux calls or creates unavailable imports. Publishing every helper requires extra interfaces/programs and cannot conjure a missing callable contract. Following real retained LLVM bodies preserves source semantics, costs graph work and can enlarge verifier-visible programs. A visited set handles traversal cycles; it does not make recursive execution stock-verifiable. Retention grants no field authority or component ownership. Today's closure-complete compiled kernel still needs every real callee and callback, with stock admission and performance measured separately.

## Decision and rule location

The C++ linker retained required bodies, traversed their calls and emitted entries only for selected exports. [Design Compilation and Loading and linking](../design.md) own compiled closure and actual exports. [AGENTS.md](../../AGENTS.md) excludes native fallback as the current solution and requires honest partial results.

## Notice it early

Use a two-level private helper chain whose inner helper has no outside callable contract. Inspect the final call graph and object: every required body and real outside dependency must survive, and private helpers need no invented public entry.
