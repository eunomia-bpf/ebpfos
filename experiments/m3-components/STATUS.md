# M3 component model status (2026-10-05)

- Whole-IR E2/P discovery uses pinned canonical IR and matching BTF.
  Manifest, type versions, interfaces, fields, tables and all 1,031 BusyBox
  assignments are generated. Ownership remains candidate evidence;
  aliases, exclusivity, lifetime and synchronization are unproved.
- Canonical census: 1,605 candidates (+315): 1,113 single-source,
  482 shared/unresolved, ten table-only; median two members, maximum 769.
  All BTF hashes unchanged; 322 candidates added, seven removed, 840 changed.
- 1,001 assigned ops tables, 999 BTF-typed; 1,619 unassigned; one owner changes.
  17,083 typed imports (+870), 213 unresolved (+9).
  9,392/11,456 BTF signatures have object versions. BusyBox: 584/1,031 assigned,
  256 multiple (+2), 447 unassigned; 61 assignments change, total unchanged.
- Generated field table for U: 9,708 rows (+666): 6,444 owner candidates,
  2,390 ambiguous with no selected owner, 874 without writers. Exact BTF
  types, offsets, versions, writer functions/sources and overlaps are recorded.
  All 300 source-ambiguous fields select no owner; 291 name that reason,
  nine remain unresolved offsets. Existing candidate->ambiguous transitions: 121.
- New: pointer debug types recover folded names with matching size/member spans.
  Typedef-backed structs retain source identity; conflicting/layout-mismatched
  views remain explicit in schema 10 and `type-ambiguities.tsv`. Empty locations
  and nonempty expressions supply no recovery. Eight E2/four discovery tests pass.
  Initial null-debug crash fixed; partial inventory discarded before full rerun.
  U scalar inputs: 3,377->3,816 (+439); inputs do not grant write permission.
  Latest raw: `results/m3-source-types-20261005/`; exact records +6,006/-6,022.
  Reuse `.build/m3-discovery-inputs/` and `.build/m3-g-migrate/`; duplicates deleted.
- Latest real four-vCPU upgrade: `results/m3-bulk-ownership-20261004/kvm/`.
  All 16 live exported pipe buffers migrate at G quiesce. Same-name BTF growth
  preserves IDs/references and binds the old hash to the manifest.
  Diagnostic packages publish at epochs 1 (old), 2 (new), 3 (rollback).
  Normal rollback and failure after eight entries restore 14 native bytes.
  Linux 7.1.8-00274-g94ef8c32f3d5-dirty; Clang 18.1.3 BPF, GCC 13.3.0 fixture.
- Diagnostic accessors use G's exported graph; original pipe methods remain
  native. Lock/wait/wake/lifetime imports and external-reference migration
  remain open. Arena compat provides isolation, not verification.
- R unified type failures: 1,012->1,016 BTF signatures; four new real entries
  prepare, one emits BPF; three fail later. Three wrapper/25 entry tests pass.
  `UNIFIED-BTF.md`, raw `results/m3-unified-btf-20261005/`; large copies deleted.
  Manifest counts/versions unchanged. Unified running is not yet measured;
  no execution gain claimed. Next: R's complete build-once four-vCPU round.
