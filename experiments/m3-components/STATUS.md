# M3 component model status (2026-10-05)

- Whole-IR E2/P discovery uses pinned canonical linked IR and matching BTF.
  Manifest, typed interfaces, per-type versions, fields, ops tables and all
  1,031 BusyBox assignments are generated. Ownership remains a candidate,
  not proof of exclusivity, lifetime or synchronization.
- Canonical rerun retains 1,266 candidates,
  816 single-source, 441 shared/unresolved, nine table-only; median three
  members, maximum 1,000. All type versions and assignments are unchanged.
- 1,004 assigned ops tables, 1,002 BTF-typed; 1,616 unassigned.
  15,064 typed cross-component imports, 193 unresolved.
  9,367/11,406 BTF signatures have object versions. BusyBox: 581/1,031
  assigned, 248 in multiple candidates, 450 unassigned; counts unchanged.
- `field-ownership.tsv` for U's field write declarations. 8,921 rows:
  5,796 single-source owner candidates, 2,277 ambiguous with no selected
  owner (2,052 competing sources, four overlaps, 221 unresolved offsets), 848 no writer.
  It records struct version, field, candidate owner, exact BTF type/offset,
  bitfield width, image-local type IDs, and writer functions/sources.
- `write_candidates(path, component, type_version)` selects only matching
  candidate rows. Tests keep unknown/shared writers, conflicting fields and
  mismatched/missing versions ambiguous. Anonymous members and typedef-backed
  layouts are resolved without changing hashes. No write permission is granted.
- New: named BTF storage overlaps remain ambiguous, including unobserved aliases.
  Four fields gain overlap reasons; two candidates lose their owner. Empty
  structs are distinguished from unknown-size pointers; adjacent fields stay.
  U scalar inputs remain 3,325. Tests pass; complete canonical manifest unchanged.
  Latest raw: `results/m3-union-ownership-20261005/`; generated table updated.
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
  Compiled kernel-function/composed BusyBox gain: zero. Next: remaining opaque accesses/table ownership;
  U now consumes the field table for exact scalar declarations.
