# BusyBox end-to-end measurement

**Canonical cohort:** 993 executed functions, 106,551 calls; Linux `5ed9fab6c`, LLVM 18.1.3. [Table](canonical-executed.tsv), [inputs](canonical.json): `/workspaces/canonical/20261005-5ed9fab6c/` (image, matching IR, full linker map, BTF, config, features, symbols, KOperation IDs).

<!-- UNIFIED_ROUND_BEGIN -->
**End-to-end running: 10/1,016 in the latest completed c58 round.** The current 993-root cohort is unmeasured; this historical result is not relabelled as its baseline.

| First end-to-end stage (completed c58 round) | Leading failure classes | Functions |
| --- | --- | ---: |
| load | native_kfunc_permission 181; other/interleaved 72; container offsets 57; … | 371 |
| resolve | missing_extern_variable_btf 268; extern type mismatch 8 | 276 |
| codegen | invalid register/token 32; call argument limit 26; … | 151 |
| open | missing_object_btf 79; bad native relocation 6 | 85 |
| entry | nonstruct pointer result 26; missing native function BTF 18; … | 65 |
| link | missing native indirect target address | 45 |
| extract | unavailable_native_import | 11 |
| lower | Invalid no_cfi record | 2 |

| Blocking callee (completed c58 round) | Roots affected | Form class |
| --- | ---: | --- |
| __static_call_return | 5 | unavailable_native_import |
| asm_load_gs_index | 3 | unavailable_native_import |
| copy_mc_enhanced_fast_string | 2 | unavailable_native_import |

Round 2182814c: all ten admissions substituted/exercised; 977 compiled calls, zero fallbacks, matching stdout, first divergence -1. Counter window includes control/background calls; total executed-call share and native-import count are unmeasured. Import permission rejections: 181. Full roots/classes/hubs: `results/m2-repin-5ed-20261005/prior-c58-composed/report/`. Arena compat isolates, not verifies.
<!-- UNIFIED_ROUND_END -->

Current pin: four-vCPU lossless BusyBox trace, 20,951 matching IR definitions, fault/lease/context/reference services confirmed. No generated tracing-import authority table. Previous d93 1,028-root cohort archived; changed denominators are not gains/losses.

5ed same-object reload: 147 emitted / 12 admitted / 49 BTF-resolution / 86 verifier; zero open failures or pending loads. Versus d93, compiled/admitted +0/+0; zero first-class changes. Current composed delta unmeasured. Raw `results/m2-repin-5ed-20261005/current/{load,report}/`.

993-root projection: 987 compiler rows / 142 emitted / 12 admitted; six pending build. First stages: extract 808, load 83, resolve 47, codegen 21, entry 15, lower 1; permission rejects four. Hubs: write_ibpb 804 unavailable imports; clocksource_read_inlined/contig_page_data/pcpu_chunk_lists three missing extern variables each. Full tables: raw projection/report/; not a fresh matching-source build.

[R/lane handoff](REPIN.md). Exact d93 objects/metadata remain `.build/m2-unified/current-canonical/`. The c58 native oracle uses a separate instrumented runtime with matching BTF/IDs; its 743 compiler emissions differ from this 147-object source/cut recipe. No paired compiler or composed gain is inferred.

Reporting now keeps a missing call denominator unknown and retains composed import-rejection counts; 44 tests pass. 0/82 removed Python generators present; none restored/copied/called. R's old native boot blocker is historical, superseded by the completed c58 oracle.

Next: fresh matching-source 993-root native round; kernel 6566d5b6 landed after the frozen 5ed build and needs its own serialized refresh.
