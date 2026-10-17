# Native RCU descendant control stopped at a Linux macro collision

Recorded from `results/px1-exit-rcu-descendants-20261010a/`. This attempt built the native exit-file/RCU module for the existing Linux #63 headers, but its private helper named barrier(void) collided with Linux compiler.h's barrier() macro. Native Kbuild exited unsuccessfully; no guest ran. The [failure extract](px1-exit-rcu-descendants-20261010a.native-results.csv) retains stage, exit, source cause and original compiler diagnostics. The first source and runner traceback remain compressed raw.

The [producer assessment](../../../experiments/proto/archive/runtime/exit-rcu-descendants/analysis.md) and [existing header-macro lesson](../../lessons/linux-current-macro-is-not-a-local-variable.md) record the repair: rename the helper and its callers to drain_barrier without undefining or modifying the kernel macro. [Run B](px1-exit-rcu-descendants-20261010b.md) separately records actual KVM success. Current assessment: this is a preprocessing/build failure, not a callback, RCU or verifier execution failure, and the later success does not replace it.

Storage, date and raw status are in the [index](INDEX.md). Raw retirement follows publication of the analysis and all extracts, subject to age and active-use limits. No compiler or guest ran for this data review.

Reader inspection version: 11. Table format revision: 2. Key-data format revision: 2.
