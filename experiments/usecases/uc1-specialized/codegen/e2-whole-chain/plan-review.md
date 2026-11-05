# Independent E2 plan review

Fresh read-only reviewer e2_whole_chain_plan admits compiler/admission preflight. The generic field substitution/private-chain mechanism fits E2, preserves ABI/effects and adds no refusal or runtime guard. Extending version-object is appropriate. Production growth is modest; the selected/peer and volatile fixture is not excessive boilerplate.

Two repairs are required before timing, not before compiler/admission preflight:

- A dynamic SQLite loader inside the selected scope can issue pread64 on non-tmpfs libraries. Use an upstream static SQLite executable on both baselines, or select only after startup; account for every post-publication publisher and worker pread.
- Freeze exact SQLite/worker commands, database/query distribution, cache settings and correctness oracles. Inspect the final emitted chain: ASSUMED_FIELD on standalone vfs_read does not establish that executed pread uses the changed body. Earlier inlining or native import cuts can bypass it.

The implementation plan now requires static SQLite for the scoped run. Executable workload details remain unfinished and no E2 timing may be claimed from the compiler-development probes. Matched E4 O2 source, stock baseline, generic-BPF control, five pairs, actual admission tiers and restoration before changing assumptions remain the intended comparison. Old Os/GUESS inputs and host fixtures are development evidence only.

No gain or a reversal is valid evidence. No new runtime/compiler/verifier check is requested by this review.
