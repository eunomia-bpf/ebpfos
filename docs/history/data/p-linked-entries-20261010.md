# p-linked-entries-20261010

Raw: `results/p-linked-entries-20261010/`. Date, storage and raw availability: [inventory](INDEX.md).

The saved compiler base is `dd4a3f15`. Baseline and candidate tables compare recovery of configured assembly definitions from the linked image, including aliases and jumps crossing symbol extents. The candidate restores additional memcpy/memset, page-copy and preemption-thunk definitions; this is host compiler coverage, not new source admission.

The [per-function outcome CSV](p-linked-entries-20261010.outcomes.csv) retains every scoped original Linux load. All recovered functions compile, but each stops at unresolved externs or pointer-prototype setup. Their own bodies remain `not_checked`; no scoped admission gain follows. The generic linked-tail control separately reports matching output pairs, canonical stock loading against the October 6 `2d3e88d9f` image, and execution on its separate diagnostic image. Exact cross-extent tails, recovered integer prototypes and arithmetic wrap paths are bounded fixture observations, not execution of these Linux functions or a whole-image result.

The original CSV retains baseline/candidate inventories, load errors, commands and the differential summary. This analysis read saved outputs and ran no compiler or guest. Faithful recovery of linked code remains useful under today's compiler design; body verification and full Linux behavior remain open.

CSV extracts: [p-linked-entries-20261010.001.csv](p-linked-entries-20261010.001.csv), [p-linked-entries-20261010.outcomes.csv](p-linked-entries-20261010.outcomes.csv).

Reader inspection version: 9.
Table format revision: 2.
