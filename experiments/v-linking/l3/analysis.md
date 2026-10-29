# Cgroup component selection

Independent entry links now compose one immutable selection per cgroup. Creating, updating, detaching or closing one owner preserves the other owners. Syscall slots and original operations-table variables with competing owners are refused before publication. The nearest child selection remains a complete view, with global fallback for unspecified entries; fork, exec and membership movement use the existing syscall-boundary selection. Ordinary syscall and method calls gain no new checks.

The shared operations composition routine prepares the merged selection under the existing cgroup lock. Publication and task queueing remain under css_set_lock. Explicit detach leaves the old selection intact on allocation failure. Last close retains independent program and table leases while retrying; cgroup removal clears the selection without allocation. Allocation failure was reviewed, not deterministically injected.

Both real KVM cases pass on the L1 source with the committed verifier instruction-budget, default-F and native-stack updates recorded in config.json, plus the V cgroup changes. The ordinary and reserved-entry cases exercise Native and JIT syscall/table selection, disjoint owners, conflicting owners, expected-version updates, pin/reopen, retained old objects, fork/exec, child inheritance, detach in either order, last close, cgroup removal and concurrent reads during updates. Their checks and reader counts are in results.csv. All modules unload after retirement. Native bodies are staged exceptions; this does not establish verification or whole-image component execution.

`make test` passes. An early module preparation ran before the final kernel; those binaries were discarded and every guest module was relinked against the final image BTF before KVM. Layout migration and generic component preparation remain separate work; this item changes same-layout cgroup selection.

The question was whether independent cgroup links could compose disjoint
syscall and operations selections, survive update/pin/detach and propagate
choices across task lifetime events without adding an ordinary-call check.
This report describes the completed L3 mechanism; L6 subsequently replaced
its separate attachment path with a rule, as described in [L6](../l6/analysis.md).

The setup used the x86-64 KVM image `/workspaces/v-inputs/l3/bzImage`, L1 source
plus the cgroup changes, and the committed integration overlay rooted at
`2dd4ad70a6565483841558485b457c8691b60d96`. The compiler was
Clang/LLVM/LLD 18.1.3 with pahole 1.31. The recorded test is
`runtime/tests/test_cgroup_composition_kvm.py`; reusable inputs live in
`/workspaces/v-inputs/l3`. [Configuration](config.json) and [CSV](results.csv)
retain the historical setup and outcomes. Guest RAM and vCPU counts are not
specified in that configuration and are not inferred here. No new guest was
run to write this report.

| Historical KVM case | Checks | Concurrent reads | Errors | Result |
|---|---:|---:|---:|---|
| Composition | 460 | 26,518,306 | 0 | Pass |
| Reserved entry variant | 460 | 22,585,074 | 0 | Pass |
| Final make test | 1,558 host; 346 compiler | — | — | Pass |

The limits are same-layout syscall and operations selection and source-built
Native fixtures. The reader totals describe these concurrency tests, not a
performance comparison or a universal absence-of-races proof. Allocation
failure was reviewed rather than injected. The early pre-final-image modules
were discarded and relinked against the final image before the accepted
runs. General layout migration, complete Linux owner adoption and whole-image
verification were not established. The conclusion is that the recorded L3
composition/lifetime operations worked in KVM; current selection uses L6.
