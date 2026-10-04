# M3 component model status (2026-10-04)

- Pinned canonical linked IR/BTF feed whole-IR E2/P discovery. Generated
  manifest and report are here; raw: `results/m3-component-discovery-20261004/`.
- 1,235 versioned candidate components; 817 have exact writers in one source
  file and 418 are shared/unresolved. 499 ops tables have owner candidates;
  275 have corroborated BTF versions and 2,121 remain unassigned or tied.
- Compiler retention cannot bind ops: 266 retention-only tables and 751
  initializer sites are excluded. Raw:
  `results/m3-component-retention-sites-20261004/comparison.json`.
- Callback-slot BTF matching corrects provisional IR table types; 54 table
  owners follow typed initializers and 87 typed direct stores. It withholds
  533 prior assignments, adds 16 and changes 212 owners. Raw:
  `results/m3-component-ops-btf-slots-20261004/comparison.json`.
- 7,896 BTF-named fields and 343 offset-only E2 accesses retain exact evidence;
  1,400 named fields have multiple writer sources. Raw comparison:
  `results/m3-component-offset-accesses-20261004/comparison.json`.
- 14,805 cross-component imports have matching BTF function types; 176 remain
  unresolved. 575/1,031 BusyBox functions map to a candidate; 235 map to more
  than one; 456 remain unassigned. Typedef-backed anonymous structs added eight
  components and two BusyBox assignments. Raw comparison:
  `results/m3-component-discovery-20261004/typedef-alias-refinement.json`.
  No replacement or execution claim from discovery.
- 8,689/10,644 BTF signatures carry object versions. The link planner checks
  them: 4,237/4,743 accepted bindings carry versions; a changed layout is
  refused. Raw: `results/m3-component-ops-btf-slots-20261004/comparison.json`.
- Callback inventory now keeps 103 direct registration sites (91 distinct),
  61 with exact BTF parameter matches and seven crossing component candidates;
  42 remain mismatched/unresolved. Raw:
  `results/m3-component-discovery-20261004/ops-callback-arg/`.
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
