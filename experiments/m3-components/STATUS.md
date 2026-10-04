# M3 component model status (2026-10-04)

- Pinned canonical linked IR/BTF feed whole-IR E2/P discovery. Generated
  manifest, per-component counts, imports, shared types, and BusyBox mapping
  are in this directory. Raw inputs: `results/m3-component-discovery-20261004/`.
- 1,243 versioned candidates: 817 single-source writers, 417 shared or
  unresolved writer types, nine typed table-only descriptors. Median three
  member functions; maximum 941.
- 986 ops tables assigned, 978 BTF-typed; 1,634 unassigned or tied.
  8,057 BTF-named fields, 222 in-bounds unresolved offsets, and 61 excluded
  out-of-bounds offsets. Table-only descriptors have no recorded writer.
- 13,992 BTF-typed cross-component imports; 174 unresolved. 9,242/11,218
  distinct BTF signatures carry object versions. 571/1,031 BusyBox functions
  map to a candidate, 233 to multiple candidates, and 460 to none.
- Indexed `pipe_buffer.ops` store resolution assigned `anon_pipe_buf_ops` and
  `anon_pipe_buf_release`; raw P/manifest diff:
  `results/m3-indexed-table-store-20261004/`. The regenerated manifest still
  binds and passes G's four-vCPU migration/rollback KVM trial in `kvm/`.
- `pipe_buffer` has the same BTF layout hash in the pinned canonical image and
  G's arena image. A generated add-field migration copied all 16 live buffer
  entries and repointed the staged pipe owner. Stock-verifier BPF confirmed
  owner reachability, read and mutated length/new field. A writer stayed gated;
  abort resumed native bytes plus its byte in four-vCPU KVM. A generated
  migration error after eight entries also rolled back before publication.
  Generated migration now binds the old BTF layout to the discovered
  `struct:pipe_buffer` version before code emission. Raw:
  `results/m3-pipe-version-manifest-20261004/`; see `VERSIONED-UPGRADE.md`.
- G's generic owned-array relayout now migrates the full array and repoints
  the staged owner. The four-vCPU rerun again passed 16 migrated entries,
  verifier-admitted probe/mutation, native abort, and an eight-entry injected
  failure rollback. Raw: `results/m3-pipe-version-relayout-20261004/`.
- Earlier live eventfd staged migration and rollback also pass in four-vCPU
  KVM: `results/m3-component-version-api-20261004/`.
- Next: publish a versioned provider and exercise read/write. Current pipe
  and eventfd trials stage and abort; Z's generated provider has no loadable
  entry or completed wait/wake/task/lifetime effects. Arena compat provides
  isolation, not verification.
