# Same-image BTF availability for missing second-hop targets (2026-10-02)

The 69 unavailable second-hop pointer target occurrences name 34 distinct
types. The planner's matching `vmlinux` BTF has a unique full definition for
28 names, multiple full definitions for four (`inet6_dev`, `neigh_parms`,
`neighbour`, and `sock`), and forward declarations only for two (`sfp_bus`
and `udp_tunnel_nic`). By occurrence, those statuses are 55 unique full,
10 ambiguous full, and four forward-only.

The same-image probe runs during contract generation. Its per-target IDs and
sizes are in
`results/p-second-hop-btf-20261002/raw/import-types/layouts/second-hop/image-checks.tsv`;
`contract.yaml` carries per-import counts under
`imports[].type_evidence.missing_second_hop_image_btf` at eight local or
combined import occurrences. A global BTF name is a possible schema source,
not an object-local layout binding or a pointer provenance or lifetime proof.

Only those new contract evidence fields differ from the prior contract.
Eight committed planner tables, including the boundary and 337-candidate
coverage tables, compare byte-for-byte. This was a static rerun; no guest
execution or verifier admission is claimed. The regenerated files and log
are under `results/p-second-hop-btf-20261002/`.
