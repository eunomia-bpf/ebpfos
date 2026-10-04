# M3 component model status (2026-10-04)

- Pinned canonical linked IR/BTF feed whole-IR E2/P discovery. Generated
  manifest, per-component counts, imports, shared types and all 1,031 BusyBox
  assignments are in this directory. Original inputs are archived in
  `results/m3-component-discovery-20261004.tar.gz`.
- Census rerun exactly reproduces the committed manifest: 1,243 candidates,
  817 single-source writers, 417 shared/unresolved types, nine table-only.
  Median three members, maximum 941. Candidate ownership is not a proof.
- 993 assigned ops tables, 992 BTF-typed; 1,627 unassigned or tied.
  14,012 typed cross-component imports, 176 unresolved. 9,263/11,240
  BTF signatures have object versions. BusyBox assignments: 572/1,031,
  234 in multiple candidates, 459 unassigned. All counts unchanged this run.
- 8,057 named fields, 222 unresolved in-bounds offsets, 61 excluded
  out-of-bounds offsets; 126 typed table-store writes, 62 typed callback
  registrations. Declaration-only callbacks remain imports, not members.
- Latest raw census and four-vCPU KVM:
  `results/m3-version-publication-20261004/` (successful `kvm-final/`).
  Inputs reuse `.build/m3-discovery-inputs/`; guest artifacts stay in `.build/`.
- Add-field generation preserves `pipe_buffer`'s name, type ID and references;
  its old hash matches the manifest. Embedded-value growth requires parent
  relayout and is refused. All 16 live exported buffer entries migrate at G's
  quiesce point, with the owner pointer repointed to the staged array.
- New this run: generated diagnostic state accessors publish through L1 at
  epoch 1 (old), 2 (migrated), 3 (rollback). One unchanged caller reads at all
  epochs and mutates/read-backs at epoch 2. A queued pipe writer stays gated.
  Rollback needs a fresh program/maps/admission: reusing a grant gave EALREADY.
  Matching guest BTF fixes libbpf's observed kfunc-prototype mismatch.
- Normal and fault rollback both restore 14 native bytes. Injected generated
  migration failure stops after eight entries, before installation.
  `VERSIONED-UPGRADE.md` is generated from the successful guest records.
- Guest: Linux 7.1.8-00274-g94ef8c32f3d5-dirty; GCC 13.3.0 fixture and
  Clang 18.1.3 BPF. Four vCPUs, existing G arena baseline, unchanged verifier.
- These packages access the G-exported graph; original pipe read/write
  methods remain native. Full provider replacement needs unresolved
  lock/wait/wake/task/lifetime imports and external-reference migration.
  Arena compat provides isolation, not verification. Compiled kernel-function
  and composed BusyBox gains: zero. Next: connect the source provider.
