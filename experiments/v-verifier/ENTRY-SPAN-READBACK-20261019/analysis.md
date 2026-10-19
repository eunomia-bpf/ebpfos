| Rule / group | Functions newly admitted | Differential test |
|---|---|---|
| Preserve source field declarations through checked address identities; 32 regression roots | Advanced 2, admitted 1, lost 0; recovers rcu_softirq_qs. New linked names: 0 | 139 compiled RCU calls; 192 procfs readbacks match separate native KVM |
| Recheck all 9 saved bounded-step entry refusals | Bodies remain admitted: 9/9; new links: 0 | No target execution; ordinary native/compiled workload matches |

Raw: `results/v-entry-steps-20261019/`. [Every root](functions.csv), [counts](summary.csv), [writer coordinates](writer-delta.csv), [runtime](identity/live/readback.csv). Matched compiler builds admit 2→3 complete loads; all 28 compiled ELFs and 32 input hashes match. kthread_use_mm advances to a trust refusal; the analysis also withdraws one unused prior declaration. Following the empty tied-register asm restores source write coordinates without creating pointer, extent, trust or lifetime facts. Added runtime checks: 0; BPF slots: 0; cycles unmeasured. The shared NULL predicate produces identical IR on all 28 bodies.

RT switches 2→0→2→0, checks 10 entry-byte states and restores both. The pipe-buffer control has 0 counted calls; individual RCU-state equivalence remains unmeasured. The frozen linked union stays at 3,672, scheduler 297/827. WK's next full-image rule readback is pending.

[Entry outcomes](entries/outcomes.csv): the parser receives a one-byte bool pointer but its source writer needs 4 bytes; eight bitmap entries lack sites in this image. A NULL check cannot establish those spans.

The shared source runner now keeps a selected plugin symlink's toolkit location for sibling frontends. Its old packaging control fails; 26 runner tests pass. Field controls: 44; exact-identity controls: 10; the existing NULL/refusal suite passes. [Tool identities](identities.csv), [dependencies](compiler-dependencies.csv), [retained setup stops](preparation-stops.csv). No per-CPU lowering, verifier semantics, budget or KOperation changes.

After ed64f0248 was pushed, retired the completed owned build/raw roots; [counts](retirement.csv). No canonical file or active input removed.
