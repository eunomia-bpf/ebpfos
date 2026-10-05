# BusyBox end-to-end measurement

**Canonical cohort:** 992 executed functions, 107,403 calls; Linux `4a73cdb32`, LLVM 18.1.3. [Table](canonical-executed.tsv), [inputs](canonical.json): `/workspaces/canonical/20261005-4a73cdb32/` (image, linked IR, full linker map, BTF, config, features, native symbols, KOperation IDs).

<!-- UNIFIED_ROUND_BEGIN -->
**End-to-end running: not yet measured.** Real-entry stock loads completed; no binding/BusyBox oracle.

| First end-to-end stage | Leading failure classes | Functions |
| --- | --- | ---: |
| load | native_kfunc_permission 215; other verifier 74; typed_container_offset 60; … | 410 |
| resolve | missing extern variable BTF 310; function BTF 17; type mismatch 11 | 338 |
| codegen | invalid inline-asm register/token 33; call argument limit 28; native stack arguments 23; … | 191 |
| entry | missing native BTF function 16; argument count 15; parameter type 4; … | 37 |
| lower | Invalid no_cfi record | 2 |
| link | libbpf_call_relocation | 1 |
| Pending build | Absent from prior de109 cohort/compiler table | 6 |
| Pending substitution | Stock loaded, not bound or run | 7 |

| Blocking callee | Roots blocked | Form class |
| --- | ---: | --- |
| _raw_spin_lock | 24 | native_kfunc_permission |
| init_user_ns | 15 | missing_extern_variable_btf |
| contig_page_data | 14 | missing_extern_variable_btf |
| page_offset_base | 13 | missing_extern_variable_btf |
| __supported_pte_mask | 9 | missing_extern_variable_btf |

Import rejection: 215 canonical load cases. Hubs count affected roots and can overlap. Raw `results/m2-repin-4a73-20261005/projection-r-de109/report/` has every class/function; arena compat provides isolation, not verification.
<!-- UNIFIED_ROUND_END -->

Full R batch on 4a73: 779 emitted, seven admitted, 350 BTF-resolution, 421 verifier and one link failure. Current-cohort intersection: 986 completed roots, 756 emitted, seven admitted; six roots pending a new build. R's objects use de109 IR/BTF, so this is a compatibility load, not a fresh matching-image build. Raw `results/m2-repin-4a73-20261005/r-de109/load/`.

Frozen 784-object control on 4a73: seven admitted, 362 BTF-resolution, 414 verifier, one link; no first outcome changed from de109 (compiled/admitted +0/+0). Within 986 known current-cohort roots, the two prior compiler batches give 750 → 756 emitted and 6 → 7 admitted; recipes/IR differ, running delta unmeasured. Raw `results/m2-repin-4a73-20261005/known-root-movement.json`.

Lossless four-vCPU trace exactly joins 20,947 IR definitions; fault, typed lease and context export/free services are in BTF. [R/lane handoff](REPIN.md); pin code `1c8a8487`. Previous cohorts archived under `cohorts/`; counts are not compared across denominators.

38 reporter tests pass; 0/82 deleted Python paths present. No product Python producer was found or invoked. Next: R rebuilds the current cohort against this pin, including six absent roots, and binds all accepted real entries together for the BusyBox oracle.
