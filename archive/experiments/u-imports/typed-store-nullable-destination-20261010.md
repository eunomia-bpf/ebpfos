# U: nullable destinations retained, 2026-10-10

| Rule | Functions newly admitted in WK | Differential |
| --- | --- | --- |
| Preserve maybe-NULL on component pointer-field reloads without an established image-wide fact; retain generic value/authority/lifetime checks | Unmeasured: diagnostic only; WK remains the sole full run | Two-level canonical read 64/64; explicitly source-checked insertion 64/64 complete topology/effects |

Four-vCPU KVM, LLVM 18.1.3, pahole 1.31, kernel base
`070ca0e24090c5b801ef2430b8fe1a87b7a513c2`, canonical configuration plus
existing L1 options, verifier limits unchanged. Candidate Linux #2 SHA256
`c7afa9b356d9a91ae186c7ba51a69316a5953a9feb5198420ebd7e9b219dde8e`;
separate native canonical guest SHA256
`b068d04e3e74e261e0965cd01ffe4f54b0ce3c3b590388b64130ab5476a0cba3`.
Canonical IR/BTF/image are referenced in place at
`/workspaces/canonical/20261006-2d3e88d9f/`.

Final control: **48 verifier verdicts, 12 admit / 36 reject**, plus two
unmeasured prerequisites (absent cgroups field; unresolved `kfree`).
[Every message](typed-store-nullable-destination-20261010.csv),
[128 read/insertion differential pairs](typed-store-nullable-differential-20261010.csv).
Real source functions remain independently checked globals with valid program
BTF. No compiler NULL checks were inserted into canonical bodies.

| Control | Result, processed instructions / message |
| --- | --- |
| NULL publication, reload, unchecked destination | Reject, 8: `R3 invalid mem access 'ptr_or_null_'` |
| Same expression with explicit source NULL condition | Admit, 13; load only |
| Loaded `next->prev` unchecked / explicitly checked | Reject, 5 / admit, 10 |
| Complete explicitly checked insertion | Admit, 13; 64/64 separate native snapshots match |
| Scalar 7, immediate/atomic 7, incompatible type/address space, partial store | All reject; exact messages in CSV |
| Missing authority / another global's authority | Both reject, 5: `field authority missing for func#1` |
| Expired RCU / expired acquired reference / reference escape | Reject, 7 / 10 / 8; lifetime messages unchanged |
| Correct-BTF invalid global argument | Reject, 2: `Caller passes invalid args into func#1` |
| Canonical LRU, includes list deletion and insertion | Reject, 29: `R1 invalid mem access 'ptr_or_null_'` |
| Canonical hlist add (`__add_hash_entry`) | Reject, 21: `R4 pointer arithmetic on ptr_or_null_ prohibited, null-check it first` |
| Canonical hlist delete (`free_hash_entry`) | No verifier verdict: libbpf cannot resolve `kfree` |
| Canonical `rb_insert_color` / `rb_erase` | Reject, 9 / 16: `R3` / `R4 invalid mem access 'scalar'` |
| Per-CPU struct read/write | Admit, 4 / 5; load-only, unchanged addresses/layouts |
| Current-task helper / actual GS slot dereference | Admit, 9 / reject, 4: `R1 invalid mem access 'scalar'` |

The correction closes the recorded NULL-reload counterexample without promoting
the old real-LRU admission to current acceptance. Conservatively nullable reads
also reject a trusted global call through loaded `group_leader`; untrusted
global chains and source-checked reads still admit. The rbtree source loads
tagged parent addresses as integers; this control establishes no provenance
rule for them. Hlist pointer-to-pointer storage and external bindings remain
separate obligations. All negative programs remain load-only.

Next implementation: image-wide field facts checked at every writer, construction
and publication state, and general typed storage emission. No per-pattern trust
waiver or inserted source guard. The diagnostic contains a private test-run
fixture and must not land as product code; the generic rule must be separated
before a kernel push/gitlink update. No whole-image increase or boot is claimed.

Raw: `results/u-nullable-store-20261010/` (initial run under `first/`, final
`summary.json`, both serial logs, compressed verifier logs, commands, source
snapshots, configuration and build logs). Initial LRU authority extraction
missed dynamic `counts[]` writes; final extraction enumerates the original
fixed array slots and reaches the actual nullable-destination rejection.
The first host build repeated the pinned `bpf_reg_state.off` API mistake;
the pin carries offsets in `var_off`, corrected before either guest ran.
Archived diagnostic:
[l1-nullable-destination-control.patch](../../tests/typed-pointer-stores/l1-nullable-destination-control.patch),
SHA256 `ece6eaca68260f3fbb75e50299484235a8667eee29b34a56ca3fdee56a206301`.
Raw is retained until this analysis and both extracts are pushed.

Published evidence is now byte-verified in
`results/u-nullable-store-20261010.tar.gz`: 252 files, 121,840,840 raw bytes,
8,445,511 compressed bytes, including the final program objects, field tables,
native oracle and source snapshots. [Inventory and hashes](typed-store-nullable-retention-20261010.csv).
The loose raw directory is retired only after both analyses and all extracts
are pushed; the archive remains. Active compiler/kernel build directories are
retained for the next model implementation control; canonical inputs are untouched.
