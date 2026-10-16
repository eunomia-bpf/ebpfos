# Ordinary memory policy with the current full-source body

The agent's existing proposal changes `is_mergeable_anon_vma` in ordinary
`mm/vma.c`, which has no scheduler-style extension hook. It conservatively
defers a populated shared-anon_vma merge when mm_users is one, map_count is
below 128, and more than 16 mapping slots remain. The original and revised
complete-source bodies are admitted and selected through Linux's own callers
in four new KVM guests. No hand-written replacement predicate is substituted
for the compiler output.

In two ordinary copies, 200,000 mprotect-pair loops fall from
2,167.440 to 892.635 ns and from 2,260.078 to 919.158 ns per pair:
58.8–59.3% less time. Data and fork/COW checks pass. The observed
copies have separate timing rows; they do not supply this ordinary benefit.
[All memory rows](current-state-memory.csv), [per-copy benefit](current-state-benefit.csv).
The changed predicate's matched shared-state span is actually larger than
the original's: the benefit comes from avoided downstream merging, not a
faster predicate. [Per-call limits](../overhead/current-state-analysis.md).

These loop timings exclude allocation, teardown and fork follow-ups; complete
command rows retain those costs. They do not supersede EV17's protected-record
allocation-lifetime results or its native changed-policy oracle. Each fixed
job starts after version selection; existing EV16 retained-process continuity
is separate. This run is a focused replication of the existing proposal,
not a new agent edit or a broad application result.

Deferring merges retains extra VMAs. The mm_users snapshot is not a lifetime
or ownership proof, and the earlier fragmentation/ENOMEM case after code
rollback remains. No automatic inverse for memory state is established.

Raw: `results/ev-eval-20261016-18/`. Eight serial KVM guests use the same retained Linux 7.1.8 #6 image, four vCPUs/2 GiB and actual TSC readbacks. Clang/LLD18.1.3 builds the kernel code; GCC13.3.0 builds the C workload. The inherited 2,048-subprogram cap (upstream 256) and million-instruction limit are unchanged. This is partial native Linux with one compiled memory entry, not a whole eBPF kernel. No verifier semantics, budget, JIT or write authority changes.
