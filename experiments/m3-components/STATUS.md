# M3 component model status (2026-10-04)

- Pinned canonical linked IR/BTF feed whole-IR E2/P discovery. Generated
  manifest, per-component counts, imports, shared types and all 1,031 BusyBox
  assignments are in this directory. Original inputs are archived in
  `results/m3-component-discovery-20261004.tar.gz`.
- 1,243 versioned candidates: 817 single-source writers, 417 shared or
  unresolved writer types, nine table-only descriptors. Median three
  member functions; maximum 941. Candidate ownership is not a safety proof.
- 993 assigned ops tables, 992 BTF-typed; 1,627 unassigned or tied.
  14,012 typed cross-component imports and 176 unresolved. 9,263/11,240
  distinct BTF signatures carry object versions. BusyBox coverage remains
  572/1,031, with 234 in multiple candidates and 459 in none.
- This run removes one declaration-only callback from local members/exports
  and records it as an import: `ftrace_stub` in `struct:ftrace_iterator`.
  `external-slots.tsv` is generated. Definitions override declarations from
  other input units. All other census counts and layout hashes are unchanged.
- 8,057 BTF-named fields, 222 in-bounds unresolved offsets, 61 excluded
  out-of-bounds offsets; 126 typed table-store writes and 62 typed callback
  registration sites.
- Latest raw census, manifest comparison and four-vCPU KVM:
  `results/m3-external-slots-20261004/`. Inputs are reused from
  `.build/m3-discovery-inputs/`; large guest artifacts remain in `.build/`.
- The add-field tool preserves `pipe_buffer`'s name, type ID and references.
  Canonical and G guest layouts give the same old/new version hashes.
  Embedded-value growth is refused because it requires parent relayout.
- Four-vCPU KVM migrates all 16 live `pipe_buffer` entries at G's quiesce
  point and repoints the staged owner. Its old version matches the manifest.
  Stock-verifier BPF reads/mutates the reachable candidate; a writer is gated.
  Abort restores native bytes plus the queued writer's byte. A generated
  migration failure after eight entries also rolls back before installation.
  `VERSIONED-UPGRADE.md` is generated from measured guest records.
- Guest: Linux 7.1.8-00274-g94ef8c32f3d5-dirty, GCC 13.3.0; source IR:
  Clang 18.1.3. KVM uses four vCPUs and the existing G arena baseline.
- Next: publish a versioned provider and exercise read/write. Pipe and eventfd
  trials stage and abort; Z's provider lacks a loadable entry and completed
  wait/wake/task/lifetime effects. Arena compat provides isolation, not
  verification. Full provider replacement remains unproved.
