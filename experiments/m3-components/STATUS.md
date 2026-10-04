# M3 component model status (2026-10-04)

- Whole linked-IR E2/P discovery and matching-BTF version hashes work on the
  pinned canonical image. Generated manifest and report are in this directory;
  raw analyzer output is `results/m3-component-discovery-20261004/`.
- 1,227 versioned candidate components; 812 have exact writers in one source
  file and 415 are shared/unresolved. 633 ops tables associated; 1,987 have
  no unique exact-writer overlap. 15,005 cross-component imports have matching
  BTF function types; 188 candidate edges lack a BTF type and stay unresolved.
- 570/1,031 BusyBox functions map to at least one candidate; 236 map to more
  than one; 461 remain unassigned. No replacement or execution claim.
- Type hashes include enum values and callback signatures. Generic add-field
  migration rejects callback type changes; 225 canonical struct versions changed
  under the corrected enum hashing, with component counts unchanged. Raw diff:
  `results/m3-component-discovery-20261004/enum-version-diff.tsv`.
- Inline child layouts now affect containing type versions. 1,736 canonical
  type hashes changed; pointer pointees retain separate versions. Raw diff:
  `results/m3-component-discovery-20261004/nested-version-diff.tsv`.
- Generated add-field migration from two BTF layouts staged a live eventfd at
  G's quiesce point. Stock-verifier BPF read the new field; abort resumed the
  native route with count 17 in a four-vCPU KVM guest. Raw:
  `results/m3-component-version-20261004/`. See `VERSIONED-UPGRADE.md`.
- Next: bind the versioned state to a full eventfd provider package and prove
  read/write after publication; the current trial stages and aborts only.
