# Typed parent container reads

| Rule / group | Size | Advanced | Newly admitted | Lost | Differential |
|---|---:|---:|---:|---:|---|
| Closed read-only slices beyond a loaded member record |45|1|1|0|Blocked;0 executed cases|
| Scalar / negative-container first stops (subsets above) |29 /4|0|0|0|No execution claim|

`vma_interval_tree_augment_rotate` recovers its admission. Keep the original typed pointer-field load and stores; only its closed scalar-read consumers use the existing independently verified read ABI. Ordinary in-record reads remain direct. Recognized checked formal tags preserve source layout without supplying trust, extent or lifetime. Unknown roles, escapes, stores and atomic operations remain excluded. Both RCU pointer-store regressions still reject; their loaded values require actual typed storage, not a NULL/bounds promotion.

The final paired KVM check uses90 loads,45 unchanged original source bodies and identical source authority per pair:3 baseline admissions become4.13 host controls pass. Frozen compiler source08559f17c plus only the three retained product hunks uses the borrowed native image recorded in raw identity; no kernel/per-CPU changes.41 inputs match WK085237 exactly;3 are labelled reconstructions and `vma_prepare` uses the exact selected WK105555 input. [Per-function evidence](TYPED-CONTAINER-READS-20261015.csv), [checks/costs](TYPED-CONTAINER-READS-20261015-costs.csv), [counts](TYPED-CONTAINER-READS-20261015-counts.csv).

Cost:0 added checks in original bodies;6 reader guards across4 changed objects,92 extra static BPF slots (17 net guard slots). The recovered VMA body adds12 slots/two reader calls plus a5-slot shared helper with one guard. Runtime cycles are unmeasured.

The generated task-list container differential has0 executed cases. Its original layout import stopped at a recursive forward declaration; a corrected native-BTF layout reaches the intended reader. Source-proved non-NULL then rejects probe-only provenance; retaining its guard leaves terminal KOperations that test-run refuses, while tracing rejects the operation registration. No guard or verifier check was removed for execution credit. The existing broad readonly test fails stale count expectations in both arms; its per-function outlining is unchanged. Failed attempts remain retained.

Raw `results/v-typed-read-slices-20261015/` contains final/proof KVM evidence, failed attempts, differential logs and compressed frozen tools/selected IR. WK full-run acceptance and common in-place execution remain pending. Latest WK113914 changes compiler and image together and reports12 own-body losses; its storage/authority/per-CPU repairs cannot be attributed to this isolated rule.
