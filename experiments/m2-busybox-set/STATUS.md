# BusyBox end-to-end measurement

**Canonical cohort:** 993 executed functions, 106,551 calls; Linux `5ed9fab6c`, LLVM 18.1.3. [Table](canonical-executed.tsv), [inputs](canonical.json): `/workspaces/canonical/20261005-5ed9fab6c/` (image, matching IR, full linker map, BTF, config, features, symbols, KOperation IDs).

<!-- UNIFIED_ROUND_BEGIN -->
**End-to-end running: not yet measured.** Existing real-entry objects reloaded; no completed composed native oracle.

| First end-to-end stage | Leading failure classes | Functions |
| --- | --- | ---: |
| extract | unavailable_native_import 808 | 808 |
| load | typed_container_offset 34; other_verifier_or_interleaved 19; … | 83 |
| resolve | missing_extern_variable_btf 47 | 47 |
| codegen | invalid register/token name 5; register_constraint_output:{rsp} 3; … | 21 |
| entry | native_btf_function_count_0 7; native_argument_count 5; … | 15 |
| lower | instcombine did not reach fixpoint | 1 |
| Pending build | New trace roots without compiler outcomes | 6 |
| Pending substitution | Stock loaded, not bound/run | 12 |

| Blocking callee | Roots affected | Form class |
| --- | ---: | --- |
| write_ibpb | 804 | unavailable_native_import |
| clocksource_read_inlined | 3 | missing_extern_variable_btf |
| contig_page_data | 3 | missing_extern_variable_btf |

Import rejection: four load cases. Full classes/roots/hubs: `results/m2-repin-5ed-20261005/projection/report/`. Arena compat provides isolation, not verification.
<!-- UNIFIED_ROUND_END -->

Round `33cb32e2`: unchanged d93-source batch, 147 emitted / 12 admitted / 49 BTF-resolution / 86 verifier; zero open failures or pending load cases. Versus the identical objects on d93: compiled +0, admitted +0, zero first-class changes. Running and its delta remain unmeasured.

Canonical projection: 987 prior compiler rows / 142 emitted / 12 admitted; 41 producer roots outside the new trace, six missing. This is compatibility evidence, not a fresh matching-IR build. Previous 1,028-root d93 results stay in cohorts/1028-d93da09c4/; trace denominators are not compiler gains/losses.

Four-vCPU KVM boot/trace has zero loss: 20,951 matching IR definitions, fault/lease/context/reference services confirmed. Minimal image embeds no generated tracing-import authority table. Raw `results/m2-repin-5ed-20261005/`.

[R/lane handoff](REPIN.md). Exact objects/metadata remain `.build/m2-unified/current-canonical/`; C++ bf607796 source recipe is retained. 0/82 deleted generators present; none restored/copied/called. R’s previous native-image boot failure stays separately scoped, not attributed to this booted pin.

Next: fresh matching-source build of these 993 roots, then R composes every accepted real entry on its matching instrumented runtime; end-to-end running/call share remain unmeasured.
