# M3 component model status (2026-10-04)

- Pinned canonical linked IR/BTF feed whole-IR E2/P discovery. Generated
  manifest, per-component counts, imports, shared types and all 1,031 BusyBox
  assignments are in this directory; raw original inputs are archived in
  `results/m3-component-discovery-20261004.tar.gz`.
- 1,243 versioned candidates: 817 single-source writers, 417 shared or
  unresolved writer types, nine table-only descriptors. Median three
  member functions; maximum 941. Candidate ownership is not a safety proof.
- Typedef-transparent BTF callback matching raises assigned tables 988→993
  and BTF-typed tables 980→992; 1,627 remain unassigned or tied. Qualifiers
  and underlying types still differ. All existing BTF layout hashes persist.
  Two writer-overlap owners become exact typed initializer owners.
- 14,012 typed cross-component imports (+16); 176 unresolved. 9,263/11,240
  distinct BTF signatures carry object versions. BusyBox coverage remains
  572/1,031, with 234 in multiple candidates and 459 in none.
- 8,057 BTF-named fields, 222 in-bounds unresolved offsets, 61 excluded
  out-of-bounds offsets. Exact typed table-store writes increase 121→126;
  typed callback registration sites increase 61→62.
- Typedef matching evidence: `results/m3-callback-alias-20261004/`.
  Latest raw census, canonical/guest version comparison and four-vCPU KVM:
  `results/m3-stable-type-version-20261004/`. Inputs reused from
  `.build/m3-discovery-inputs/`; large guest outputs remain in `.build/`.
- This run preserves `pipe_buffer`'s name and type ID when adding a field;
  pointers and typedefs still target it. Embedded-value growth is refused.
  Census counts are unchanged. The upgrade report is generated from guest logs.
- In that guest, the generated add-field migration copies all 16 live
  `pipe_buffer` entries at G's quiesce point and repoints the staged owner.
  The old version matches the canonical component manifest. Stock-verifier
  BPF reads/mutates the reachable candidate; a concurrent writer stays gated.
  Abort returns all original native bytes plus the queued writer's byte.
  A generated migration failure after eight entries also rolls back before
  publication. See `VERSIONED-UPGRADE.md` for generated layout versions.
- Guest: Linux 7.1.8-00274-g94ef8c32f3d5-dirty, GCC 13.3.0; source IR:
  Clang 18.1.3. KVM uses four vCPUs and the existing G arena baseline.
- Next: publish a versioned provider and exercise read/write. Pipe and eventfd
  trials stage and abort; Z's generated provider has no loadable entry or
  completed wait/wake/task/lifetime effects. Arena compat provides isolation,
  not verification. Full provider replacement remains unproved.
