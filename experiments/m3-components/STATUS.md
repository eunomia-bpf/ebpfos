# M3 component model status (2026-10-05)

- Whole-IR E2/P discovery uses pinned canonical linked IR and matching BTF.
  Manifest, typed interfaces, per-type versions, fields, ops tables and all
  1,031 BusyBox assignments are generated. Ownership remains a candidate,
  not proof of exclusivity, lifetime or synchronization.
- Canonical rerun finds 1,264 candidates (-2),
  815 single-source, 440 shared/unresolved, nine table-only; median three
  members, maximum 1,000. BTF hashes unchanged; assignment deltas generated.
- 1,005 assigned ops tables (+1), 1,003 BTF-typed; 1,615 unassigned.
  15,033 typed cross-component imports (-31), 193 unresolved.
  9,360/11,398 BTF signatures have object versions. BusyBox: 581/1,031
  assigned, 246 in multiple candidates (-2), 450 unassigned.
- `field-ownership.tsv` for U's field write declarations. 8,922 rows:
  5,789 single-source owner candidates, 2,287 ambiguous with no selected
  owner (2,052 competing sources, four overlaps, 231 unresolved offsets), 846 no writer.
  It records struct version, field, candidate owner, exact BTF type/offset,
  bitfield width, image-local type IDs, and writer functions/sources.
- `write_candidates(path, component, type_version)` selects only matching
  candidate rows. Tests keep unknown/shared writers, conflicting fields and
  mismatched/missing versions ambiguous. Anonymous members and typedef-backed
  layouts are resolved without changing hashes. No write permission is granted.
- New: debug member names require containment; preceding members cannot name
  padding/out-of-object offsets. A flexible-array base names no fixed capacity.
  1,362 exact records renamed, 35 bulk records restored; raw deltas generated.
  U scalar inputs remain 3,325, byte-identical. Eight diagnostic tests pass.
  Latest raw: `results/m3-field-bounds-20261005/`; nominal excluded offsets 61->335.
  Whole-IR/P outputs reuse `.build/m3-discovery-inputs/`; guest artifacts
  stay in `.build/m3-g-migrate/`. No kernel/verifier changes this run.
- Latest real four-vCPU upgrade: `results/m3-bulk-ownership-20261004/kvm/`.
  All 16 live exported pipe buffers migrate at G quiesce. Same-name BTF growth
  preserves IDs/references and binds the old hash to the manifest.
  Generated diagnostic packages publish at epochs 1 (old), 2 (new), 3 (rollback).
  Normal rollback and an injected failure after eight entries restore 14 bytes.
  Guest Linux 7.1.8-00274-g94ef8c32f3d5-dirty; Clang 18.1.3 BPF, GCC 13.3.0 fixture.
- Diagnostic accessors use G's exported graph; original pipe methods remain
  native. Their lock/wait/wake/lifetime imports and external-reference migration
  remain open. Arena compat provides isolation, not verification.
  Compiled kernel-function/composed BusyBox gain: zero. Next: object-array offsets and opaque accesses;
  U now consumes the field table for exact scalar declarations.
