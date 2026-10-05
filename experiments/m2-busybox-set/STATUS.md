# BusyBox end-to-end measurement

**Canonical cohort:** 1,020 executed functions, 108,363 calls; Linux `a306306fe`, LLVM 18.1.3. [Table](canonical-executed.tsv), [inputs](canonical.json): `/workspaces/canonical/20261005-a306306fe/` (image, matching IR, full linker map, BTF, config, features, symbols, KOperation IDs).

<!-- UNIFIED_ROUND_BEGIN -->
**End-to-end running: 11/993 in the latest completed 5ed native round.** The current a306 cohort is unmeasured; the completed result retains its source/runtime cohort.

| First end-to-end stage (completed 5ed round) | Leading failure classes | Functions |
| --- | --- | ---: |
| load | native_kfunc_permission 216; other/interleaved 85; container offsets 46; … | 409 |
| resolve | missing extern variable 297; extern type mismatch 11 | 308 |
| codegen | call argument limit 38; invalid register/token 30; memcpy builtin 14; … | 141 |
| entry | nonstruct pointer result 26; missing native function BTF 18; … | 65 |
| link | missing native indirect addresses 44; libbpf call relocation 1 | 45 |
| extract | unavailable_native_import | 11 |
| lower | Invalid no_cfi record | 2 |
| workload | sigaction_compat_abi native fallback | 1 |

| Blocking callee (completed 5ed round) | Roots affected | Form class |
| --- | ---: | --- |
| __static_call_return | 5 | unavailable_native_import |
| asm_load_gs_index | 3 | unavailable_native_import |
| copy_mc_enhanced_fast_string | 2 | unavailable_native_import |

R’s C++ 82dea67e round: 730 emitted, 12 admitted/substituted/exercised, 11 without fallback. 1,241 compiled calls, 17 fallbacks (sigaction_compat_abi excluded), stdout matches, first divergence -1. Call share/native-import count unmeasured. Permission rejects 216. Full tables: `results/m2-repin-a306-20261005/r-5ed-composed/report/`. Arena compat isolates, not verifies.
<!-- UNIFIED_ROUND_END -->

Latest completed observations move 766/10/10 (c58/I compiled/admitted/running) to 730/12/11 (5ed/R). Different source cohort/runtime/compiler recipe: no paired compiler or running gain is inferred. The a306 pin has no composed delta yet.

a306 pin: four-vCPU lossless trace, 20,953 matching IR definitions; fault/lease/context/reference services present. No generated tracing-import authority table. Previous 1,020-root 6566 cohort archived; equal set sizes do not establish equal inputs.

Same 147 d93 objects reload: 12 stock admissions, 49 BTF-resolution, 86 verifier; zero open failures/pending cases. Versus 6566: compiled +0, raw admissions -1, one first class changes. flush_tlb_one_user no longer admits; stale INVLPG ID 29797 now names cmp_mask. [Observed drift](KOPERATION-ID-DRIFT.md); no semantic loss/gain or source-typing change is inferred from this cross-image load.

Current-cohort projection: 1,004 compiler rows / 146 emitted / 12 admissions; 16 pending build. First stages: extract 823, load 86, resolve 48, codegen 20, entry 14, lower 1; permission rejects four. Hubs: write_ibpb 819 unavailable imports; clocksource_read_inlined/contig_page_data/pcpu_chunk_lists three missing extern variables each. Raw `results/m2-repin-a306-20261005/{current,projection}/report/`; not a fresh matching-source build.

[R/Q/lane handoff](REPIN.md). Compile against actual runtime BTF/descriptor IDs; retained d93 objects are compatibility controls only. No missing-fault BTF failure remains. Raw evidence archived as `results/m2-repin-a306-20261005.tar.gz`; 46 reporting tests pass. Large images/IR stay on PVC; completed own rootfs/link temporaries removed. 0/82 deleted Python generators present; none restored/copied/called.

Next: matching-source a306 native round; continue full-set measurement after compiler/runtime landings, with first workload faults excluded from running.
