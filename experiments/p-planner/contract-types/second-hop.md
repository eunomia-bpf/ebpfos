# Second-hop native import layout evidence in the contract (2026-10-02)

`contract.yaml` now carries `second_hop_pointer_layouts` counts for each
native handle import with a matching direct aggregate pointee. These are 12
local and combined import occurrences representing five distinct
consumer/provider pairs. The underlying object DWARF audit has 296 named
pointer target occurrences one level beyond the 48 matching one-hop layouts:
227 printed layout matches, 51 absent in both objects and 18 absent in the
consumer object. The contract counts repeat pairs used by more than one
cut; they are not a count of distinct types.

For the 69 missing second-hop target occurrences, the same-build E2 IR has
zero exact field-access records in the paired consumer/provider translation
units. Each affected import records these counts under
`missing_second_hop_target_exact_accesses`. This screen includes
header-attributed exact accesses; inexact, aliased and transitive accesses
remain unresolved. Matching layouts do not establish pointer provenance,
lifetime, or callable admission.

Only these new evidence fields and the top-level validation description
differ from the prior contract. Eight committed planner tables, including
boundary and 337-candidate coverage, compare byte-for-byte. This was a
static rerun; no guest execution or verifier admission is claimed.
Raw reports and regenerated output are under
`results/p-second-hop-contract-20261002/`; the planner log is
`results/p-second-hop-contract-20261002-plan.log`.
