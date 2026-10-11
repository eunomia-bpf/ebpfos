# Bounds after selecting a global allocation

| Compiler rule | Functions newly admitted | Differential test |
|---|---|---|
| Recover the equal actual extent of initialized integer globals selected before a cell GEP; retain the base choice and bound only the existing index | Scoped stock KVM: `processor_validated_ids_update` reject→independent admission and successful load; containing WK full-run credit pending | Generic array exports: 8,192 separate native/eBPF KVM pairs, zero differences; both choices at all eight cells, 1,024 distinct results |

WK `222602` names the final selected-array store as an unbounded access.
The two actual allocations each contain eight `i32` cells. Existing loop
bounds remain; the selected base, original stores and alignment remain.
Unequal allocations cannot use a minimum extent: larger-array cells could be
valid. Unknown/nullable bases, cycles, escapes, wrapping scales, pointer arrays
and per-CPU choices stay excluded. No pointer or write contract is added.

Only the offset pass changes against the WK `002309` compiler artifacts:
103→102 translated body slots; stock work 117 rejected→2,503 accepted
instructions. LLVM retains both original stores and both base PHIs verbatim.
The first array-form check and final scalar-view extension both admit this
same body. Latest completed WK has zero admission losses; no independent
whole-image round was launched. The core pointer/prototype cases inspected
retain their held memory-model or per-CPU prerequisites.

LLVM 18.1.3/BPF v3; canonical stock KVM for focused admission and the separate
native oracle, image #108 (`7ed994436eae…`) for eBPF execution. All three
configure/update/read exports independently verify (117 processed
instructions); the driver observes old values, updated cells and the other
array. This executes generic arrays, not the Linux body. Host controls pass
1,109 pairs, 32 supported forms/49 exclusions, plus 98 existing record pairs;
repeat stability and native preservation pass.

Raw `results/v-selected-allocations-20261011/`, compressed as
`results/v-selected-allocations-20261011.tar.gz`, retains commands, compiler
artifacts, derived units and guest logs. Canonical IR/BTF/images are referenced
in place. [Key CSV](SELECTED-ALLOCATIONS-20261011.csv),
[paired outputs](SELECTED-ALLOCATIONS-20261011-cases.csv).
