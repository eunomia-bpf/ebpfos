# Per-process file component grows to21 exports

The two process views grow **16→21 bound exports each** and **eight→13 witnessed
entries**. Five already-linked VFS syscall bodies now run at their real entries
in both views: `fallocate`, `fchown`, `fdatasync`, `fsync`, and `sync_file_range`.
They join the existing eager/demand mmap versions on one shared inode, page
cache and open-file description. There are31 retained target graphs and42
bindings. The experiment witnesses1,692 actual calls, including702 calls to the
five arrivals. BusyBox applets supply48 of those new calls. These names already
belong to the frozen whole-image union, so this step adds **zero global names**.
[Bindings](../../archive/experiments/rt-live/file-operations-data/compiled-bindings.csv),
[per-function observations](../../archive/experiments/rt-live/file-operations-data/per-call.csv),
[BusyBox entry calls](../../archive/experiments/rt-live/file-operations-data/busybox-entry-calls.csv).

## Independent intake at the next switch point

The generic [component loader](task_components.h) can now append an eligible
range without holding callable neighbors behind a refusal. Each candidate
still uses the existing loader, original native/compiled BTF prototypes,
callable/context checks, and immutable-view constructor. A failed candidate
releases its temporary records; accepted views remain available for the next
flat merge. Refusals retain their actual errno and one of the requested link
classes. No function name, syscall number, caller address, or exception is
hard-coded into the framework. The fixture supplies the six existing admitted
syscall offers from P's retained native-prototype replay.

The first candidate, `__x64_sys_sync_file_range2`, verifies but its actual
native FUNC is absent from the x86 syscall table. View creation refuses−ENOENT.
Its ELF/BTF function exists; this is specifically a missing **syscall entry**,
not a missing machine body. No replacement ordinal or new syscall ABI is
invented. The remaining five candidates all load and bind. Their entries merge
together with the existing16 exports before either process selects its new
21-export view. The loader retains the first refused admission record instead
of truncating the log when the next candidate succeeds. The rejected graph is
excluded from the31 retained graphs and receives no execution credit.
[Intake](../../archive/experiments/rt-live/file-operations-data/compiled-intake.csv),
[all32 target loads](../../archive/experiments/rt-live/file-operations-data/compiled-admission.csv),
[link classes](../../archive/experiments/rt-live/file-operations-data/intake-classes.csv).

## A generic cold merge scaling fix

Expanding the transport from16 to32 slots initially prevents the cold manager
itself from loading. Its nested duplicate scans exhaust the unchanged verifier
limit:1,000,001 processed instructions versus1,000,000. Replacing those scans
with a scratch hash index still leaves a path-dependent C compaction loop that
exhausts the same limit. Both actual KVM refusals, exact sources and binaries
remain archived; neither gets target-execution credit.

The final [compiled cold runtime](task_views.bpf.c) uses a per-manager scratch
hash index for duplicate checks and the **stock `bpf_loop` helper** for bounded
compaction. Separate key domains preserve source and update duplicate checks
before any compaction can erase their witness. A history records every key
before insertion so the next serialized derivation can clear partial/failed
requests. The callback processes every supplied update or reports its error
before publication. Requests beyond the declared transport capacity still
refuse; this is not a Linux work cap or a completed-prefix-as-success policy.
The existing kernel independently checks each final binding and duplicate
syscall entry before publishing an immutable table.

Actual manager loads verify at56,389 processed instructions under the same
1,000,000 limit. Three source/update-duplicate and invalid-native controls per
compiled boot are exercised for both views: six actual refusals per boot,
followed by valid derivations through the same scratch maps. Duplicate sources
and updates return−ENOTUNIQ; native FUNC ID0 returns−EINVAL. All12 controls
across the observed and probe-free compiled boots pass. No verifier analysis,
budget, bytecode-hiding transform, interpreter, JIT or code cache is added.
The maps and callback run only during view construction; ordinary component
calls never access them. Requests to one manager remain serialized by the
existing transport contract.
[Verifier identities/counts](../../archive/experiments/rt-live/file-operations-data/manager-verifier.csv),
[observed merge controls](../../archive/experiments/rt-live/file-operations-data/compiled-merge-controls.csv),
[probe-free controls](../../archive/experiments/rt-live/file-operations-data/leases-merge-controls.csv).

## Original Linux code and actual execution

The new image retains the preceding original native aggregate and appends the
existing generic cold registration delta. Its five original native prototypes
are `do_fsync`, `ksys_fallocate`, `ksys_fchown`, `ksys_sync_file_range`, and the
previous `ksys_ftruncate`. Four are new dependencies; `do_fsync` serves both
sync wrappers. The selector preserves KF_DESTRUCTIVE and the cold unit adds
KF_SLEEPABLE. All five actual resolved flag words are96; the running image
reports five registered entries, registration0. No new native policy body,
KOperation, kernel data layout, verifier change or private argument contract is
introduced. This is incremental L1 image assembly and a six-function intake,
not a whole-image compilation/admission batch. Original Linux system logic
below these checked kfunc boundaries remains native in this stage.
[Resolved set](../../archive/experiments/rt-live/file-operations-data/resolved-native-delta.csv),
[images](../../archive/experiments/rt-live/file-operations-data/images.csv),
[actual kernel versions](../../archive/experiments/rt-live/file-operations-data/versions.csv).

All26 previous target objects remain byte-identical; their original write
metadata relocates through the existing equal-layout BTF mapper. The six
arrivals use P's actual compiled IR and original source field declarations;
no declaration is invented when an archived component-local field file is
absent. The original P source image equals its retained preceding replay copy.
An initial host selector call refuses an unrelated historical declaration in
the full old registry. The corrected request-only selection uses the fact that
all five requested dependencies are absent from that baseline; it preserves
the original registry unchanged in the image. These two setup failures have no
KVM admission credit.
[Unchanged objects](../../archive/experiments/rt-live/file-operations-data/unchanged-targets.csv),
[source-image readback](../../archive/experiments/rt-live/file-operations-data/source-image.csv),
[setup diagnostics](../../archive/experiments/rt-live/file-operations-data/setup-diagnostics.csv).

Three final separate four-CPU/2GiB KVM boots—native, observed compiled, and
probe-free compiled—each pass4,598 child checks and12 supervisor checks,
errors0. Each compiled boot matches4,582 native child observations plus all six
descriptor-table and six policy observations. Sixteen common owner/selector
controls receive no native-equivalence credit; the six compiled-only merge
controls are counted separately. Every boot uses the same derived L1-enabled
Linux7.1.8#6 image and retains TSC before/after. Native loads no target graphs;
it is a separate native boot, not a new upstream-stock build.
[Arms](../../archive/experiments/rt-live/file-operations-data/arms.csv),
[differential accounting](../../archive/experiments/rt-live/file-operations-data/differential.csv),
[excluded controls](../../archive/experiments/rt-live/file-operations-data/control-scope.csv).

Each worker executes64 positive calls per new file operation on the shared
memfd, plus invalid-fd, mode and flag cases. KEEP_SIZE allocation, unchanged
ownership requests and sync operations preserve the checked file bytes, size
and shared cursor while both groups retain their distinct mmap policies.
Each eight-round BusyBox job also allocates its scratch file and runs ordinary
sync/data-only-sync applets before copy comparison. Actual background applet
PIDs are recorded; per group their BPF entry counters witness eight fallocate,
eight fsync and eight fdatasync calls. These are existing Linux callers, not a
BPF test entry. All six final BusyBox jobs complete. This added applet workload
does not redefine the frozen canonical BusyBox denominator or membership.
[File-operation checks](../../archive/experiments/rt-live/file-operations-data/file-operations.csv),
[BusyBox completion](../../archive/experiments/rt-live/file-operations-data/busybox.csv),
[actual applet callers](../../archive/experiments/rt-live/file-operations-data/busybox-entry-calls.csv).

The real shared-file shrink/SIGBUS/regrowth, partial EFBIG inverse, peer-enabled
O_APPEND refusals, forked-journal refusal, and repaired byte/length restoration
also pass with the larger views. Both compiled boots retire31→21→0 graph IDs
while both workers remain alive; all186 lifetime observations pass after
producer and observer descriptors close.
[Effect checks](../../archive/experiments/rt-live/file-operations-data/effects.csv),
[observed retirement](../../archive/experiments/rt-live/file-operations-data/compiled-lifetime-counts.csv),
[probe-free retirement](../../archive/experiments/rt-live/file-operations-data/leases-lifetime-counts.csv).

## Cost and remaining scope

No timing study runs. The added syscall JIT roots contain25–54 instructions
versus7–10 in native roots; complete disassembly and counts are retained. These
static counts exclude callee execution and do not establish latency or direct
call overhead. Per-call median/tail cells remain blank. The framework changes
only cold intake/merge work; its existing syscall dispatch path is unchanged.
[Root disassembly counts](../../archive/experiments/rt-live/file-operations-data/code-counts.csv),
[instructions](../../archive/experiments/rt-live/file-operations-data/instructions.csv),
[per-call scope](../../archive/experiments/rt-live/file-operations-data/per-call.csv).

The last frozen whole-image named union stays3,037; its largest common RT
cohort stays2,518. That union spans named KVM cohorts, not one jointly resident
kernel. This step improves the linked per-process component and executed
coverage, not global unique-name coverage. Compatibility evidence covers the
stated original layouts, Linux locking/callbacks, OFD/task ownership, serialized
flag changes and synchronous calls. The two policies still share one native
allocator/resize implementation. Two independent replacement stateful
algorithms, arbitrary writers, workers/IRQ propagation, kernel-layout migration,
metadata/sparse/PTE undo and process-death recovery remain open. General PoCs5/6
remain unaccepted and their earlier closed timebox is unchanged. The previous
SQLite usefulness result retains its own declared-catalogue scope.
[Headline](../../archive/experiments/rt-live/file-operations-data/headline.csv),
[compatibility obligations](../../archive/experiments/rt-live/file-operations-data/compatibility.csv).

Raw output: `results/rt-file-growth-20261018-01/`. `outputs.zip` retains all three
final boots, both failed manager variants (plus the earlier native control),
setup failures, serial/command records, environment and disassemblies.
`inputs.zip` retains final users/binaries/fields, exact original and relocated
arrival IR, frozen source/header closure, compiler tools, registration data,
combined native aggregate and recipes. The actual derived vmlinux/bzImage remain
under `execution-image/`; original SDK/source-image inputs stay in the preceding
retained replay. All archives have unique members and pass CRC. Expanded raw
paths become historical after post-push retirement.
[Archives](../../archive/experiments/rt-live/file-operations-data/archives.csv),
[replay dependencies](../../archive/experiments/rt-live/file-operations-data/replay-dependencies.csv).

The five accepted relocated component/field triples also remain under
`artifacts/`,with their actual sleepable-syscall load context.
[Retained artifacts](../../archive/experiments/rt-live/file-operations-data/artifacts.csv).

Post-push cleanup retired759 owned files/755,585,024 allocated
bytes:the scoped file-growth build,expanded guest/code/assembly raw,and both
failed constructor variants. Before retirement,assembler-inputs.zip freezes
the generated resolver source/headers,compiled L1 units and linker configuration.
All three replay ZIPs have unique members and pass CRC;all23 retained
archive/image/component/dependency paths keep identical SHA256s. Post-retirement
archive readback recovers13,794 passing final child checks,the21-export/31-graph
views and first-candidate refusal. The cleanup receipt records one RT build root;the shared SDK root has
disappeared since the earlier build,while its replay dependencies stay retained.
[Cleanup](../../archive/experiments/rt-live/file-operations-data/cleanup.csv),
[retained paths](../../archive/experiments/rt-live/file-operations-data/retained.csv),
[post-retirement readback](../../archive/experiments/rt-live/file-operations-data/cleanup-readback.csv).
