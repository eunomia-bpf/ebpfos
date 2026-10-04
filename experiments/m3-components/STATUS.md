# M3 component model status (2026-10-04)

- Whole linked-IR E2/P discovery and matching-BTF version hashes work on the
  pinned canonical image. Generated manifest and report are in this directory;
  raw analyzer output is `results/m3-component-discovery-20261004/`.
- 1,235 versioned candidate components; 817 have exact writers in one source
  file and 418 are shared/unresolved. 1,038 ops tables have observed binding
  evidence and unique BTF type versions; 1,582 remain unassigned or tied.
- Generic initializer field matching found 5,256 IR sites; 776 table owners
  now follow an exact BTF field there, alongside 86 from direct stores. Relative
  to the prior manifest, 564 tables gained owners, two lost ambiguous owners,
  and 210 changed owner. Raw: `results/m3-component-discovery-20261004/ops-typed-init/`.
- The manifest now retains 8,239 fields with exact accesses, including 1,498
  fields written from multiple source files; see `field-accesses.tsv`.
- 13,938 cross-component imports have matching BTF function types; 176 remain
  unresolved. 576/1,031 BusyBox functions map to a candidate; 235 map to more
  than one; 455 remain unassigned. Typedef-backed anonymous structs added eight
  components and two BusyBox assignments. Raw comparison:
  `results/m3-component-discovery-20261004/typedef-alias-refinement.json`.
  No replacement or execution claim from discovery.
- Type hashes include enum values and callback signatures. Generic add-field
  migration rejects callback type changes; 225 canonical struct versions changed
  under the corrected enum hashing, with component counts unchanged. Raw diff:
  `results/m3-component-discovery-20261004/enum-version-diff.tsv`.
- Inline child layouts now affect containing type versions. 1,736 canonical
  type hashes changed; pointer pointees retain separate versions. Raw diff:
  `results/m3-component-discovery-20261004/nested-version-diff.tsv`.
- BTF integer bit offsets/widths now affect field type versions and migration
  compatibility. 3,007 struct-entry hashes and 1,209 owned component hashes
  changed under this hash correction; candidate counts stayed fixed. Raw diff:
  `results/m3-component-discovery-20261004/int-version-diff.tsv`.
- Generated add-field migration from two BTF layouts staged a live eventfd at
  G's quiesce point. Stock-verifier BPF read and mutated copied `count` and the
  new field; read-back saw both increments, then abort resumed native count 17
  in four-vCPU KVM. BTF generation now rejects overlapping/out-of-bounds
  fields. Raw: `results/m3-component-version-dirty-20261004/`.
  See `VERSIONED-UPGRADE.md`.
- Next: bind the versioned state to a full eventfd provider package and prove
  read/write after publication; the current trial stages and aborts only.
