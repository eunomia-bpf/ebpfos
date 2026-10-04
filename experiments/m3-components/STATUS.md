# M3 component model status (2026-10-04)

- Pinned canonical linked IR/BTF feed whole-IR E2/P discovery. Generated
  manifest and report are here; raw: `results/m3-component-discovery-20261004/`.
- 1,235 versioned candidate components; 817 have exact writers in one source
  file and 418 are shared/unresolved. 504 ops tables have owner candidates;
  280 have corroborated BTF versions and 2,116 remain unassigned or tied.
- Compiler retention cannot bind ops: 266 tables and 751 initializer sites
  excluded. Raw: `results/m3-component-retention-sites-20261004/comparison.json`.
- Callback-slot BTF matching corrects provisional IR table types; 57 table
  owners follow typed initializers and 87 typed direct stores. It withholds
  533 prior assignments, adds 16 and changes 212 owners. Raw:
  `results/m3-component-ops-btf-slots-20261004/comparison.json`.
- Opaque direct stores plus BTF table fields, registrar writes and callback
  object types resolve 12 tables: 2 new owners, 5 corrected owners. Raw:
  `results/m3-component-opaque-registration-20261004/comparison.json`.
- BTF binding fields disambiguate three `syscore_ops` initializers; no prior
  owner changes. Raw: `results/m3-component-field-inferred-tables-20261004/comparison.json`.
- 7,896 BTF-named fields and 343 offset-only E2 accesses retain exact evidence;
  1,400 named fields have multiple writer sources.
- 14,800 cross-component imports have matching BTF function types; 176 remain
  unresolved. 575/1,031 BusyBox functions map to a candidate; 236 map to more
  than one; 456 remain unassigned. Typedef aliases added eight components and
  two BusyBox assignments. Discovery makes no execution claim.
- 8,692/10,647 BTF signatures carry object versions. The link planner checks
  them: 4,236/4,743 accepted bindings carry versions; a changed layout is
  refused. Raw: `results/m3-component-opaque-registration-20261004/link-plan.json`.
- Callback inventory keeps 103 direct sites (91 distinct), 61 with exact BTF
  matches and seven crossing component candidates; 42 remain unresolved.
- Type hashes cover enums, callbacks, inline layouts and integer bit widths;
  pointers keep separate versions. Migration rejects unsafe field changes.
- Generated add-field migration from two BTF layouts staged a live eventfd at
  G's quiesce point. Stock-verifier BPF read and mutated copied `count` and the
  new field; read-back saw both increments. A concurrent write to the same FD
  stayed blocked through migration and candidate execution, then completed
  after abort resumed native count 17 in four-vCPU KVM. BTF generation rejects
  overlapping/out-of-bounds fields. Raw: `results/m3-component-version-gate-20261004/`.
  See `VERSIONED-UPGRADE.md`.
- Next: publish a versioned provider and prove read/write; current trial stages and aborts.
