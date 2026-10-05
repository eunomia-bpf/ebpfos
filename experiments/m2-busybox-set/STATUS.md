# BusyBox end-to-end measurement

**Canonical cohort:** 1,028 executed functions, 109,254 calls; Linux `d93da09c4`, LLVM 18.1.3. [Table](canonical-executed.tsv), [inputs](canonical.json): `/workspaces/canonical/20261005-d93da09c4/` (image, IR, map, BTF, config, features, symbols, KOperation IDs).

<!-- UNIFIED_ROUND_BEGIN -->
**End-to-end running: not yet measured.** Current real-entry cut loads completed; R’s composed native boot remains unresolved.

| First end-to-end stage | Leading failure classes | Functions |
| --- | --- | ---: |
| extract | unavailable_native_import 815 | 815 |
| load | typed_container_offset 44; other_verifier_or_interleaved 9; … | 83 |
| resolve | missing_extern_variable_btf 44 | 44 |
| codegen | <inline asm>:1:2: error: invalid register/token name 5; register_constraint_output:{rsp} 3; … | 21 |
| entry | native_btf_function_count_0 7; native_argument_count 5; … | 15 |
| open | missing_object_btf 9 | 9 |
| lower | Invalid no_cfi record | 1 |
| Pending build | Absent from prior c58 compiler cohort | 30 |
| Pending substitution | Stock loaded, not bound/run | 10 |

| Blocking callee | Roots affected | Form class |
| --- | ---: | --- |
| write_ibpb | 811 | unavailable_native_import |
| clocksource_read_inlined | 3 | missing_extern_variable_btf |
| contig_page_data | 3 | missing_extern_variable_btf |

Import rejection: four canonical load cases. Hubs overlap; full classes/roots: `results/m2-repin-d93-20261005/r-c58/report/`. Arena compat provides isolation, not verification.
<!-- UNIFIED_ROUND_END -->

Current R cut (full prior 1,016 roots): 150 emitted / ten admitted / 48 BTF-resolution / 83 verifier / nine open failures. 829 roots stop at unavailable imports; write_ibpb blocks 825. This recipe compiles denied imports into its closure; it differs from the prior independent-import recipe.

New-cohort projection: 998 compiler roots / 146 emitted / ten admitted / 30 pending. Objects retain c58 IR/BTF; no fresh matching-image build is claimed. The explicit projection retains 18 outside roots and all missing names in summary.json.

Image control: unchanged full P780 batch has seven admitted / 350 resolve / 422 verifier / one link; compiled/admitted +0/+0 and zero first-failure changes versus 6506. Its current projection is 772 emitted / seven admitted / 24 pending. Raw `results/m2-repin-d93-20261005/p/`.

Prior de109 native image exits before /init (QEMU exit 0); scoped raw `results/m2-repin-d93-20261005/pipeline-failure.json`. R owns native boot diagnosis; d93’s unmodified pin boots successfully.

[R/lane handoff](REPIN.md). Current fault/lease services confirmed; zero trace loss. No generated tracing-import table is embedded, granting no extra permissions. Previous 990-function cohort archived.

Next: R builds these 1,028 roots against this pin and composes all accepted entries; running/delta remain unmeasured. Reporter fixes nine completed OPEN_FAIL cases previously left pending; admission/running unchanged. 42 tests pass; 0/82 removed generators present/called.
