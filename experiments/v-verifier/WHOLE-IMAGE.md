# Whole-image type rules

WK `212020`: 2,829 own-body admissions (+20; 21 gained, one lost), without per-rule attribution. Its only loss is an unmeasured U driver jump-limit failure. Seven repaired V bodies are confirmed, including all four original V losses. Four later V regression drivers still compile; their independent admission awaits WK. No separate image round ran.

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Pack narrow immutable integer-table cells into at most 32 scalar words | Pending WK; `put_dec_trunc8` / `put_dec_full8` lose eight variable `decpair` reads through WK stages. Bodies grow 60→451 / 45→457 instructions | Generic table controls: 8,192 paired separate native/eBPF KVM cases, zero differences across six words, including 4,096 with four lookups in one function. Three source globals independently admitted; 21,013 processed instructions, unchanged limits. 867 host cases cover narrow cells and GEP wraparound; exclusions pass |
| Inline private aggregate-return calls before per-function extraction; preserve ordinary calls, source scopes and existing write declarations | Pending WK; `vsnprintf` and `bstr_printf` now emit BPF, versus baseline “only small returns supported”. Standalone aggregate exports remain unsupported; four repaired V drivers still compile | Generic ABI control: 4,096 paired separate native/eBPF KVM cases, zero differences across six words; two source globals independently admitted, 40 processed instructions under unchanged limits. Eligibility/exclusion checks and 1,024 host pairs pass |
| Packed-reader candidate deferred while U checks the memory model | 0 claimed; WK unchanged | Not run; focused LLVM check only |
| Follow frozen pointer/address words through closed read graphs | Pending WK; `perf_event_groups_first` emits four checked reads | Existing control: 4,096 paired separate native/eBPF KVM cases, zero differences; source globals/readers independently admitted |
| Recover promoted pointers through real private callers | Pending WK; `perf_event_groups_first` keeps its actual register/prototype | Existing promoted-read control: 4,096 paired KVM cases, zero differences |
| Check dynamically indexed complete scalar cells | Pending WK; `inactive_is_low` emits two checked reads | Existing global-array control: 4,096 paired KVM cases, zero differences |

Open: image-wide gains for queued rules, V driver regressions, and U's typed-memory-model result. Focused checks do not establish whole-image admission or boot. Writers, escapes, atomics, unknown calls and unsupported/annotated inputs retain their exclusions.

Raw: [results/v-packed-tables-20261010.tar.gz](../../results/v-packed-tables-20261010.tar.gz) (core inputs/stage diagnostics, frozen compilers, host controls, KVM logs and baseline rejection), [results/v-register-results-20261010.tar.gz](../../results/v-register-results-20261010.tar.gz) (compiler snapshots, focused inputs/diagnostics, control bitcode, both KVM serial logs and stock verifier output; includes the initial wrong-name diagnostic), [results/v-packed-read-checkpoint-20261010.tar.gz](../../results/v-packed-read-checkpoint-20261010.tar.gz), [results/v-frozen-pointer-reads-20261010.tar.gz](../../results/v-frozen-pointer-reads-20261010.tar.gz). Every rule, previous differential result, regression, restriction and evidence path remains in the full table in history.

[Full technical record and rounds](../../docs/history/2026-10-10-v-verifier-rounds.md#whole-image).
