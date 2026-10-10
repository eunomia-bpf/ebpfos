# Whole-image types

Completed WK `212020`: **2,829 admitted / 2,602 closed**; +20 (21 gained/one lost), unattributed. Loss unmeasured (U jump limit).
WK gains pending; pairs: separate native/BPF KVM.

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Mutable record fields at constant source addresses; non-power-of-two strides require no-wrap bounds | Pending WK: two core offset failures (`ktime_get_ntp_seconds`, `ntp_tick_length`), both 7→4 slots; NTP independently admits in focused check | Varied updates: 4,096 KVM pairs, zero differences/six words; two exports independently verified, 266 processed. Original NTP: 4,096 matching pairs, zero-initialized field only; baseline rejects its unbounded offset. Host: 5,200 pairs/100 updates; wrapped 24-byte stride counterexample retained |
| Finite mutable-array reads at source constant addresses; preserve storage/updates | Pending: three offset failures (`cachemode2protval`, Intel/Zhaoxin event maps); original cache-mode global admits, 9→46 slots | Cache mode: 4,096 pairs/eight valid inputs, zero differences/six words; 50 processed. Exact baseline rejects its unbounded offset. Host: 352 mutable-update/wrapped-address pairs; eleven exclusions |
| Checked products: modular/high-word multiplication/overflow flags | Pending: `adjust_scalar_min_max_vals` lowers ten intrinsics; emits 1,701 slots; baseline: four failing `__multi3` calls | 4,096 pairs, zero differences/six words; 64 signed-minimum × −1 cases; three globals admitted, 452 processed; 214,380 host pairs/exhaustive byte inputs |
| Bound public aggregate inlining; retain exports/prototypes/write attribution | Pending: 36 failures; `bpf_mkobj_ops`/`make_bad_inode` emit 174 slots each; standalone aggregate exports remain unsupported | 4,096 pairs, zero differences/six words, nested returns/volatile writes; containing global admitted/38 processed; 18 host cases/1,024 native pairs |
| Chained/dense homogeneous tables; modular byte offsets | Pending: `base64_encode`/`HUF_selectDecoder` remove nine/four loads; 132→1,068 / 27→458 slots. Decoder admitted; base64 execution untested | Decoder: 4,096 pairs, zero differences, 16 rows/both returns; global admitted, 7,330 processed. Generic: 4,096 matching pairs/three globals admitted; 1,290 host cases/eight exclusions |
| Nested-array modular addresses/NULL/adjacent-cell coalescing | Pending: `inat_get_escape_attribute`/`inat_get_group_attribute`, four reads removed; 38→103 / 43→432 slots | 4,096 pairs match six words; three globals admitted, 297 processed; 181 host pairs/nine exclusions |
| Remove independent integer extension promises; preserve widths/caller extensions | Pending: `inat_get_opcode_attribute`/`inat_get_last_prefix_id` byte masks; unchanged 7/11 slots. Baseline admits original `bpf_opcode_in_insntable` (six slots); no new rule | Opcode: 4,096 pairs, all 256 byte inputs, zero differences/six words; global admitted, 12 processed. Driver integer widths 1–64. Prior: 4,096 matching pairs/three globals, 46 processed; signed-offset failure retained |
| Narrow immutable cells: ≤32 scalar-word packing | Pending: `put_dec_trunc8`/`put_dec_full8`, eight reads removed; 60→451 / 45→457 slots | 8,192 pairs, zero differences/six words; three globals admitted, 21,013 processed; 867 host cases/exclusions |
| Private aggregate inlining; preserve calls/scopes/writes | Pending: `vsnprintf`, `bstr_printf` emit BPF; standalone aggregate exports unsupported; four repaired drivers compile | 4,096 pairs match six words; two globals admitted, 40 processed; 1,024 host pairs/eligibility checks |
| Packed reader deferred to U memory model | 0 claimed | LLVM only; differential unrun |
| Frozen pointer/address words: closed read graphs | Pending: `perf_event_groups_first`, four checked reads | Existing 4,096 pairs match; globals/readers admitted |
| Promoted pointers through private callers | Pending: `perf_event_groups_first` register/prototype retained | Existing 4,096 pairs match |
| Dynamic complete scalar cells | Pending: `inactive_is_low`, two checked reads | Existing 4,096 pairs match |

Stock limits unchanged. **Open:** WK gains/driver regressions/typed-memory; selected-pointer tables lose bounds (failed control retained). [Overflow raw](../../results/v-overflow-results-20261010.tar.gz). No image-admission/boot claim. Exclusions: writer/escape/atomic/unknown-call/annotation; inlining preserves effects.

Raw: [public](../../results/v-pure-results-20261010.tar.gz),
[record fields](../../results/v-core-offsets-20261010.tar.gz) (`summary.json`, `wk-affected.json`, `differential-{baseline,fixed,control}/`, `core-codegen/`, `host/`),
[mutable reads](../../results/v-finite-loads-20261010.tar.gz),
[byte export](../../results/v-selected-tables-20261010.tar.gz) (baseline admitted; dense-view withheld, 1,112 host pairs only),
[chained](../../results/v-type-next-20261010.tar.gz),
[nested](../../results/v-nested-tables-20261010.tar.gz),
[scalar ABI](../../results/v-table-fields-20261010.tar.gz),
[packed](../../results/v-packed-tables-20261010.tar.gz),
[private returns](../../results/v-register-results-20261010.tar.gz),
[packed diagnostic](../../results/v-packed-read-checkpoint-20261010.tar.gz),
[frozen](../../results/v-frozen-pointer-reads-20261010.tar.gz).
[Full report/rounds](../../docs/history/2026-10-10-v-verifier-rounds.md#mutable-array-report-before-condensation).
[Preservation audit](../../results/docs-cleanup-v-mutable-array-report-20261010.tar.gz).
