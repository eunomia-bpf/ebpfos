# Fold thirteen checked workstream arrivals into the single headline

Raw readback: `results/wk-open-image-20261018T152115Z/linked-arrivals-20261018T1754Z.json.gz`. Against pushed WK baseline `2235a1569`, the checked [named union](../../../../experiments/wk-whole-kernel/linked-coverage/analysis.md) grows **3,447→3,460** linked functions, with the historical compiled-entry witness lower bound **261→263**. [Every added original and source run](functions.csv) is retained.

Eleven arrivals come from RT's `results/rt-percpu-context-20261018-01`; kernel_fpu_end and fpu__init_cpu_xstate have actual compiled observations, while the other nine retain linking-only evidence. U's `results/u-array-access-20261018` supplies msr_event_init and x86_has_pat_wp, both linking-only. The existing common ledger readers validate each source cohort's actual entry/restoration receipts; this extraction starts zero additional guests and makes no new execution or cost claim. Different scoped images/recipes are retained separately, not called one jointly resident kernel.

The separate emitted-closure audit adds no live links itself. Its46 unlinked offers remain explicit entry refusals. Current source admissions, compiled closures and the native-entry link union remain distinct measurements.
