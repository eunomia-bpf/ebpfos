# M3 component model status (2026-10-05)

- Whole-IR E2/P discovery uses pinned canonical linked IR and matching BTF.
  Manifest, typed interfaces, per-type versions, fields, ops tables and all
  1,031 BusyBox assignments are generated. Ownership remains a candidate,
  not proof of exclusivity, lifetime or synchronization.
- Canonical rerun finds 1,289 candidates (+25),
  827 single-source, 453 shared/unresolved, nine table-only; median three
  members, maximum 984. BTF hashes unchanged; assignment deltas generated.
- 1,001 assigned ops tables (-4), 999 BTF-typed; 1,619 unassigned.
  16,201 typed cross-component imports (+1,168), 203 unresolved.
  9,388/11,447 BTF signatures have object versions. BusyBox: 584/1,031
  assigned (+3), 254 in multiple candidates (+8), 447 unassigned.
- `field-ownership.tsv` for U's field write declarations. 9,037 rows:
  5,873 single-source owner candidates, 2,325 ambiguous with no selected
  owner (2,085 competing sources, four overlaps, 236 unresolved offsets), 839 no writer.
  It records struct version, field, candidate owner, exact BTF type/offset,
  bitfield width, image-local type IDs, and writer functions/sources.
- `write_candidates(path, component, type_version)` selects only matching
  candidate rows. Tests keep unknown/shared writers, conflicting fields and
  mismatched/missing versions ambiguous. Anonymous members and typedef-backed
  layouts are resolved without changing hashes. No write permission is granted.
- New: object-array selectors do not change a constant member's layout offset.
  Inner dynamic indices remain unresolved; no object bounds/lifetime proof.
  Exact records +2,853 net; four table owners become tied, six are reassigned.
  U scalar inputs 3,325->3,373 (+48). Nine diagnostic tests pass.
  Latest raw: `results/m3-object-array-20261005/`; nominal excluded offsets 335->91.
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
  Compiled kernel-function/composed BusyBox gain: zero. Next: opaque accesses and missing BTF interfaces;
  U now consumes the field table for exact scalar declarations.
