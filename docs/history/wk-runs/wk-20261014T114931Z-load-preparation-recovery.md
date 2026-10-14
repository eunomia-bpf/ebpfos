# Whole-image preparation cache recovery

Raw: `results/wk-20261014T114931Z/load-preparation-recovery/`; [key data](wk-20261014T114931Z-load-preparation-recovery.csv).

The full run completed 18,147 original and 528 auxiliary compilations, but its load-preparation join stopped printing after 100 rows while queued workers continued. Real unit 597 reproduces `KeyError: rc`: successful preparation caching reads every gzip payload as a command receipt, including `native-source-graph.json.gz`, which is graph data. This diagnosis is a host reproduction; the parked worker's original traceback was not available.

The repair preserves graph data in the cache payload and checks exits only in command logs. Twenty-three preparation controls pass, including graph round-trip, a nonzero command exit and graph-only refusal. The retained actual unit now saves successfully in the diagnostic. No compiler pass, native boundary, guest image, verifier semantics or limit changes.

Controller 1704889 and its two live children were stopped to avoid exhausting the shared volume. The inventory covers 149 scratch directories occupying 9,443,483,648 allocated bytes: 147 completed preparations have byte-identical compressed retained ELF objects and zero-exit codegen receipts; two preparations were interrupted. The compressed per-preparation table and all command/graph payloads remain. After this analysis and CSV are pushed, rebuildable scratch can be retired and the same run resumed with its frozen tools and completed compilation, reusing saved objects/failures. Retained raw load objects remain until final KVM audit and publication. This checkpoint supplies no own-body admission or closure verdict; no new batch is started.
