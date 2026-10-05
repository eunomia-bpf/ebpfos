# BusyBox end-to-end measurement

**Canonical cohort:** 992 executed functions, 107,403 calls; Linux `4a73cdb32`, LLVM 18.1.3. [Table](canonical-executed.tsv), [inputs](canonical.json): `/workspaces/canonical/20261005-4a73cdb32/` (image, linked IR, full linker map, BTF, config, guest features, native symbols and KOperation IDs).

<!-- UNIFIED_ROUND_BEGIN -->
**End-to-end running: not yet measured.** New matching-image trace; no completed compiled BusyBox oracle.

| First end-to-end stage | Leading failure classes | Functions |
| --- | --- | ---: |
| Pending build | New-cohort real-entry build has not completed | 992 |

Arena compat provides isolation, not verification.
<!-- UNIFIED_ROUND_END -->

Pin refresh: one reused private build, two incremental jobs; actual four-vCPU KVM trace has zero overruns/drops and all names join exactly to 20,947 IR definitions. Fault, typed lease and context export/free services are present in BTF. Raw `results/m2-repin-4a73-20261005/`; [lane handoff](REPIN.md).

Previous-cohort R build completed: 779/1,015 emitted; first compiler failures codegen 195, entry 39, lower 2. Admission and execution are unmeasured. Raw `results/m2-repin-4a73-20261005/r-de109/report/`. This is de109 IR, not a matching 4a73 build.

Latest complete compatibility load remains de109: 784 emitted, seven admitted, 362 BTF-resolution, 414 verifier and one link failure. Those exact objects are reloading on 4a73. No cross-cohort compiled or running gain is claimed.

38 reporter tests pass; 0/82 removed Python paths present. No removed generator was invoked/restored; the new Python helper only orchestrates git archive, Kbuild, native links and artifact copies.

Next: finish unchanged-object reloads and report first failures; R rebuilds/binds all accepted functions against this pin for the simultaneous BusyBox oracle. Previous inputs/counts are archived under `cohorts/`.
