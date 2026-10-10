# px1-drain-nested-admission-20261010a

Recorded from `results/px1-drain-nested-admission-20261010a/`. Storage, age and raw availability are in the [inventory](INDEX.md).

This native KVM fixture closes admission while an old-generation root is active and waits for that root to drain before publishing generation 2. The root needs either a direct nested call or a delegated child thread to finish. Three policies close all calls, admit same-task descendants, or admit descendants carrying an explicit generation permit. An unrelated late entrant remains closed until publication/reopening. The four-vCPU guest is diagnostic Linux `b809cfaaf37b-dirty` #63, built with GCC 13.3.0. All code remains resident; no BPF load or code retirement occurs.

The [case CSV](px1-drain-nested-admission-20261010a.cases.csv) retains policy/path, observed waiters and active roots, diagnostic rescue, generations, publication state, cleanup and elapsed intervals. Closing every call leaves the root waiting on a nested call while the manager waits for that root to drain. Same-task allowance resolves the direct call but still blocks delegated descendants. An explicit old-generation permit admits either path while unrelated entry stays blocked. Blocked cases are observed for the imposed interval, then a deliberate rescue permits only the old descendant; they do not complete unaided.

Every saved case ultimately publishes only after active count reaches zero, returns the nested call in generation 1 and the unrelated late call in generation 2, cleans up its wait queue and reports zero errors. The module's pass includes expected stalls followed by rescue; it does not establish that every policy progresses. The guest reports zero exit. Timings include gates and imposed observation sleeps and are not general switch latency.

Current assessment: a drain protocol must account for work required by existing entrants, including delegated descendants, while refusing unrelated new work. The explicit permit is fixture machinery, not an implemented compiled runtime or automatic Linux descendant analysis. No universal liveness proof, interrupt path, layout migration, verifier result or whole-kernel replacement follows. This data review ran no compiler or guest.

Earlier observation extracts: [px1-drain-nested-admission-20261010a.001.csv](px1-drain-nested-admission-20261010a.001.csv).

Reader inspection version: 9. Table format revision: 2. Key-data format revision: 2.
