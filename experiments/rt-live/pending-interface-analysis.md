# Pending task selections through the common runtime command (2026-10-18)

The shared named task interface now exercises the existing owner journal through
real request-map permission failures. `selection_transport: "frozen"` loads a
fresh copy of the same manager and freezes its request map, refusing the user
update before dispatch. `"write-only"` loads the same program with BPF_F_WRONLY
on that map; the client writes and dispatches before attempting its unreadable
reply lookup. Candidate verification/composition still use the healthy manager.
The optional temporary manager closes after the command; the caller's existing
journal independently retains both selection leases. No errno is fabricated.
[Command](../rt-component-runtime/README.md), [transport](../../runtime/link/host/selection_transport.h).

Replies explicitly mark `selection_known:false` while recovery is pending.
Their `active`/`bindings` are then the last acknowledged logical selection, not
an assertion about the kernel's current execution target. A failed selection
blocks workload execution and further changes. A healthy `rollback` first
recovers that failed attempt, preserving the last successful transaction; a
subsequent rollback undoes that transaction. `recovered_pending` and
`history_depth` make the distinction visible. The existing owner algorithm is
unchanged. The common reader now accepts explicitly expected task-pending
steps, checks their blocked work and unchanged logical history, and requires
the complete run to end recovered. Global pending history remains outside its
accepted receipt scope. Normal requests still require no pending recovery.

This folds the earlier per-experiment frozen/unreadable-map controls into the
framework's existing `run` protocol rather than creating another runner.
The common loader accepts the cold map-permission setting before loading the
unchanged program. Actual verifier, ABI, execution-context, L1 publication and
lease checks remain authoritative. There is no kernel, verifier/budget,
KOperation, source algorithm or ordinary-call-path change; no new interpreter,
JIT or code cache is added. These remain native cold-bootstrap adapters.

## Scoped KVM evidence

Raw is `results/rt-pending-interface-20261018-01/`. Four boot exports contain
one native/task pair and one native/global-regression pair. Each arm boots
separately on the retained L1-capable Linux7.1.8#6 image, SHA256
`3d95e1249585bbca18e57c969cce8fa9687302404af4ab69c64b2ad4f2d15f2b`;
the native arm publishes no target. Guests use KVM, four vCPUs,2GiB and TSC
before/after readbacks. Cold adapters use Ubuntu Clang18.1.3, retained SDK and
libbpf; candidates/authority tables are retained Linux-derived v0/v1 artifacts,
loaded and verified again on this image. Native applies the declared mapping
policy explicitly. This is not a new upstream-stock oracle image.

Two concurrent task groups select31 exports each. Each executes27 requests:
initial selection, a failed refresh and recovery, a successful refresh, two
failed rollback attempts with repeated recovery failures, healthy recovery,
and final ordinary rollback to the original view and native. Seven workload
windows per group use ordinary syscalls against a shared inode, descriptor
aliases and mappings. All14 file outputs match native:1,288 checks per arm,
2,576 combined. Both controllers exit0; both27-command histories end native at
depth0 with three acknowledged pending recoveries each.
[Arms](../../archive/experiments/rt-live/pending-interface-data/arms.csv), [checks](../../archive/experiments/rt-live/pending-interface-data/checks.csv),
[commands](../../archive/experiments/rt-live/pending-interface-data/commands.csv), and
[bindings](../../archive/experiments/rt-live/pending-interface-data/bindings.csv).

Across the two groups, six write-only and four frozen controls all load and
prepare successfully, then return real errno-EPERM at selection/recovery.
Six attempted workload execs and two attempted mutations refuse-EOWNERDEAD;
neither forbidden output file exists. All six healthy recoveries preserve the
last acknowledged binding map and its history depth. Only later ordinary
rollbacks consume successful history entries. The valid mmap policy is observed
again after recovery through actual workload PTEs and shared-file visibility.
[Transport settings](../../archive/experiments/rt-live/pending-interface-data/transport.csv),
[refusals](../../archive/experiments/rt-live/pending-interface-data/refusals.csv), and
[recoveries](../../archive/experiments/rt-live/pending-interface-data/recoveries.csv).

The unreadable-reply ordering follows the retained client and actual map
permissions, using the same mechanism as the earlier
[independently witnessed selection control](file-selection-recovery-analysis.md).
This run does not independently sample which version executes inside a pending
interval: its safe interface deliberately blocks workload execution there.
The acknowledged restoration and subsequent ordinary syscall workloads are
its direct functional evidence. Abrupt process death, arbitrary lost-message
reordering and general concurrent ownership are not established.

The scoped global regression uses the same newly built controller and shared
loader: five previously linked entries switch5→0→5→0 through `batch`. All five
compiled workload windows match native,114 deterministic checks combined;
all25 entry-word readbacks match. The pending-recovery reader preserves the
existing global settled-transaction checks. No whole-image batch runs.
[Entry bytes](../../archive/experiments/rt-live/pending-interface-data/entry-bytes.csv).

Twenty-two host controls pass, including unexpected work during recovery,
wrong restored bindings, an unknown selection reported known, recovery that
consumes successful history, absent recovery acknowledgement and a run ending
pending. These are diagnostics, not additional KVM executions. First builds,
paired guests and extraction pass; no failed guest is omitted.

## Compatibility and remaining acceptance

The shared-file representation, page-cache state and Linux locking remain in
place. Groups share the same flock protocol and own disjoint byte regions;
file descriptors and mappings pin the original object, and child draining
occurs before another normal switch. Completed writes remain after code
rollback. This step does not add a file inverse, migrate layout, retire old
code physically, discover arbitrary aliases/callbacks or establish two
independent stateful algorithms. The mapping policies remain same-source
specializations. PoCs5/6 and the conflicting-policy usefulness result remain
unaccepted; their closed timebox is not reopened.
[Compatibility scope](../../archive/experiments/rt-live/pending-interface-data/compatibility.csv).

31 selected exports per group are not31 newly witnessed bodies. The changed
mmap policy has ordinary-workload evidence; no new counters/timings run and all
per-call medians/tails remain unavailable in
[the cost extract](../../archive/experiments/rt-live/pending-interface-data/per-call-cost.csv).
The frozen committed WK union is3,293, scheduler296 and BusyBox163, RT gain0;
it is an evidence union, not simultaneous activation. [Headline](../../archive/experiments/rt-live/pending-interface-data/headline.csv).
Exact source, SDK, objects, cold binaries, plans and raw outputs remain in
untracked checked ZIPs; expanded copies retire only after analysis/CSVs push.

## Publication and retirement

The framework step landed in `688198a72`. After its analysis and CSVs reached
`origin/main`, cleanup removed2,081 files across five owned expanded paths:
48,103,032 logical bytes and53,993,472 summed path-allocated bytes. These are
inventory counts, not a measurement of physical disk space freed. No RT build
tree remains. Exact source/SDK, candidate objects, authority tables, cold
binaries and plans remain in the input ZIP; all four boot exports remain in
the output ZIP. Shared images and other workstreams' work were untouched.

Both ZIPs passed CRC and unchanged-SHA checks after deletion. Reading them
back into temporary scratch reran the actual shared task and batch readers,
without a surviving build directory:14 file differentials,2,576 task syscall
checks,10 kernel permission failures,6 acknowledged recoveries,6 blocked execs,
and25 global entry checks still pass. This is receipt replay, not another
KVM run. [Archives](../../archive/experiments/rt-live/pending-interface-data/archives.csv),
[retirement](../../archive/experiments/rt-live/pending-interface-data/retirement.csv), [remaining builds](../../archive/experiments/rt-live/pending-interface-data/remaining-builds.csv),
and [readback](../../archive/experiments/rt-live/pending-interface-data/post-retirement-readback.csv).
