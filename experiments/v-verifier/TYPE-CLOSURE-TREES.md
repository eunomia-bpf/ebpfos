# Postorder tree closure contracts, 2026-10-07

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

Two original-source closures compile, but **0 admitted / 0 running**.
These are the retained-body experiments below. A later
[ordinary-inlining pilot](TYPE-CLOSURE-TREE-INLINING.md) runs the first-node
algorithm inside its owning fixture; its root is excluded by the unchanged
coverage checker, and the successor's parent decode still rejects.
The encoding prototype advances verification to the original tree algorithm;
it does not solve traversal-return or parent-decoding authority. No broad
rollout, native substitution, native dependency, verifier modification or
budget change is made. The failed output-slot compiler ABI was removed.

Linux source/IR is pinned at
`2d3e88d9fb7725029ffa85e56a6374b204d77a57`, using LLVM 18.1.3.
`rb_first_postorder` and `rb_next_postorder` each have one complete source
IR body, including the source's inlined `rb_left_deepest_node` helper. Neither
has a source callee, imported storage or assembly. Original branches,
child-link loads, parent/color mask, traversal backedges and pointer returns
are unchanged. These configured-image functions are outside the current
BusyBox trace. There is no new traced coverage.

The C++ extractor/libbpf C API generates the exact 24-byte `rb_node` and
eight-byte `rb_root` declarations from pinned raw BTF, SHA256
`2148e80a7b616c354403f1642b1d9ed0cb7375e8c6755ccb689601545fdd0798`.
The shared ELF is recorded, not re-pinned or used for type generation.
The eBPF fixture constructs four distinct private whole nodes and a root;
these selected closures expose no construction export. Its 256 inputs per
root vary eight acyclic child topologies, two colors, NULL/non-NULL input
and node selection. Child topology is valid for these read-only postorder
operations; balanced red-black insertion, concurrent writers and reclamation
are outside the fixture. Native execution uses the original x86 closure
in a separate four-vCPU KVM guest.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: [results/v-tree-contracts-2d3e88d-20261007.tar.gz (record)](../../archive/history/data/v-tree-contracts-2d3e88d-20261007.tar.gz.md), [results/v-tree-encoding-fullwords-20261007.tar.gz (record)](../../archive/history/data/v-tree-encoding-fullwords-20261007.tar.gz.md).

[Full technical record and rounds](../../archive/history/2026-10-10-v-verifier-rounds.md#type-closure-trees).
