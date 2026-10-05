# BusyBox end-to-end measurement

**Canonical cohort:** 1,028 executed functions, 109,254 calls; Linux `d93da09c4`, LLVM 18.1.3. [Table](canonical-executed.tsv), [inputs](canonical.json): `/workspaces/canonical/20261005-d93da09c4/` (image, IR, map, BTF, config, features, symbols, KOperation IDs).

<!-- UNIFIED_ROUND_BEGIN -->
**End-to-end running: not yet measured.** Fresh matching-source real entries loaded; no completed composed native oracle.

| First end-to-end stage | Leading failure classes | Functions |
| --- | --- | ---: |
| extract | unavailable_native_import 844 | 844 |
| load | typed_container_offset 35; other_verifier_or_interleaved 19; … | 86 |
| resolve | missing_extern_variable_btf 49 | 49 |
| codegen | <inline asm>:1:2: error: invalid register/token name 5; register_constraint_output:{rsp} 3; … | 21 |
| entry | native_btf_function_count_0 7; native_argument_count 5; … | 15 |
| lower | Invalid no_cfi record | 1 |
| Pending substitution | Stock loaded, not bound/run | 12 |

| Blocking callee | Roots affected | Form class |
| --- | ---: | --- |
| write_ibpb | 840 | unavailable_native_import |
| clocksource_read_inlined | 3 | missing_extern_variable_btf |
| contig_page_data | 3 | missing_extern_variable_btf |

Import rejection: four load cases. Full class/root/hub tables: `results/m2-fresh-d93-bf607-20261005/report/`. Arena compat provides isolation, not verification.
<!-- UNIFIED_ROUND_END -->

Fresh full cohort at C++ source bf607796: 147 emitted / 12 admitted / 49 BTF-resolution / 86 verifier rejections; zero open failures, no pending build/load rows. Same d93 image; raw `results/m2-fresh-d93-bf607-20261005/{compiler,load,report}/`.

Versus prior c58-source projection on these 1,028 names: observed emitted 146→147, admissions 10→12. On the 998 previously measured roots, emitted stays 146; no compiler loss. The newly measured i8042_wait_write emits but rejects. 30 pending compiler roots are now measured; 21 known first classes change. Different source/compiler inputs preclude an isolated-rule gain claim.

New admissions: __x64_sys_rseq (configured -ENOSYS body), sigaction_compat_abi (empty body); no recovered field access or composed execution is claimed. All nine missing-object-BTF opens advance to resolution/verifier failures.

R’s prior composed native image exits before /init; scoped evidence remains in report/summary.json. Running/call share and their deltas stay unmeasured. The unmodified d93 pin boots and contains fault/lease services; no generated tracing-import authority table is embedded.

[R/lane handoff](REPIN.md). Matching objects and effective compiler recipe are retained under `.build/m2-unified/current-canonical/` and raw compiler-config.json. Reporter --canonical-manifest uses the frozen cohort even if the published pin changes; 43 tests pass, 0/82 removed generators present/called.

Next: R composes this completed real-entry batch. Kernel 5ed9fab6 landed during this frozen round and is outside the d93 pin; refresh it in the next serialized round.
