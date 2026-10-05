# BusyBox end-to-end measurement

**Canonical cohort:** 994 executed functions, 106,494 calls; Linux `6dffecb30`, LLVM18.1.3. [Table](canonical-executed.tsv), [inputs](canonical.json): `/workspaces/canonical/20261005-6dffecb30/` (image, optimized IR, full matching map, BTF, config, raw lossless trace, actual features/symbols/operation IDs). Native BTF9,446 VARs/ten DATASECs; committed b1b4e906 encoder/pahole v1.31, native ld.lld. Later I5f847271/Vcb8b6a7c excluded.

<!-- UNIFIED_ROUND_BEGIN -->
**End-to-end running: 18/991**

Latest table: `20261005-6dffecb30`, `17f92ccf`. Checkpoint; execution unmeasured. Latest completed details are in history.

| First stage | Functions | Leading failure classes |
| --- | ---: | --- |
| extract | 807 | unavailable_native_import 807 |
| load | 118 | other_verifier_or_interleaved 47; typed_container_offset 20 |
| codegen | 18 | <inline asm>:1:2: error: invalid register/token name 5; register_constraint_output:{rsp} 3 |
| entry | 16 | native_btf_function_count_0 6; native_argument_count 5 |
| resolve | 3 | missing_extern_variable_btf 3 |
| lower | 1 | LLVM ERROR: Instruction Combining did not reach a fixpoint after 1 iterations 1 |
| pending | 31 | substitute 22; build 9 |

Emitted 143; stock admitted 22; native permission rejections 1. Full diagnostics: `results/m2-repin-6dff-20261005.tar.gz/projection/report/summary.json`.

Retained producer projection: 985/991 rows; 6 excluded, 9 missing. No matching-source rebuild.

| Blocking callee | Roots affected | Form class |
| --- | ---: | --- |
| write_ibpb | 803 | unavailable_native_import |
| asm_load_gs_index | 2 | unavailable_native_import |
| blake2s_compress_avx512 | 2 | unavailable_native_import |

Removed Python paths present: 0/82 (filesystem snapshot, not a use claim); `results/m2-repin-6dff-20261005.tar.gz/projection/report/python/restored.tsv`.

Arena compat isolates, not verifies. [Inputs/handoff](REPIN.md); [round history](../../docs/history/m2-busybox-unified-rounds.md).
<!-- UNIFIED_ROUND_END -->

Paired unchanged143-object stock control versus c775: compiled/admitted +0/+0, three resolve/118 load rejections, zero changed first outcomes/open/link/pending cases; missing fault0, four-vCPU KVM/QEMU0. No providers bound or executed; new-pin composed delta unmeasured.

Latest completed260 round: 143 compiled/22 admitted and bound/19 exercised/18 clean running,6,629 calls,17 sigaction_compat_abi fallbacks excluded,three uncalled excluded; stdout identical,divergence-1. Reporting repair changes counts +0/+0/+0. R is building the frozen c775 cohort, not this new994 set.
