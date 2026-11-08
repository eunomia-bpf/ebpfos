# Callback target evidence in the component contract (2026-10-02)

The planner now carries bounded callback target comparisons under
`imports[].type_evidence.callback_target_layouts`. It records the direct
aggregate root, callback member, target kind/name, comparison depth, and
status. The seven
distinct same-build target comparisons are all `definition_match`; their
reuse across local and combined cuts makes 16 contract import occurrences.
The paired `pahole` dumps and SHA-256 digests remain in the raw report.

The full four-target rerun screened 337 candidates. Its cut, coverage, and
BTF tables are byte-identical to the previous run. Removing the new target
evidence and the updated validation description makes the entire generated
contract structurally identical to the previous one. The emitted contract is
`archive/experiments/p-planner/contract.yaml`; raw audit and run output are under
`results/p-callback-contract-20261002/`.

The check compares printed definitions of direct callback targets and one
typedef alias. Deeper pointers inside these structs, callback lifetime,
calling context, and callable admission remain unresolved. It is static
evidence, with no guest execution.
