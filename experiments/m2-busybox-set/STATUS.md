# BusyBox end-to-end measurement

**Canonical cohort:** 990 executed functions, 105,900 calls; Linux `6506dee40`, LLVM 18.1.3. [Table](canonical-executed.tsv), [inputs](canonical.json): `/workspaces/canonical/20261005-6506dee40/` (image, IR, map, BTF, config, guest features, symbols, KOperation IDs).

<!-- UNIFIED_ROUND_BEGIN -->
**End-to-end running: not yet measured.** Stock real-entry loads completed; the prior composed native image exits before `/init`.

| First end-to-end stage | Leading failure classes | Functions |
| --- | --- | ---: |
| load | native_kfunc_permission 209; other_verifier_or_interleaved 70; typed_container_offset 58; … | 411 |
| resolve | missing_extern_variable_btf 310; missing_extern_function_btf 17; extern_btf_type_mismatch 11 | 338 |
| codegen | <inline asm>:1:2: error: invalid register/token name 32; call_argument_limit 28; native_entry_stack_arguments 23; … | 190 |
| entry | native_btf_function_count_0 16; native_argument_count 15; native_parameter_type 4; … | 37 |
| lower | Invalid no_cfi record | 2 |
| link | libbpf_call_relocation 1 | 1 |
| Pending build | Absent from prior de109 compiler cohort | 4 |
| Pending substitution | Stock loaded, not bound or run | 7 |

| Blocking callee | Roots affected | Form class |
| --- | ---: | --- |
| _raw_spin_lock | 22 | native_kfunc_permission |
| init_user_ns | 15 | missing_extern_variable_btf |
| contig_page_data | 14 | missing_extern_variable_btf |
| page_offset_base | 13 | missing_extern_variable_btf |
| __supported_pte_mask | 9 | missing_extern_variable_btf |

Import rejection: 209 canonical load cases; hubs overlap. Full classes/roots: `results/m2-repin-6506-20261005/projection-p/report/`. Arena compat provides isolation, not verification.
<!-- UNIFIED_ROUND_END -->

Image control (full prior 1,015 roots): unchanged R 779 emitted / seven admitted / 350 BTF-resolution / 421 verifier / one link. Same batch versus c58: compiled/admitted +0/+0; no first-failure change. Raw `results/m2-repin-6506-20261005/r-de109/load/`.

P batch on the same image/roots: 780 emitted / seven admitted / 350 resolve / 422 verifier / one link; compiled/admitted +1/+0. __default_send_IPI_dest_field moved from codegen to KOperation permission rejection; no compiler losses. Raw `p/load/` under the same run directory.

Current projection: 986 compiler roots / 757 emitted / seven admitted / four pending; observed emitted +1, admissions unchanged. Frozen objects use de109 IR/BTF, not fresh matching-image sources. P’s compiler config records its actual snapshot; no isolated committed-rule gain is claimed.

Prior de109 composed image: `guest_boot/exit_before_guest_begin`, QEMU exit 0, no composed markers. Scoped raw `results/m2-repin-6506-20261005/pipeline-failure.json`; R owns native boot diagnosis. Running and its delta remain unmeasured; the unmodified 6506 pin boots successfully.

[R/lane handoff](REPIN.md). Current L1 services confirmed; zero trace loss. Tracing-registration support has no generated import table (`EBPFOS_CUT_TRACING_IMPORTS_INCLUDE` unset), granting no extra imports. Old c58 cohort archived under `cohorts/`.

Next: R rebuilds these 990 roots against this pin and runs all accepted entries together. 40 report tests pass; 0/82 removed generator paths present, none restored/called.
