# BusyBox end-to-end measurement

**Canonical cohort:** 1,015 executed functions, 106,990 calls; Linux `de109b8a1`, LLVM 18.1.3. [Table](canonical-executed.tsv), [inputs](canonical.json): `/workspaces/canonical/20261005-de109b8a1/` (image, linked IR, linker map, BTF, config, guest features and KOperation IDs).

This checkpoint joins 773 of the previous image's unchanged objects to the new trace. It is a compatibility reload, not a fresh matching-image build. [R and other lanes: input handoff](REPIN.md).

<!-- UNIFIED_ROUND_BEGIN -->
**End-to-end running: not yet measured.** Stock-load checkpoint only.

| First end-to-end stage | Leading failure classes | Functions |
| --- | --- | ---: |
| load | native_kfunc_permission (209); other_verifier_or_interleaved (69); typed_container_offset (58); … | 410 |
| resolve | missing_extern_variable_btf (329); missing_extern_function_btf (15); extern_btf_type_mismatch (12) | 356 |
| link | libbpf_call_relocation (1) | 1 |
| Pending build | No compiler outcome yet | 242 |
| Pending substitution | Stock loaded; not yet substituted | 6 |

| Blocking callee | Roots affected | Form class |
| --- | ---: | --- |
| __per_cpu_offset | 27 | missing_extern_variable_btf |
| _raw_spin_lock | 22 | native_kfunc_permission |
| init_user_ns | 15 | missing_extern_variable_btf |
| contig_page_data | 14 | missing_extern_variable_btf |
| page_offset_base | 13 | missing_extern_variable_btf |

Import hubs count distinct failed roots; targets can overlap and lie in transitive closures; full table `results/m2-repin-de109-20261005/report/import-hubs.tsv`.

Native kfunc permission rejections: 209 load cases.

Stock-load checkpoint `c3cbc63f3aec`; raw `results/m2-repin-de109-20261005/report`. No completed KVM BusyBox oracle. Stock loads measured; substitution and execution are unmeasured.

Python restoration snapshot: 0/82 deleted paths present. Presence does not establish product use; raw `results/m2-repin-de109-20261005/report/python/restored.tsv`.
Full classes and per-function outcomes: `results/m2-repin-de109-20261005/report/summary.json`, `results/m2-repin-de109-20261005/report/end-to-end.tsv`.
Arena compat provides isolation, not verification.
<!-- UNIFIED_ROUND_END -->

Full 784-object compatibility reload: compiled 784 → 784; stock admissions 6 → 7; BTF-resolution failures 711 → 362; verifier rejections 67 → 414; one libbpf call-link failure. All 546 missing-fault failures disappear. Six admissions are in the new cohort; the additional `special_mapping_close` is outside it. Running and its delta remain unmeasured. Raw `results/m2-repin-de109-20261005/reload/summary.json`; 37 reporter tests pass.

Next: R rebuilds once against the new pin and binds all accepted entries together. Old 1,031-function counts and inputs are archived under `cohorts/1031-f696333e3/`; no cross-cohort gain is claimed.
