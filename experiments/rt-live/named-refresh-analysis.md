# Per-request catalogs on the shared named runtime (2026-10-18)

The shared command now carries a new candidate catalog with a named link
request, without restarting its controller. Task scope verifies fresh objects,
constructs one immutable replacement view, and retains the old view plus its
binding indices for rollback. Global scope accepts newly arriving names;
refresh of a resident global name explicitly refuses instead of silently
reusing it. The batch front end now accepts successive snapshots through this
same protocol. [Command and limits](../rt-component-runtime/README.md).

This step changes cold host adapters, transport and counter readback. There is
no kernel, verifier, budget, native-boundary contract or ordinary-call change.
Existing L1 prototype/context checks, program leases and caller-only task
selection remain. It adds no JIT, interpreter or code cache. The compiler for
cold controllers/managers is Ubuntu Clang18.1.3; source candidates and SDK are
retained from the preceding shared-pipeline run. They remain the eager/demand
same-source mapping specializations, not two independent stateful algorithms.

Raw evidence is `results/rt-named-refresh-20261018-01/`; `inputs.zip` retains
exact program objects, authority tables, SDK, final source, before/final cold
binaries, plans and commands. `outputs.zip` retains all fourteen KVM boot
exports and host receipts. [Small extracts](../../archive/experiments/rt-live/named-refresh-data/arms.csv) are
committed; raw is untracked. Native runs boot separately on the retained
L1-capable Linux7.1.8#6 image, SHA256
`3d95e1249585bbca18e57c969cce8fa9687302404af4ab69c64b2ad4f2d15f2b`.
Each guest uses four vCPUs,2GiB, and retained TSC before/after readbacks. Native
arms publish no target and use the same explicit mapping policies as their
compiled counterpart.

## Results

Two concurrent task controllers each initially select31 exports. At the next
switch point, each offers the other mapping version for `__x64_sys_mmap`.
The active count remains31, while the binding index changes from the original
candidate to a newly loaded candidate. Workloads using normal Linux syscalls
observe four populated PTEs for the eager read-only shared mapping and zero
for demand mapping. The policies exchange between groups, then rollback
restores both original complete binding maps, and a second rollback selects
native. Both groups use a real shared inode, descriptor aliases, the same
`flock` synchronization, and separately owned byte regions. All eight workload
outputs match their separately booted native counterparts:736 checks per arm.
Both the unobserved `task` pair and final observed `final` pair pass.
[Commands](../../archive/experiments/rt-live/named-refresh-data/commands.csv),
[binding history](../../archive/experiments/rt-live/named-refresh-data/bindings.csv), and
[final checks](../../archive/experiments/rt-live/named-refresh-data/final-checks.csv) preserve this distinction
between active names and selected versions.

A missing catalog returns errno-2. A real loaded object with the wrong named
export returns `entry_check`, errno-91. Neither offer alters the selected
binding map or creates a successful rollback-history entry. The subsequent
rollback still restores the original view. Initial `sync_file_range2` offers
retain their x86-64 missing-entry refusal. Refusal rows retain raw errno/stage;
a catalog-read failure is not mislabeled as a missing native function.

The final global batch uses three snapshots in one resident named session:
1→2→5 linked names, then unlink0, rollback5, unlink0. All seven compiled
workload windows match native. A separate global refusal pair reaches two
entries, offers a resident name from a new catalog, and receives
`version_refresh_unsupported`, errno-95, with no binding change. Its seven
windows also match native. These are scoped previously linked entries;
there is no new whole-image admission or activation credit.

The final removable observer records36 calls across four sampled exports,
including selected cold-controller calls. Multiple loaded copies share an
aggregate slot; per-copy and workload-only attribution is unavailable.
Unsampled exports remain unobserved rather than being assigned zero calls.
The [per-name cost table](../../archive/experiments/rt-live/named-refresh-data/per-call-cost.csv) leaves median
and tail costs unavailable. No new timing study ran.

## Counterexample and counter repair

The `before` pair uses the retained pre-extension controller. That protocol
does not support the new catalog field and ignores it. It reports the resident
mapping as already linked, so the opposite-policy workload fails its PTE check
once in each group. This demonstrates the old protocol's limitation; it is
not a claim that the old documented API promised catalog refresh. Both failed
checks and raw replies are retained.

The first counter-observed update (`counter-before`) passes all workload
checks but exposes duplicate measurement rows: each group's mapping export
has two attachments sharing one aggregate key, and that key is emitted twice
(four duplicate CPU keys,20 rows instead of16). The cold observer now retains
both attachments while registering the output slot once. The final KVM pair
has16 unique rows per group and no duplicate keys. This repairs reporting;
it changes neither selection nor a component call path. Initial duplicate
reports are retained in [counter readback](../../archive/experiments/rt-live/named-refresh-data/counter-readback.csv).

## Remaining obligations

The same-layout shared-inode checks and previous fork/effect mechanisms are
bounded evidence. Different stateful algorithms, worker/IRQ propagation,
layout migration, general effect inversion and exact physical code retirement
remain open. Code rollback restores binding/lease state and does not undo
application effects. Children drain before the controller's next switch;
existing kernel leases retain published code. This step does not inject a
lost switch reply or establish abrupt-death recovery. Global per-name
journals remain independent visibility points, not an atomic module switch.

The frozen [committed WK evidence union](../../archive/experiments/rt-live/named-refresh-data/headline.csv)
remains3,283, RT gain0. It is not3,283 simultaneous activations. PoCs5/6 and
the conflicting-policy usefulness experiment remain unaccepted. No whole-image
batch ran. RT's old319KB implementation row is preserved verbatim in history,
leaving the current table with the result and next work only.

After `e0fd912b0` and its CSVs were pushed, retirement removed3381 owned
build/expanded-raw files (68676467 logical bytes;79351808 summed allocated
path bytes). Both archives retain their recorded CRC/SHA256. Task binding
rollback, all eight phase differentials, unique counter rows and both global
sequences pass direct archive readback. No RT build tree remains.
[Removal](../../archive/experiments/rt-live/named-refresh-data/cleanup.csv),
[readback](../../archive/experiments/rt-live/named-refresh-data/post-retirement-readback.csv), and
[remaining builds](../../archive/experiments/rt-live/named-refresh-data/remaining-builds.csv).
