# BusyBox end-to-end measurement

**Canonical cohort:** 1,020 executed functions, 106,873 calls; Linux `6566d5b6e`, LLVM 18.1.3. [Table](canonical-executed.tsv), [inputs](canonical.json): `/workspaces/canonical/20261005-6566d5b6e/` (image, matching IR, full linker map, BTF, config, features, symbols, KOperation IDs).

<!-- UNIFIED_ROUND_BEGIN -->
**End-to-end running: 10/1,016 in the latest completed c58/I round.** The current 1,020-root cohort is unmeasured; the completed result retains its source/runtime cohort.

| First end-to-end stage (completed c58/I round) | Leading failure classes | Functions |
| --- | --- | ---: |
| load | native_kfunc_permission 181; other/interleaved 72; container offsets 57; … | 371 |
| resolve | missing extern variable 276; missing extern function 11; type mismatch 9 | 296 |
| codegen | invalid register/token 33; call argument limit 27; … | 172 |
| open | missing_object_btf 81; bad native relocation 6; missing extern BTF 1 | 88 |
| entry | nonstruct pointer result 26; missing native function BTF 18; … | 65 |
| extract | unavailable_native_import | 11 |
| lower | Invalid no_cfi record | 2 |
| link | libbpf_call_relocation | 1 |

| Blocking callee (completed c58/I round) | Roots affected | Form class |
| --- | ---: | --- |
| __static_call_return | 5 | unavailable_native_import |
| asm_load_gs_index | 3 | unavailable_native_import |
| copy_mc_enhanced_fast_string | 2 | unavailable_native_import |

Round 893822ab/edf8f346: all ten admissions substituted/exercised; 637 compiled calls, zero fallbacks, matching stdout, first divergence -1. Versus R’s same c58 baseline: compiled 743→766 (+23, no losses), admitted/running 10→10 (+0/+0), 44 first outcomes change. Call share/native-import count unmeasured. Permission rejects 181. Full tables: `results/m2-repin-6566-20261005/i-composed/report/`. Arena compat isolates, not verifies.
<!-- UNIFIED_ROUND_END -->

6566 pin: four-vCPU lossless trace, 20,953 matching IR definitions; fault/lease/context/reference services present. No generated tracing-import authority table. Previous 993-root 5ed cohort archived; trace denominators are not gains/losses.

Same 147 d93 objects reload: 13 stock admissions, 49 BTF-resolution, 85 verifier; zero open failures/pending cases. Versus 5ed: compiled +0, raw admissions +1, three first classes change. The extra flush_tlb_one_user admission aliases a stale INVLPG descriptor ID to compiler_barrier: **no semantic or composed gain**. [Observed drift](KOPERATION-ID-DRIFT.md); fresh actual-image descriptor mapping required before composition.

Current-cohort projection: 1,008 compiler rows / 146 emitted / 13 raw admissions; 12 pending build. First stages: extract 825, load 85, resolve 48, codegen 21, entry 15, lower 1; permission rejects four. Hubs: write_ibpb 821 unavailable imports; clocksource_read_inlined/contig_page_data/pcpu_chunk_lists three missing extern variables each. Raw `results/m2-repin-6566-20261005/{current,projection}/report/`; not a fresh matching-source build.

[R/Q/lane handoff](REPIN.md). Exact d93 objects/metadata remain `.build/m2-unified/current-canonical/`; retained only for compatibility, not valid INVLPG execution on this image. No missing-fault BTF failure remains. Large images/IR stay on the PVC; completed own rootfs/link temporaries removed.

45 reporting tests pass. 0/82 deleted Python generators present; none restored/copied/called. Current reporting consumes tables/logs only; code production remains C++/C/upstream Kbuild. R is independently building the frozen 5ed native round; its pending result is not assigned to this pin.

Next: fresh matching-source/native-runtime round with that runtime’s BTF/descriptor IDs; publish its complete composed count and first-stage clusters.
