# Cloned debug nodes stopped a structurally matching call rewrite

LLVM metadata node addresses are not persistent type identities across cloning. Requiring a declaration's debug prototype and an inventory record to be the same node can miss a valid call after an earlier pass recreates equivalent metadata.

## What happened

On 2026-10-06 [7a0caa6d](https://github.com/eunomia-bpf/ebpfos/commit/7a0caa6d) repaired the context-pair pass after entry construction cloned debug type nodes. The [effect reconciliation record](https://github.com/eunomia-bpf/ebpfos/blob/7a0caa6d/archive/experiments/u-imports/EFFECT-BTF-RECONCILIATION.md) says the inventory and declaration types were structurally equal but no longer pointer-identical. Matching BTF-named struct type, size and member layout, together with the exact matching-image call address, recovered two wrapper calls in `___task_rq_lock` after the complete preceding pass sequence. Changing the image address still retained both original native calls. Raw: `results/u-context-shape-20261006.tar.gz`. The full candidate guest was pending in that record; the host repair itself supplied no new stock admission or composed-execution count.

## Root cause

The record identifies cloned metadata nodes at the entry pass. Inference: an in-memory interning shortcut was used as a cross-pass compatibility condition, although structural equivalence survived and node identity did not.

## Options and trade-offs

Node equality is fast within an unchanged metadata graph but rejects equivalent cloned descriptions. Comparing the referenced actual shape adds compiler work and avoids the observed false miss; a name-only comparison is cheaper and can accept conflicting layouts. Exact image-address matching kept unrelated calls outside this historical rewrite. Structural descriptions still prove neither pointer trust nor lock/context behavior: the final program must pass the stock verifier and retain actual source effects. Today's compiled calls and type versions need consistent semantic identities without reviving the native import wrappers. The diagnostic measured rewrite coverage, not performance.

## Decision and rule location

The C++ pass compared actual referenced struct shape and dispatch identity. [Design Types and layouts and Compilation](../../docs/design.md) owns source type/version compatibility; [CONTRIBUTING.md](../../CONTRIBUTING.md) requires honest stock-admission scope. Complete compiled context and lifetime handling remains open.

## Notice it early

Exercise the matcher after every preceding pass, including entry cloning, rather than only on freshly extracted IR. Pair equivalent cloned types with conflicting layouts and a changed call address to check both recovery and refusal.
