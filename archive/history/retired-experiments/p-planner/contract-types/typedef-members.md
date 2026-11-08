# Typedef member evidence in the component contract (2026-10-02)

The planner now attaches the same-build printed callback typedef declarations
to `imports[].type_evidence.typedef_pointer_members` for native handle imports
whose direct aggregate pointee layouts match. It records the aggregate root,
member, alias, status, and consumer/provider declarations. The underlying
DWARF audit finds three distinct matching consumer/provider occurrences:
`bio.bi_end_io` once and `net_device.rx_handler` twice. They appear in eight
local-plus-combined contract import occurrences, all `typedef_match`.

The full four-target rerun screened 337 candidates. Its
`boundary-summary.tsv`, `coverage.tsv`, `btf-entry-checks.tsv`, and
`import-btf-checks.tsv` are byte-identical to the previous rerun. After
removing the new member evidence and updated validation description, the
whole `contract.yaml` is structurally identical to the previous contract.
The emitted contract is `archive/experiments/p-planner/contract.yaml`; raw audit,
generated contract and run log are in `results/p-typedef-contract-20261002/`.

This evidence compares only printed typedef declarations. Nested aliases,
callback target layouts, pointer provenance, lifetime, calling context, and
callable admission remain unresolved. No guest execution is claimed.
