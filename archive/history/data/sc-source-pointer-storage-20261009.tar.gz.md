# Source-pointer storage: deferred historical candidate

Raw: `results/sc-source-pointer-storage-20261009.tar.gz`. CSV: [sc-source-pointer-storage-20261009.tar.gz.001.csv](sc-source-pointer-storage-20261009.tar.gz.001.csv), [sc-source-pointer-storage-20261009.tar.gz.002.csv](sc-source-pointer-storage-20261009.tar.gz.002.csv), [sc-source-pointer-storage-20261009.tar.gz.003.csv](sc-source-pointer-storage-20261009.tar.gz.003.csv), [sc-source-pointer-storage-20261009.tar.gz.004.csv](sc-source-pointer-storage-20261009.tar.gz.004.csv), [sc-source-pointer-storage-20261009.tar.gz.005.csv](sc-source-pointer-storage-20261009.tar.gz.005.csv), [sc-source-pointer-storage-20261009.tar.gz.inspection.csv](sc-source-pointer-storage-20261009.tar.gz.inspection.csv). Existing extracts preserve selected commands, compiler/assembly identities, table fields and diagnostics; the inspection extract retains complete saved decisions, source-site changes, failed coverage checks and the previous analysis's technical content.

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Retained source pointer declarations for storage analysis | None credited; candidate deferred, product C++ unchanged | Not executed; saved host compiler controls only |

## Current result and open problems

The candidate resolves reported writes in `trace_pid_list_clear` and `trace_pid_list_set`, but no leading APIC/clocksource target set or field closes. Fewer unattributed writes do not settle the largest allocation/scheduler barriers. Both compiler suites and canonical LLVM verification pass, while scoped-effect coverage and binding-writer retention comparisons fail. The lost `acpi_ns_root_initialize` scoped sites reappear as global unknowns; their binding writer losses remain recorded. These failures were not discarded or repaired by this review.

Before/after commands retain their actual frozen compiler inputs (`5865b17e` baseline, `4e3a2f29` candidate). Canonical linked IR/BTF identities are recorded separately from the older P assembly ELF: those images differ. No stock admission or native/BPF execution is attributed to this host measurement. Saved WK review identifies its contemporary completed run and pending stock check; it is not today's full-run verdict.

Only selected key observations from large reports/artifacts are retained, rather than their complete report ordering, IR or objects. The containing native object and overlays must remain valid on every incoming path; known child-node extents alone do not cover the accesses. No compiler, verifier, whole-image batch or guest ran in this review, and no canonical IR/BTF/image was copied. Boot and BusyBox remain unmeasured here.

## Retention

Raw was removed by another workstream after this analysis and every linked extract were pushed at `2dc4c43eb`; the published retirement/index record is `69cc5e02d`. M2 found the raw already absent and did not delete it again. Historical paths identify saved inputs; no rerun is claimed.
