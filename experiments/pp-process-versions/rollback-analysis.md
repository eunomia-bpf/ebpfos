# Failed component updates preserve both method bindings, 2026-10-17

The C workload now attempts a process-view update whose candidate exports
split but omits remap. The real generated two-slot owner constructor resolves
the first export, refuses the second with `ENOENT`, releases its acquired view
reference and publishes no file. RT's existing update API restores the previous
selector. This adds execution coverage; runtime, compiler, kernel image,
verifier and binding interfaces stay unchanged.

Two UID/GID-1000, capability-free BusyBox process groups test both current
versions, before and after their successful selection change. Each group
repeats with selector descriptor flags zero and close-on-exec. The selector's
complete fdinfo, descriptor flags and open-descriptor count must match their
pre-update values. Existing files and a freshly constructed file must retain
the previous version and both method bindings. The constructor runs
directly inside the update callback, which already owns the writer lock;
calling the cooperating constructor API there would recursively take that lock.
Ordinary policy calls take no such lock. Existing objects keep their creation
bindings; live-object migration remains open. These update callers are
single-threaded; this run adds no concurrency guarantee or failed-restore
system-call fault injection.

Each object check executes an off-boundary `mprotect` split and a separate
whole-VMA `mremap` for shared and private mappings. This distinguishes both
versions through both original Linux callers. Separate complete remap VMAs
prevent a split refusal from masking the remap callback. Successful moves
preserve written bytes and unmap the old range; refusals preserve the original
data/mapping and leave the destination unmapped. Test bytes are disjoint
between groups and update trials.
[Update results](../../archive/experiments/pp-process-versions/rollback-data/rollback-updates.csv),
[objects](../../archive/experiments/pp-process-versions/rollback-data/rollback-objects.csv),
[method checks](../../archive/experiments/pp-process-versions/rollback-data/rollback-checks.csv).

Separate four-vCPU/2 GiB native and compiled KVM guests pass. Each refuses
eight incomplete-component updates with `ENOENT`, preserves all selector/flag
and descriptor-count checks, and records eight existing-file/eight new-file observations, each covering
both methods and shared/private mappings. All 32 additional split requests and 32 remaps return the expected
versions: splits allow/refuse16/16, remaps move/refuse24/8. Combined with the
preceding workloads, each guest passes128 split requests,96 remaps (72 moves,
24 refusals),48 shared-alias checks and48 private-copy checks. Both compiled
graph IDs1110/1112 disappear after final child VMA release; no candidate view
reference leak remains observable. [Totals](../../archive/experiments/pp-process-versions/rollback-data/factory-outcomes.csv),
[update outcomes](../../archive/experiments/pp-process-versions/rollback-data/rollback-outcomes.csv),
[references](../../archive/experiments/pp-process-versions/rollback-data/factory-lifetimes.csv).

The unchanged60-byte split caller prefix and27-byte remap callback block add
zero version-selection instructions. Callback-plus-loop cell medians are:

| Method/state | Native, ns | Compiled, ns | Cells per guest |
|---|---:|---:|---:|
| Split |3.057–4.893|2.153–3.975|96|
| Remap before closure |2.754–3.066|2.134–2.456|32|
| Remap after closure/parent unmap |2.754–3.672|2.148–2.754|32|

Three of96 compiled split cell medians are slower than their native counterparts;
no remap cell median is slower in this pair. Maximum retained-remap window
averages are77.130ns native/31.514ns compiled. Each cell has16 windows of1024
callbacks:2,621,440 timed callbacks per guest. The new rollback checks execute
outside these timers. Shared-host observations establish no general speedup,
whole-system-call cost, update latency or individual-call tail.
[Callers](../../archive/experiments/pp-process-versions/rollback-data/call-path.csv), [split cost](../../archive/experiments/pp-process-versions/rollback-data/factory-costs.csv),
[retained remap cost](../../archive/experiments/pp-process-versions/rollback-data/retained-costs.csv).

All272 retained shared RT functions (230 scheduler) restore;2,062 entry-byte
checks pass and38 complete compiled BusyBox blocks match native output.
Focused re-emission preserves all272 BPF objects, authority tables and native
sites, plus261 bitcodes; both arms retain the same image. No new shared-function
timing or per-function execution-hit credit is claimed. Newer RT cohorts are
separate. [Shared RT](../../archive/experiments/pp-process-versions/rollback-data/shared-runtime.csv), [reuse](../../archive/experiments/pp-process-versions/rollback-data/reuse.csv).

The partial native oracle uses the existing single-export diagnostic view;
it accepts only a fixed C callback. The compiled partial view retains the first
export from the already verified version-1 graph, without exporting remap.
Native IDs are zero placeholders and receive no verified-graph credit.
Final child VMA release still governs the observed graph-reference lifetime;
ID disappearance is not a claim of physical JIT memory reclamation.

Raw evidence: `results/pp-rollback-host-20261017-01/` retains two successful
worker builds and a controller syntax check (the existing userspace kernel-header
warning is retained). `results/pp-rollback-report-regression-20261017-01/`
retains regeneration of all 42 previous generated tables, byte-for-byte equal
after the common reader update. `results/pp-rollback-kvm-20261017-01/{native,compiled}/`
retains the KVM guests, sources, relative header closure, selected objects and
commands. The unchanged image and native constructor/compiler inputs remain at
`results/pp-component-image-20261017-01/`; the previous cohort remains at
`results/pp-retained-kvm-20261017-01/`. [Attempts](../../archive/experiments/pp-process-versions/rollback-data/attempts.csv).

Policies are intentional C source variants compiled by Clang/LLVM 18.1.3 to
BPF v4. The retained verifier is RT Linux 7.1.8 build 6 with prior L1/verifier
extensions and its inherited 2,048-subprogram ceiling; this is not unmodified
upstream verification. The two graphs each have two exports and a loader root,
with 12/32 processed instructions. Constructor, factory and reference helpers
remain native diagnostics. Owner and final-reference contracts remain supplied;
general lifetime proof, automatic release placement, task-entry routing and
larger contextful components remain open. No new original Linux body admission,
whole-image compiler batch, verifier change or budget change is claimed.

After evidence commit `db4bff020` was pushed, both owned build trees
were removed with no live process references: 490,987,520 allocated regular-file
bytes (468.2 MiB), counted by unique inode rather than net filesystem
reclamation. All 46 generated tables reproduce byte-for-byte after deletion.
[Build retirement](../../archive/experiments/pp-process-versions/rollback-data/build-retirement.csv) retains the path counts;
raw runs, borrowed inputs and foreign work remain.
