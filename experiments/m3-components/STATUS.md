# M3 component model status (2026-10-04)

- Whole-IR E2/P discovery uses the pinned canonical linked IR and matching
  BTF. Manifest, counts, typed imports, shared types and all 1,031 BusyBox
  assignments are generated in this directory. Ownership remains a candidate,
  not proof of exclusivity, lifetime or synchronization.
- This run adds constant-size LLVM memcpy/memmove/memset field accesses.
  Exact pointer bases and native struct member spans determine overlaps;
  sources read, destinations write. Padding, unknown/zero lengths, overflow
  and unrelated bases do not establish field accesses. Whole-object GEPs are
  object addresses, not field zero. No verifier or kernel code changed.
- 12,353 bulk access records across 1,621 functions. Census now has 1,266
  candidates (+23): 816 single-source, 441 shared/unresolved (+24), nine
  table-only. Median three members; maximum 1,000 (+59).
- 1,004 assigned ops tables (+11), 1,002 BTF-typed (+10), 1,616 unassigned.
  15,064 typed cross-component imports (+1,052), 193 unresolved (+17).
  9,367/11,406 BTF signatures have object versions. Every type-version entry
  is unchanged; bulk accesses update member/read/write sets and table evidence.
- BusyBox assignments: 581/1,031 (+9), 248 in multiple candidates (+14),
  450 unassigned (-9). No previously assigned function loses all candidates.
  8,701 named fields, 240 unresolved in-bounds offsets, 61 excluded out of
  bounds; 126 typed table-store writes and 62 typed callback registrations.
- Raw census, automatic delta, tests and four-vCPU KVM:
  `results/m3-bulk-ownership-20261004/`. Whole-IR/P outputs reuse
  `.build/m3-discovery-inputs/`; the superseded ownership output was removed.
  Large guest build artifacts stay in `.build/m3-g-migrate/`.
- Four-vCPU KVM rerun: all 16 live exported pipe buffers migrate at G quiesce;
  same-name BTF growth preserves IDs/references and binds the old manifest hash.
  Generated diagnostic packages publish at epochs 1 (old), 2 (new), 3 (rollback).
  One loaded caller reads all epochs and mutates/read-backs at epoch 2.
  A fresh rollback admission preserves single-use grants; a writer stays gated.
- Normal and injected failure after eight entries both restore 14 native bytes.
  `VERSIONED-UPGRADE.md` is generated from the measured guest records.
  Guest Linux 7.1.8-00274-g94ef8c32f3d5-dirty; Clang 18.1.3 BPF, GCC 13.3.0 fixture.
- The diagnostic packages access G's exported graph; original pipe methods
  remain native. Their lock/wait/wake/lifetime imports and external-reference
  migration remain open. Arena compat provides isolation, not verification.
  Compiled kernel-function/composed BusyBox gain: zero. Next: remaining opaque
  bulk accesses and table ownership, then source-provider replacement.
