# Native import type evidence in the contract (2026-10-02)

The four-target planner now accepts the matching Kbuild object directory and
places its native import C declaration and direct aggregate layout evidence
beside each local and combined `handle_call` import in `contract.yaml`.
Across 28 contract import occurrences, all 28 C declarations match their
provider definitions at type-name level. Twelve occurrences have matching
direct aggregate layouts, eight have `const void *`, and eight have no pointer
argument or return. Two of the aggregate occurrences also have a `u64 *`
typedef result. The underlying audit has five distinct consumer/provider
aggregate pairs. The raw per-pair reports and
`pahole` dumps are under `results/p-contract-types-20261002/raw/import-types/`.

Only the new type evidence and top-level validation description differ from
the previous contract. Cut decisions, crossings, external ops BTF checks and
337-candidate coverage are unchanged. Matching declaration names and direct
aggregate layouts do not establish nested pointee layouts, pointer
provenance, ownership, lifetime or kfunc callable admission. This static
planner rerun did not execute a guest.
