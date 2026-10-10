# Whole-image type rules

Last completed WK `212020`: **2,829 own-body / 2,602 closure-complete**;
+20 (21 gained/one lost), no per-rule attribution. Loss unmeasured (U jump
limit). Seven repairs cover four original losses; four later drivers compile,
admission pending.

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Lower scalar checked products to modular multiplication/high-word limbs; keep overflow flags | Pending WK: `adjust_scalar_min_max_vals` lowers ten intrinsics and emits 1,701 slots; exact baseline fails four `__multi3` calls | 4,096 separate native/BPF KVM pairs, zero differences/six words; 64 signed-minimum × −1 cases; three globals admitted, 452 processed; 214,380 host pairs/exhaustive byte inputs |
| Inline bound public aggregate results; retain exports/prototypes/write attribution | Pending WK: 36 recorded failures; `bpf_mkobj_ops` / `make_bad_inode` emit 174 slots each; standalone aggregate exports remain unsupported | 4,096 separate native/BPF KVM pairs, zero differences/six words, nested returns/volatile writes; containing global admitted, 38 processed; 18 host cases/1,024 native pairs |
| Chained addresses/dense homogeneous integer tables; complete modular byte offset | Pending WK: `base64_encode` / `HUF_selectDecoder` remove nine/four loads; 132→1,068 / 27→458 slots. Decoder admitted; base64 execution untested | Original decoder: 4,096 separate native/BPF KVM pairs, zero differences, 16 rows/both returns; global admitted, 7,330 processed. Generic: 4,096 matching pairs/three globals admitted; 1,290 host cases/eight exclusions |
| Nested-array modular offsets; original addresses/NULL; adjacent-cell coalescing | Pending WK: `inat_get_escape_attribute` / `inat_get_group_attribute`, four reads removed; 38→103 / 43→432 slots | 4,096 separate KVM pairs, zero differences/six words; three globals admitted, 297 processed; 181 host pairs/nine exclusions |
| Remove native extension promises from independent integer formals; retain widths/caller extensions | Pending WK: `inat_get_opcode_attribute` / `inat_get_last_prefix_id` byte masks; unchanged 7/11 slots | 4,096 separate KVM pairs, zero differences/six words; three globals admitted, 46 processed; byte baseline rejects; separate signed-offset failure retained |
| Pack narrow immutable cells into ≤32 scalar words | Pending WK: `put_dec_trunc8` / `put_dec_full8`, eight reads removed; 60→451 / 45→457 slots | 8,192 separate KVM pairs, zero differences/six words; three globals admitted, 21,013 processed; 867 host cases/exclusions |
| Inline private aggregate returns; preserve calls/scopes/writes | Pending WK: `vsnprintf`, `bstr_printf` emit BPF; standalone aggregate exports unsupported; four repaired drivers compile | 4,096 separate KVM pairs, zero differences/six words; two globals admitted, 40 processed; 1,024 host pairs/eligibility checks |
| Packed-reader candidate deferred to U's memory model | 0 claimed | LLVM only; differential unrun |
| Frozen pointer/address words through closed read graphs | Pending WK: `perf_event_groups_first`, four checked reads | Existing 4,096 separate KVM pairs, zero differences; globals/readers admitted |
| Promoted pointers through real private callers | Pending WK: `perf_event_groups_first` register/prototype retained | Existing 4,096 KVM pairs, zero differences |
| Dynamically indexed complete scalar cells | Pending WK: `inactive_is_low`, two checked reads | Existing 4,096 KVM pairs, zero differences |

Stock limits unchanged. **Open:** full-image gains, driver regressions,
typed-memory result; switch-table reads through selected pointers still lose
offset bounds (failed control retained). Overflow evidence:
`results/v-overflow-results-20261010.tar.gz` (`summary.json`,
`adjust-baseline-codegen.log`, `adjust.o`, `host/`, `differential-corner/`).
Focused controls establish neither image admission nor boot. Read rules retain
writer/escape/atomic/unknown-call/annotation exclusions; result inlining preserves effects.

Raw: [public results](../../results/v-pure-results-20261010.tar.gz),
[chained tables](../../results/v-type-next-20261010.tar.gz),
[nested tables](../../results/v-nested-tables-20261010.tar.gz),
[scalar ABI](../../results/v-table-fields-20261010.tar.gz),
[packed tables](../../results/v-packed-tables-20261010.tar.gz),
[private returns](../../results/v-register-results-20261010.tar.gz),
[packed diagnostic](../../results/v-packed-read-checkpoint-20261010.tar.gz),
[frozen reads](../../results/v-frozen-pointer-reads-20261010.tar.gz).
[Full table/failures/exclusions/evidence descriptions](../../docs/history/2026-10-10-v-verifier-rounds.md#public-results-and-chained-tables-report-before-condensation).
[Preservation audit](../../results/docs-cleanup-v-public-report-20261010.tar.gz).
