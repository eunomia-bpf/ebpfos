# BusyBox end-to-end measurement

**Canonical cohort:** 1,009 executed functions, 109,951 calls; Linux `c775e673d`, LLVM 18.1.3. [Table](canonical-executed.tsv), [inputs](canonical.json): `/workspaces/canonical/20261005-c775e673d/` (image, IR, matching map, BTF, config, raw trace, actual features/symbols/operation IDs). Native BTF: 9,446 VARs / ten DATASECs, I dc2288d2 scoped storage / pahole v1.31.

<!-- UNIFIED_ROUND_BEGIN -->
**End-to-end running: 18/991**

Latest table: `20261005-26081f95a`, `17f92ccf5cd6`. Substituted 22; exercised 19; compiled calls 6629; divergence -1. Call share unmeasured. Workload oracle passed.

| First stage | Functions | Leading failure classes |
| --- | ---: | --- |
| extract | 812 | unavailable_native_import 812 |
| load | 118 | other_verifier_or_interleaved 51; typed_container_offset 21 |
| codegen | 18 | <inline asm>:1:2: error: invalid register/token name 5; register_constraint_output:{rsp} 3 |
| entry | 17 | native_btf_function_count_0 7; native_argument_count 5 |
| workload | 4 | not_exercised 3; native_fallback 1 |
| resolve | 3 | missing_extern_variable_btf 3 |
| lower | 1 | LLVM ERROR: Instruction Combining did not reach a fixpoint after 1 iterations 1 |

Emitted 143; stock admitted 22; native permission rejections 3. Full diagnostics: `results/m2-status-publication-20261005.tar.gz/completed-report/summary.json`.

| Blocking callee | Roots affected | Form class |
| --- | ---: | --- |
| write_ibpb | 808 | unavailable_native_import |
| asm_load_gs_index | 2 | unavailable_native_import |
| blake2s_compress_avx512 | 2 | unavailable_native_import |

Removed Python paths present: 0/82 (filesystem snapshot, not a use claim); `results/m2-status-publication-20261005.tar.gz/completed-report/python/restored.tsv`.

Arena compat isolates, not verifies. [Inputs/handoff](REPIN.md); [round history](../../docs/history/m2-busybox-unified-rounds.md).
<!-- UNIFIED_ROUND_END -->

Next: full matching 1,009-root c775 composition; R has started the e89cec60 recipe against U's instrumented c775 image. No completed new build/load/workload result yet. Publisher verified against retained KVM evidence: compiled/admitted/running 143/22/18 unchanged (+0/+0/+0); 51 report tests pass.
