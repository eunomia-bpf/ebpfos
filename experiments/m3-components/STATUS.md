# M3 component model status (2026-10-04)

- Pinned canonical linked IR/BTF feed whole-IR E2/P discovery. Generated
  manifest and report are here; raw: `results/m3-component-discovery-20261004/`.
- 1,238 versioned candidates: 817 single-source, 417 shared, four table-only.
  522 ops tables assigned, 298 BTF-typed; 2,098 unassigned or tied.
  Typed initializers add `memdev` and three other descriptor types; raw:
  `results/m3-component-table-only-20261004/comparison.json`.
- Compiler retention cannot bind ops: 266 tables and 751 initializer sites
  excluded. Raw: `results/m3-component-retention-sites-20261004/comparison.json`.
- Callback-slot BTF matching corrects provisional IR table types; 91 typed
  initializers and 89 typed direct stores now establish owners.
- Opaque direct stores plus BTF table fields, registrar writes and callback
  object types resolve 12 tables: 2 new owners, 5 corrected owners. Raw:
  `results/m3-component-opaque-registration-20261004/comparison.json`.
- BTF byte offsets reveal `idle_sched_class` writes two object types, so it
  loses its sole owner. Raw: `results/m3-component-offset-field-match-20261004/comparison.json`.
- Anonymous BTF aggregates resolve 48 more exact IR offsets, adding 40 named
  field accesses: 7,989 named and 222 unresolved in-bounds offsets. Raw:
  `results/m3-component-anonymous-fields-20261004/comparison.json`.
- 61 out-of-bounds offsets remain excluded; the bounds fix removed one
  component and three BusyBox assignments.
- 14,779 cross-component imports have matching BTF function types; 174 remain
  unresolved. 570/1,031 BusyBox functions map to a candidate; 233 map to more
  than one; 461 remain unassigned. Typedef aliases added eight components and
  two BusyBox assignments. Discovery makes no execution claim.
- 8,703/10,660 BTF signatures carry object versions. The link planner checks
  versions and refuses changed layouts; prior static plan raw:
  `results/m3-component-offset-field-match-20261004/link-plan.json`.
- Callback inventory keeps 103 direct sites (91 distinct), 61 with exact BTF
  matches and seven crossing component candidates; 42 remain unresolved.
- Type hashes cover enums, callbacks, inline layouts and integer bit widths;
  pointers keep separate versions. Migration rejects unsafe field changes.
- Generated add-field migration from two BTF layouts staged a live eventfd at
  G's quiesce point. Stock-verifier BPF read and mutated copied `count` and the
  new field; read-back saw both increments. A concurrent write to the same FD
  stayed blocked through migration and candidate execution, then completed
  after abort resumed native count 17 in four-vCPU KVM. BTF generation rejects
  overlapping/out-of-bounds fields. Raw: `results/m3-component-version-api-20261004/`.
  See `VERSIONED-UPGRADE.md`. Next: publish a versioned provider and prove read/write.
