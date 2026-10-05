# BusyBox end-to-end measurement

**Canonical cohort:** 1,016 executed functions, 113,133 calls; Linux `c58c6a6dc`, LLVM 18.1.3. [Table](canonical-executed.tsv), [inputs](canonical.json): `/workspaces/canonical/20261005-c58c6a6dc/` (image, linked IR, full linker map, BTF, config, features, native symbols, KOperation IDs).

<!-- UNIFIED_ROUND_BEGIN -->
**End-to-end running: not yet measured.** Real-entry stock loads completed; no binding/BusyBox oracle.

| First end-to-end stage | Leading failure classes | Functions |
| --- | --- | ---: |
| load | native_kfunc_permission 209; other verifier 70; typed_container_offset 59; … | 415 |
| resolve | missing extern variable BTF 313; function BTF 16; type mismatch 11 | 340 |
| codegen | invalid inline-asm register/token 33; call argument limit 29; native stack arguments 23; … | 193 |
| entry | missing native BTF function 16; argument count 15; parameter type 4; … | 37 |
| lower | Invalid no_cfi record | 2 |
| link | libbpf_call_relocation | 1 |
| Pending build | Absent from prior de109 cohort/compiler table | 21 |
| Pending substitution | Stock loaded, not bound or run | 7 |

| Blocking callee | Roots blocked | Form class |
| --- | ---: | --- |
| _raw_spin_lock | 22 | native_kfunc_permission |
| init_user_ns | 15 | missing_extern_variable_btf |
| contig_page_data | 14 | missing_extern_variable_btf |
| page_offset_base | 13 | missing_extern_variable_btf |
| __supported_pte_mask | 9 | missing_extern_variable_btf |

Import rejection: 209 canonical load cases. Hubs count affected roots and can overlap. Raw `results/m2-repin-c58c-20261005/projection-r-de109/report/` has every class/function; arena compat provides isolation, not verification.
<!-- UNIFIED_ROUND_END -->

Full unchanged R batch on c58: 779 emitted, seven admitted, 350 BTF-resolution, 421 verifier and one link failure. Same batch on 4a73: compiled/admitted +0/+0; 15 first-failure classes changed. Running and its delta stay unmeasured. Raw `results/m2-repin-c58c-20261005/r-de109/load/{summary.json,changes.tsv}`.

Current-cohort projection: 995 completed compiler roots, 763 emitted, seven admitted; 21 roots pending. Objects use de109 IR/BTF; this is a compatibility load, not a fresh matching-image build. No admission is reported as running.

R's original four-vCPU native control passed (command exits 0/0, cmp exit 0), with zero bindings. Reporter now retains those exit statuses explicitly; this supplies no compiled execution count. Raw `results/m2-repin-c58c-20261005/r-native-control/report/`; 39 reporter tests pass, 0/82 removed Python paths present.

[Current R/lane handoff](REPIN.md). Fault, typed lease, context export/free and reference-result services are in matching BTF. The lossless trace joins 20,951 IR definitions. Commit `6506dee40` landed after the c58 snapshot and is outside this pin; previous cohorts are archived under `cohorts/`.

Next: R rebuilds this canonical cohort against its matching inputs and binds all accepted real entries together for the BusyBox oracle. No removed generator was restored or invoked.
