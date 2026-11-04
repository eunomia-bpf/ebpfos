# Postorder sibling paths and executable word observations

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

This continuation tests the complete original `rb_first_postorder` and
`rb_next_postorder` closures on four banks of private acyclic tree inputs.
It addresses two concrete gaps in the
[parent-word pilot](TYPE-CLOSURE-PRIVATE-PARENTS.md): no successor result
reached node d, and LLVM folded the parent-word preservation flags under the
source readers' readonly contracts. It is a scoped idiom pilot, not rollout.

The eBPF fixture owns four distinct whole source-BTF `rb_node` objects and
the source root layout. Neither selected closure exports a constructor.
The fixture initializes their original child and complete parent/color
fields; it implements no traversal. The original source algorithm runs
ordinarily inlined into this admitted owning fixture. Native source IR runs
separately with identical logical inputs in another four-vCPU KVM guest.

`--tree-expanded` selects 1,024 inputs per algorithm. The low three bits
choose base child shapes, bit 3 selects color, bit 4 selects the source NULL
path, and bits 5–7 choose the input node with the existing priority. Bits
8–9 select four banks. Bank zero retains the old shape construction. The
other banks place d under either side of c, or under b's left side, where
the selected child shapes permit it. In particular, b can now have a sibling
c whose left or right child is d. Some shape/bank combinations describe the
same graph; this is not a census of all trees or source CFG edges.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: `results/v-tree-next-expanded-words-2d3e88d-20261007`.

[Full technical record and rounds](../../archive/history/2026-10-10-v-verifier-rounds.md#type-closure-tree-topologies).
