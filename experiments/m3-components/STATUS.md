# M3 component model status (2026-10-04)

- Whole linked-IR E2/P discovery and matching-BTF version hashes work on the
  pinned canonical image. Generated manifest and report are in this directory;
  raw analyzer output is `results/m3-component-discovery-20261004/`.
- 1,235 versioned candidate components; 817 have exact writers in one source
  file and 418 are shared/unresolved. 1,016 ops tables have observed binding
  evidence and unique BTF type versions; 1,604 remain unassigned or tied.
- Compiler-retention metadata no longer counts as runtime binding: 266 tables
  have only such references; 22 prior owner guesses dropped, including two
  BusyBox functions. Raw: `results/m3-component-discovery-20261004/retention-reclassified.tsv`.
  Filtering 751 retention initializer sites changed no owner assignments; raw:
  `results/m3-component-retention-sites-20261004/comparison.json`.
- Generic initializer field matching found 5,256 IR sites; 776 table owners
  now follow an exact BTF field there, alongside 86 from direct stores. Relative
  to the prior manifest, 564 tables gained owners, two lost ambiguous owners,
  and 210 changed owner. Raw: `results/m3-component-discovery-20261004/ops-typed-init/`.
- The manifest now retains 8,239 fields with exact accesses, including 1,498
  fields written from multiple source files; see `field-accesses.tsv`.
- 13,929 cross-component imports have matching BTF function types; 176 remain
  unresolved. 574/1,031 BusyBox functions map to a candidate; 235 map to more
  than one; 457 remain unassigned. Typedef-backed anonymous structs added eight
  components and two BusyBox assignments. Raw comparison:
  `results/m3-component-discovery-20261004/typedef-alias-refinement.json`.
  No replacement or execution claim from discovery.
- Callback inventory now keeps 103 direct registration sites (91 distinct),
  61 with exact BTF parameter matches and seven crossing component candidates;
  42 remain mismatched/unresolved. Raw:
  `results/m3-component-discovery-20261004/ops-callback-arg/`.
- Type hashes include enum values, callback signatures, inline child layouts,
  and integer bit widths/offsets; pointers retain separate pointee versions.
  Generic add-field migration rejects callback changes and unsafe field ranges.
- Generated add-field migration from two BTF layouts staged a live eventfd at
  G's quiesce point. Stock-verifier BPF read and mutated copied `count` and the
  new field; read-back saw both increments. A concurrent write to the same FD
  stayed blocked through migration and candidate execution, then completed
  after abort resumed native count 17 in four-vCPU KVM. BTF generation rejects
  overlapping/out-of-bounds fields. Raw: `results/m3-component-version-gate-20261004/`.
  See `VERSIONED-UPGRADE.md`.
- Next: publish a versioned provider and prove read/write; current trial stages and aborts.
