# One function-table owner for independently compiled components

Process function tables now cross C compilation units and module lifetimes.
The runtime producer and a separate consumer use one kernel-owned file type,
so an old prepared table remains usable after both modules unload and reload.
The existing table-type check stays intact: unrelated files still cannot be
interpreted as typed function tables. Kernel91f2d2c9b moves creation, lookup,
release and complete-before-publish preparation into `function_views.c`;
`function_views.h` exposes the common API and unchanged layouts. RT's ABI,
independent-global verification and pure-context checks are unchanged.

Raw: `results/pp-common-views-20261016-01/` through `-05/`.
[Attempts](../../archive/experiments/pp-process-versions/common-data/attempts.csv), [integration](../../archive/experiments/pp-process-versions/common-data/integration.csv),
[reload controls](../../archive/experiments/pp-process-versions/common-data/boundaries.csv),
[process phases](../../archive/experiments/pp-process-versions/common-data/phases.csv) and
[sharing](../../archive/experiments/pp-process-versions/common-data/sharing.csv). Reproduce the final pair with `run.py
--process-views --separate-consumer --shared-objects --ownership
--reuse-objects results/pp-process-versions-20261016-13 --work SMALL_BUILD
--out NEW_RAW`; extract with `common_report.py --run NEW_RAW --out EXTRACTS`.

The original header contained a static `file_operations` instance. A second
consumer module therefore instantiated another file type. The original
compiled KVM attempt prepares both policies but stops at its first callback
measurement with controller status16. The type comparison in the separate
consumer rejects the producer's table. The raw run retains the original
header, both modules, verifier logs and empty measurement table. Three other
attempts stop on host diagnostic build errors: a missing exported-helper
prototype, indentation rejected by Werror, and a name conflicting with stdio.
They receive no execution credit.

The final run loads three independent modules: the common implementation,
the diagnostic producer/object owner, and the separate lookup consumer.
Both separate native and compiled four-CPU KVM guests pass370 independent
process evolution/rollback checks and260 shared-object checks. Two BusyBox
groups select opposite policies; received objects retain their creator's
policy and page writes agree across views. Eight compiled cold refusals and
all four previous ownership/error cases pass again. All three modules remove
normally ([outcomes](../../archive/experiments/pp-process-versions/common-data/outcomes.csv),
[ownership](../../archive/experiments/pp-process-versions/common-data/ownership.csv),
[shared code lifetime](../../archive/experiments/pp-process-versions/common-data/shared-lifetime.csv)).

For each compiled policy, a fresh program and table close every program and
device handle, leaving the selected table descriptor. Producer and consumer
modules then physically unload. Removing the common owner refuses with
EWOULDBLOCK: the table alone pins it. The stock BPF registry still finds its
program. After both modules reload, a fresh device mapping uses the old table,
Linux's actual splitter reaches the correct policy, and all12,288 bytes
match. Closing the mapping and table retires that program. Both versions pass
all seven controls. Native oracle callbacks live in the common owner too, so
native diagnostic tables cannot outlive their callback's module.

The unchanged callback loop has compiled median9.248ns/call for each version,
versus9.111ns native ([costs](../../archive/experiments/pp-process-versions/common-data/costs.csv)). Both use1,024 windows
of1,024 calls, with lookup outside the bracket. Large windows remain: the
largest compiled allow window averages3,251.71ns/call. These are batch
averages for one resident copy, not single-call tails or a causal comparison
with preceding runs. Ordinary split-policy calls still use the existing
bound operations slot; moving cold APIs out of line adds no version lookup
there. [Full operation costs](../../archive/experiments/pp-process-versions/common-data/operation-costs.csv) and all
[individual syscall samples](../../archive/experiments/pp-process-versions/common-data/operations.csv) remain available.

The retained Linux7.1.8 #63 GCC13.3 image and matching b809 headers are
unchanged. The exact new kernel C implementation executes through a test
carrier module; metadata readers are adapted only during cold preparation.
The same implementation also compiles without MODULE or those adapters
([host-only result](../../archive/experiments/pp-process-versions/common-data/builtin.csv)). A rebuilt image containing it
as built-in code has not been executed. Original source objects are freshly
stock-verified and their load roots remain unattached; no verifier rule,
budget, JIT, code cache or whole-image batch changes. This repairs the common
kernel API boundary. Publication from RT's compiled manager and routing
arbitrary direct kernel calls still need integration; the executed memory
policy continues to cover diagnostic memory objects.

After evidence commit983cbc53c is pushed, retire the completed build tree: 210100224 allocated bytes ([receipt](../../archive/experiments/pp-process-versions/common-data/retirement.csv)). No live command, working directory or open file uses it. All compressed raw attempts and borrowed inputs remain; zero PP build trees remain.
