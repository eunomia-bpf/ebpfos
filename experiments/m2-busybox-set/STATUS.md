# BusyBox end-to-end measurement

**Canonical cohort:** 1,015 executed functions, 106,990 calls; Linux `de109b8a1`, LLVM 18.1.3. [Table](canonical-executed.tsv), [inputs](canonical.json): `/workspaces/canonical/20261005-de109b8a1/` (image, linked IR, linker map, BTF, config, guest features and KOperation IDs).

Fresh matching-image unified build is in progress: snapshot 177/1,015 final compiler outcomes, 117 emitted. This partial result establishes no admission or running count. [R and lane handoff](REPIN.md).

<!-- UNIFIED_ROUND_BEGIN -->
**End-to-end running: not yet measured.** Compiler checkpoint only.

| First end-to-end stage | Leading failure classes | Functions |
| --- | --- | ---: |
| codegen | <inline asm>:1:2: error: invalid register/token name (8); call_argument_limit (7); native_entry_stack_arguments (7); … | 48 |
| entry | native_btf_function_count_0 (6); native_argument_count (4); native_parameter_type (1) | 11 |
| lower | opt: /workspaces/repository/.build/r-de109-route/unified/units/units/11160.bc: error: Invalid no_cfi record (Producer: 'LLVM18.1.3' Reader: 'LLVM 18.1.3') (1) | 1 |
| Pending build | No compiler outcome yet | 838 |
| Pending guest | Compiler candidate; no guest outcome | 117 |

Compiler checkpoint `b4dfa9495a67`; raw `results/m2-measurement-handoff-20261005/fresh-build`. No completed KVM BusyBox oracle. Admission and execution are unmeasured.

Python restoration snapshot: 0/82 deleted paths present. Presence does not establish product use; raw `results/m2-measurement-handoff-20261005/fresh-build/python/restored.tsv`.
Full classes and per-function outcomes: `results/m2-measurement-handoff-20261005/fresh-build/summary.json`, `results/m2-measurement-handoff-20261005/fresh-build/end-to-end.tsv`.
Arena compat provides isolation, not verification.
<!-- UNIFIED_ROUND_END -->

Latest complete KVM result remains the previous-IR compatibility reload: 784 emitted, seven admitted, 362 BTF-resolution failures, 414 verifier rejections and one link failure; six admissions are in the new trace. Raw `results/m2-repin-de109-20261005/reload/`. Today's reporter change moves emitted/admitted 784 → 784 / 7 → 7; running and its delta stay unmeasured.

Input repair: the matching C++ symbol inventory is now persisted as `native-symbols.tsv` and selected by canonical.json. The prior raw nm list aborts the C++ splitter at ambiguous `_XFER`; the corrected table parses all 20,943 definitions. Image, IR, cohort and admissions are unchanged. Raw `results/m2-measurement-handoff-20261005/`; 38 reporter tests pass.

Next: report R's completed new-cohort build, then its simultaneous load/binding/BusyBox result. Old 1,031-function counts and inputs remain under `cohorts/1031-f696333e3/`; no cross-cohort gain is claimed.
