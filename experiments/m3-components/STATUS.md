# M3 component model status (2026-10-05)

- Whole-IR E2/P discovery uses pinned canonical linked IR and matching BTF.
  Manifest, typed interfaces, per-type versions, fields, ops tables and all
  1,031 BusyBox assignments are generated. Ownership remains a candidate,
  not proof of exclusivity, lifetime or synchronization.
- Canonical rerun finds 1,290 candidates (+1),
  828 single-source, 453 shared/unresolved, nine table-only; median three
  members, maximum 984. BTF hashes unchanged; assignment deltas generated.
- 1,001 assigned ops tables, 999 BTF-typed; 1,619 unassigned.
  16,213 typed cross-component imports (+12), 204 unresolved (+1).
  9,388/11,447 BTF signatures have object versions. BusyBox: 584/1,031
  assigned, 254 in multiple candidates, 447 unassigned.
- `field-ownership.tsv` for U's field write declarations. 9,042 rows:
  5,878 single-source owner candidates, 2,325 ambiguous with no selected
  owner (2,085 competing sources, four overlaps, 236 unresolved offsets), 839 no writer.
  It records struct version, field, candidate owner, exact BTF type/offset,
  bitfield width, image-local type IDs, and writer functions/sources.
- U's `write_candidates(path, component, type_version)` selects matching
  candidate rows only; shared writers and missing/conflicting versions remain
  ambiguous. Anonymous/typedef-backed layouts retain their hashes; no rights granted.
- New: constant byte GEPs at LLVM member boundaries of typed struct-array
  addresses extend P's table-store rule to E2 field accesses. Opaque bases,
  dynamic byte offsets, padding/interior/one-past offsets remain unresolved.
  Seven E2 and four discovery tests pass. Exact IR records +161; 16 components
  change; table/BusyBox assignments unchanged. U scalar inputs 3,373->3,377 (+4).
  Generated manifest/report state that nominal BTF matches do not prove semantic type identity.
  Latest raw: `results/m3-byte-members-20261005/`; nominal excluded offsets: 91.
  Reuse `.build/m3-discovery-inputs/` and `.build/m3-g-migrate/`; duplicate IR output deleted.
- Latest real four-vCPU upgrade: `results/m3-bulk-ownership-20261004/kvm/`.
  All 16 live exported pipe buffers migrate at G quiesce. Same-name BTF growth
  preserves IDs/references and binds the old hash to the manifest.
  Generated diagnostic packages publish at epochs 1 (old), 2 (new), 3 (rollback).
  Normal rollback and an injected failure after eight entries restore 14 bytes.
  Guest Linux 7.1.8-00274-g94ef8c32f3d5-dirty; Clang 18.1.3 BPF, GCC 13.3.0 fixture.
- Diagnostic accessors use G's exported graph; original pipe methods remain
  native. Their lock/wait/wake/lifetime imports and external-reference migration
  remain open. Arena compat provides isolation, not verification.
  Compiled kernel-function/composed BusyBox gain: zero. Next: recover semantic types across LLVM folding;
  U now consumes the field table for exact scalar declarations.
