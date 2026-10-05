# BusyBox end-to-end measurement

**Canonical cohort:** 997 executed functions, 108,117 calls; Linux `4bce8dbbb`, LLVM 18.1.3. [Table](canonical-executed.tsv), [inputs](canonical.json): `/workspaces/canonical/20261005-4bce8dbbb/` (image, matching IR, full linker map, BTF, config, features, symbols, KOperation IDs).

<!-- UNIFIED_ROUND_BEGIN -->
**End-to-end running: 11/993 in the latest completed 5ed native round.** The current 4bce cohort is unmeasured; the completed result retains its source/runtime cohort.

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

Latest completed observations move 766/10/10 (c58/I compiled/admitted/running) to 730/12/11 (5ed/R). Different source cohort/runtime/compiler recipe: no paired compiler or running gain is inferred. The 4bce pin has no composed delta yet.

4bce pin: four-vCPU lossless trace, 20,953 matching IR definitions; fault/lease/context/reference services present. No generated tracing-import authority table. Previous 1,020-root a306 cohort archived. The publisher now retains trace.txt on the PVC after result compression.

Same 730 5ed objects reload: 12 stock admissions, 308 BTF-resolution (296 variables, 12 type mismatches), 409 verifier; zero open failures/pending cases. Versus the native 5ed runtime: compiled +0, admissions +0, 30 first outcomes change, composed unmeasured. Native permission rejects 210; KOperation permission 19. No missing-fault-service failure. This is a cross-image compatibility control; no semantic gain or source-typing change is inferred.

Current-cohort projection: 989 compiler rows / 728 emitted / 12 admissions; eight pending build. First stages: load 408, resolve 307, codegen 141, entry 63, link 45, extract 11, lower 2; permission rejects 209. Load hubs: _raw_spin_lock 22 permission; init_user_ns 15, contig_page_data 13, page_offset_base 13, __supported_pte_mask nine variable BTF. Raw `results/m2-repin-4bce-20261005/{current,projection}/report/`; not a fresh matching-source build.

[R/Q/lane handoff](REPIN.md). Compile against actual runtime BTF/descriptor IDs; retained d93 objects are compatibility controls only. No missing-fault BTF failure remains. Raw current evidence `results/m2-repin-4bce-20261005/`; 48 reporting tests pass. Large images/IR stay on PVC; completed own rootfs/link temporaries removed. 0/82 deleted Python generators present; none restored/copied/called.

Next: 12cafedb2 pin with I 3be0319b global-variable BTF is building; matching-source native rounds remain pending. Workload faults are excluded from running.
