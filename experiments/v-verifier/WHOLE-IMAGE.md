# Whole-image types

Completed WK `001808`: **2,813 admitted/2,605 closed**; -16 admitted/+3 closed, unattributed. Gains pending; separate native/BPF KVM pairs.

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| [Selected immutable scalar tables](SELECTED-TABLES-20261010.md) | Focused `amd_pmu_event_map` independently admitted on canonical stock KVM; expected WK gain one; full-run delta pending | 4,096 separate native/eBPF KVM pairs, zero differences/six words; 80 returns; two named globals safe; 397 processed; 146 host pairs/eight exclusions |
| [Unused pointer arguments at every arity](UNUSED-PROTOTYPES-20261010.md) | Two focused tracepoint stubs independently admitted; WK delta pending; logical type tags retained | 4,096 separate native/eBPF KVM pairs, zero differences/six words; both argument producers and consumer effects retained; three globals safe; 40 processed |
| [Immutable sentinel and nested predicate regression repair](ACPI-REGRESSION-20261010.md) | Focused `acpi_pnp_match` independent body restored; WK delta pending; later `strlen` still rejects the complete load | 4,096 separate native/eBPF KVM pairs, zero differences/six words; seven independent globals safe; 60,242 processed; 969 record/effect and 1,802 storage host comparisons |
| [Read-call and physical void-result ABI regression repairs](REGRESSIONS-20261010.md) | Focused independent bodies restored: `regsafe`, `regs_exact`, `map_lsapic_id`; WK delta pending. `acpi_pnp_match` is covered by the sentinel/predicate repair above | 4,096 native/eBPF KVM pairs, zero differences/six words; isolated old pointer and void-metadata failures retained |
| Immutable fields/mixed padded records/shared offset proof | `intel_pt_validate_hw_cap`: one offset failure/three folded reads; focused global admits/diagnostic 46→153 slots | Varied capabilities: 4,096 matches/all 18 descriptors/both returns; independent global/2,348 processed. Original: 4,096 matches/zero-initialized words only; baseline: unbounded-offset rejection. Host: 61 pairs/five exclusions; six table tests pass |
| Mutable record fields/constant addresses/non-power-of-two no-wrap bounds |  two offset failures (`ktime_get_ntp_seconds`, `ntp_tick_length`), 7→4 slots each; focused NTP independent admission | Updates: 4,096 matches/six words; two independent exports/266 processed. Original NTP: 4,096 matches/zero field only; baseline: unbounded-offset rejection. Host: 5,200 pairs/100 updates; wrapped 24-byte stride counterexample retained |
| Finite mutable-array constant-address reads/storage/updates retained | three offset failures (`cachemode2protval`, Intel/Zhaoxin event maps); original cache-mode global admits, 9→46 slots | Cache mode: 4,096 matches/eight inputs/six words; 50 processed. Baseline rejects unbounded offset. Host: 352 update/wrapped-address pairs/eleven exclusions |
| Checked products/modular/high-word multiplication/overflow flags | `adjust_scalar_min_max_vals` lowers ten intrinsics; 1,701 slots; baseline: four __multi3 failures | 4,096 matches/six words; 64 signed-minimum × −1 cases; three globals admitted, 452 processed; 214,380 host pairs/exhaustive byte inputs |
| Public aggregate inlining/exports/prototypes/write-attribution retained | 36 failures; `bpf_mkobj_ops`/`make_bad_inode` 174 slots each; standalone aggregate-exports unsupported | 4,096 matches/six words, nested returns/volatile writes; containing global admitted/38 processed; 18 host cases/1,024 native pairs |
| Chained/dense tables/modular offsets | `base64_encode`/`HUF_selectDecoder` nine/four loads removed; 132→1,068/27→458 slots. Decoder admitted; base64 execution untested | Decoder: 4,096 matches/16 rows/both returns; global admitted/7,330 processed. Generic: 4,096 matches/three globals admitted; 1,290 host/eight exclusions |
| Nested-array modular addresses/NULL/coalescing | `inat_get_escape_attribute`/`inat_get_group_attribute`, four reads removed; 38→103/43→432 slots | 4,096 matches/six words; three globals admitted, 297 processed; 181 host pairs/nine exclusions |
| Independent extensions removed; widths/caller-extensions retained | `inat_get_opcode_attribute`/`inat_get_last_prefix_id` byte masks/7/11 slots unchanged. Baseline admits bpf_opcode_in_insntable (six slots); no new rule | Opcode: 4,096 matches/six words/all 256 byte inputs; global admitted/12 processed; widths 1–64. Prior: 4,096 matches/three globals, 46 processed; signed-offset failure retained |
| Narrow immutable cells/≤32-word packing | `put_dec_trunc8`/`put_dec_full8`, eight removed reads; 60→451/45→457 slots | 8,192 matches/six words; three globals admitted, 21,013 processed; 867 host cases/exclusions |
| Private aggregate inlining/calls/scopes/writes preserved | `vsnprintf`, `bstr_printf` emit BPF; standalone exports unsupported; four drivers compile | 4,096 matches/six words; two globals admitted, 40 processed; 1,024 host pairs/eligibility checks |
| Packed reader → U memory model | 0 claimed | LLVM only; differential unrun |
| Frozen pointer/address reads/closed graphs | `perf_event_groups_first`, four reads | Existing 4,096 matches; globals/readers admitted |
| Promoted pointers/private callers | `perf_event_groups_first` register/prototype retained | Existing 4,096 matches |
| Dynamic scalar cells | `inactive_is_low`, two checked reads | Existing 4,096 matches |

Stock limits unchanged. **Open:** WK gains/driver-regressions/typed-memory; general selected-pointer bounds (earlier control retained; two proved immutable scalar arms now lower). [Overflow raw](../../results/v-overflow-results-20261010.tar.gz). Image-admission/boot unclaimed. Exclusions: writer/escape/atomic/unknown-call/annotation; inlining preserves effects.

Raw: [public](../../results/v-pure-results-20261010.tar.gz),
[immutable fields](../../results/v-constant-fields-20261010.tar.gz),
[record fields](../../results/v-core-offsets-20261010.tar.gz),
[mutable reads](../../results/v-finite-loads-20261010.tar.gz),
[bytes](../../results/v-selected-tables-20261010.tar.gz) (baseline admitted; dense-view withheld/1,112 host-only pairs),
[chained](../../results/v-type-next-20261010.tar.gz),
[nested](../../results/v-nested-tables-20261010.tar.gz),
[scalar ABI](../../results/v-table-fields-20261010.tar.gz),
[packed](../../results/v-packed-tables-20261010.tar.gz),
[private returns](../../results/v-register-results-20261010.tar.gz),
[packed diagnostic](../../results/v-packed-read-checkpoint-20261010.tar.gz),
[frozen](../../results/v-frozen-pointer-reads-20261010.tar.gz).
[Full report/rounds](../../archive/history/2026-10-10-v-verifier-rounds.md#immutable-field-report-before-condensation).
[Preservation audit](../../results/docs-cleanup-v-immutable-field-report-20261010.tar.gz).
[Cleanup CSV](cleanup-v-immutable-field-report.csv).
