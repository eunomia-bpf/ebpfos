# A cgroup-wide clear coupled supposedly independent registry tests

An operation that clears an entire registry cannot be treated as removing one test object when several independent test cells share that registry. A correct clear in one cell can destroy another cell’s setup.

## What happened

The July 30 [target-lifetime plan review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-30-rq3-concurrent-target-lifetime-plan-review.md) found that file, directory and pinned-object cells shared a cgroup although clear removes every registered target for that cgroup. The repaired plan used independent cgroups and registries. It also separated selection by openat from later descriptor stability and retained registered paths through rename/unlink. This was a plan defect found before the repaired runtime experiment, not a report of an executed cross-cell corruption.

## Root cause

The test’s assumed per-object cleanup scope disagreed with the control operation’s real cgroup-wide ownership scope; the review directly identifies the mismatch.

## Options and trade-offs

Independent registries add setup effort and preserve each cell’s intended isolation. A shared registry is cheaper but requires a jointly specified test history and explicit coordination of all clears. Narrowing clear in the kernel changes the tested API and needs its own semantic justification. Today’s compiled components must preserve Linux ownership and actual control scope; stock verification alone does not establish test isolation. No performance result follows from splitting fixtures.

## Decision and rule location

The historical plan separated registries and the mechanism was later retired. [Design Components/P5](../../docs/design.md) owns data ownership and replacement; [AGENTS.md Execution evidence](../../AGENTS.md) owns bounded claims.

## Notice it early

List the complete object set each cleanup operation can affect. Match fixture isolation to the real owner, rather than merely giving each cell a different object name.

The [October28 V composed-binding run and CSVs](../../experiments/v-linking/composition-20261028/analysis.md) encounter the assertion form of this same ownership error. The epoch helper completes its data transitions, eight APPLY/two UNDO calls and nine full population snapshots, then falsely requires the entire bpffs root to be empty although two unrelated component links deliberately remain pinned. No unrelated pin is deleted. Check only the helper's three own pin paths. A fresh KVM rerun passes 280 composition and 60 epoch checks, including both unrelated bindings after migration and later pin removal. The failed guest remains distinct; the helper repair changes no kernel cleanup operation or migration ABI.
