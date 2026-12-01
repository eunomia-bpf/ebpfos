# Live operating-system component composition

## Question and decision

The experiment asks, verbatim from the evaluation: "Can a whole component be
replaced and composed per process?" This is a decisive test of independently
evolving operating-system implementations over shared live Linux objects.
The strongest competing explanation is that current results only switch
individual functions, prepared hooks, tunables, or private copies of state.
A positive result supports the conjunction in the maintainer's original story;
a failure bounds the implemented mechanism and is reported without changing
the claim. Catalogs and unit controls are preparation, with no independent
paper-result claim. The prior-work comparison is
[the thesis review](../../../docs/evaluation/related-work/2026-11-09-thesis-and-piecewise-review.md).
It identifies DynAMOS, Theseus and MultiK as relevant competing capabilities;
a repeated hook or singleton demonstration adds little evidence against them.

## Stages and existing assets

1. Discover both global-entry and task-view components from the actual image,
   its source-module list and its retained frontend/LTO optimizer inputs.
   Publish generated counts and complete membership, including unavailable
   entries and boot-only components. Discovery's replaceable flag denotes
   entry eligibility; it establishes neither load success nor compatibility.
   Select a complete nontrivial implementation closure from that catalog and
   replace it atomically while an unmodified application continues.
2. Give two continuing applications independently selected versions of one
   component, then several. Produce versions through a generic whole-closure
   implementation transformation or an actual alternate kernel implementation.
   Record that transformation and all external native imports. Tunable-only,
   code-removal-only and handwritten-wrapper variants fail the requested claim.
3. In one boot, repeatedly publish and roll back distinct filesystem, network,
   driver and scheduler compositions under load. Share inodes and page-cache
   state, live communication objects and a common device; transfer descriptors
   and retain blocked operations and deferred work across switches. Then pair
   the same workload against one composition in the same image.

All stages reuse the component reader, compiler composition, image preparer,
entry links, guest transport and persistent tree. Ordinary interior calls
remain direct. Selection derives from image membership, never a target-name
list. Additional compiler, verifier and runtime checks stay unconnected.

## Initial implementation-variant route

The existing image preparer accepts whole-closure compiler commands after
composition and before native storage binding and entry packaging. The first
candidate uses the existing version generator to replace earlier loop-unroll
hints throughout the closure, then stock LLVM loop unrolling with four iterations per unrolled
body, partial unrolling and runtime trip counts enabled. It applies to every
loop in every member without a function-name selector, retains shared data and
entry ABIs, and adds no dispatch wrapper or admission check. An initial focused test failed because earlier `llvm.loop.unroll.disable`
hints left the loop unchanged; the corrected candidate replaces those hints
generically rather than accepting a byte-only or dead-code change. The exact command
is retained in each component's compiler log. The focused control requires a
changed private loop and surviving direct entry-to-member calls. A changed
compiler product remains preparation: the actual image experiment must still
show a substantial executed implementation change and report a failure if
this candidate changes only dead code or fails the requested behavior test.

## Execution and observations

Every tree job uses the existing queue and pipeline, after the isolation image
producer, with `RUNG=04-isolation` and an explicit repository revision:

```
python3 -m tools.jobs submit --kvm --workstream COMPOSE --after 172 -- env RUNG=04-isolation REV=<commit> sh /workspaces/repository/tools/aot/pipeline_run.sh /workspaces/store/trees/edit-loop-native /workspaces/store/trees/edit-loop-native/raw/steps-components config components
```

The isolation fragment includes the requested loop block device: inspection on
2026-11-09 found both the generated configuration and the fragment lacked it.
The command applies that fragment through the existing configuration target,
then updates Native incrementally and reuses compiler outputs; it performs no Source
relowering. Generated catalogs and CSVs live in `inputs/components` and
`inputs/components-view`. Raw execution observations live under the tree's
`raw` directory; the committed result extract and analysis follow completed
stages. Focused tests run from a committed revision before an expensive relower.

The real preflight is one full discovered closure switched under a continuing
application, retaining actual execution and rollback evidence. Full completion
requires both applications, all four implementation categories and independent
publication/rollback, including pending work and descriptor transfer. Record
actual executed versions, object addresses/identities, original application
PIDs and communication endpoints, consistency outcomes, publication pauses,
reclamation after outstanding references drain, and direct interior calls.
State whether shared descriptors follow their object or the recipient's
composition. Identical workload inputs and paired ordering apply to the final
one-composition comparison; report per-pair observations and variability,
without claiming small timing differences on a busy shared host.

Application restart/reconnection, duplicated objects, global changes, or
inconsistent deferred composition fail the claim. Counts of discoverable
entries and successful queue jobs do not discharge these obligations.

## Interrupted focused run and compiler location

On 2026-11-09 the Workspace container was killed by the host OOM mechanism;
the node event named `offline` as the victim process. The build tree and queue
survived. The existing producer and focused test resumed after startup and
restoration of the declared test requirements. The first completed focused
run had one failure and one pass: the unchanged-loop difference assertion
failed, while the catalog report control passed. This is neither a component
runtime pass nor a completed experimental stage.

That queued source snapshot also caused the tool resolver to build a separate
snapshot-local compiler directory. This was an execution mistake. Subsequent
compiled controls use `components-control` through the persistent tree's
pipeline and compiler, followed by component discovery. The old compiler
products are not inputs to the experiment or an alternative toolchain route.

## First filesystem component preparation

After discovery and the focused closure controls, `components-prepare` selects
one complete component from the image: source ownership in the configured
filesystem, with an operations-table holder preferred over a function holder,
then larger membership and entry sets. The experiment configuration selects
the ext4 workload and a four-iteration unroll; it supplies no function names.
The component's existing member, private-member, entry and import lists are
retained intact, including any discovery limitation for the actual compiler
to encounter. No handwritten wrapper or new admission decision is introduced.

The same persistent tree's retained Source units compile both baseline and
candidate through `runtime/link/image_source.py`. Each version retains its
loader package, compiler commands, native failures and object disassembly.
`preparation.json` compares executable section bytes directly, without a
content digest, and records emitted sizes and entry counts. A difference is
preparation evidence only; application execution, object identity, continuity,
publication and rollback remain required before stage-one completion.

## Execution-location observations

The existing image loader's optional `--jit-metadata` mode emits the actual
program ID, JIT function address, length and BTF-name match for every loaded
component entry. It reuses the same metadata query as the existing agent
workload witness. Query failures are observations and do not alter loading,
publication or rollback; normal calls have no added instrumentation.

These locations are inputs to the existing KVM debugger witness, not evidence
that a version executed. A program-name fallback is distinguished from an
exact BTF-function match. Actual instruction-pointer observations, continuing
application identity and state outcomes remain required, including whether
the changed implementation rather than only unchanged members ran.

## Isolation configuration correction

Inspection also found `CONFIG_EBPFOS_PTVIEW` disabled in the producer's
configuration. The operator selected an isolation image with page-table
views; the existing implementation's Kconfig depends on four-level paging.
The isolation fragment therefore disables five-level paging and enables that
existing view mechanism. Automatic binding keeps its declared default.
The queued configuration target applies these inputs after the active
producer finishes; that producer is preserved. Actual generated flags and
scoped execution remain to be verified, rather than inferred from the fragment.

## Catalog closure memory

The current component reader retained a transitive member set for every
holder before its streaming output began. Global entry discovery on an
unpadded image can produce extensively overlapping closures. The reader now
retains group roots, uses shared reachability to discover disconnected cycles,
and computes one group's complete closure immediately before emitting it.
The private-member graph, seeds, table entries and sorted membership remain
the same; no cap or membership filter is introduced. The existing real-KVM
private-holder/table/syscall control runs before the full image catalog.
The earlier catalog OOM is recorded in the infrastructure incident ledger,
`incident-logs/2026-11-03-ebpfos-catalog-memory-pressure.md`; it does not supply
a measured peak for this implementation.

## Matching configuration and Source

Enabling the requested loop device and page-table views changes the Native
configuration. Its earlier retained Source products cannot be assumed to
represent that new image. `components-prepare` therefore depends on the
existing `units` target: make updates affected units in the same persistent
tree before component packaging. The discovery and focused controls precede
that target in the queued job, so an expensive Source update begins only
after those focused results. No output is deleted or fresh build tree created.
The Native-only catalog command still does not require Source relowering.

## Live object snapshots

The existing entry-link observer exposes `/proc/entry_link_objects`. Its
`objects_pid` module parameter selects a continuing task; zero observes the
reader. An off-path snapshot retains each descriptor's existing file reference
only while recording task/start-time, file, inode, mapping/page count, operations,
socket, protocol object and device identities. It does not duplicate objects or
interpose on application calls. The existing Linux-source live-replacement KVM control exercises
two aliases of one open file and its populated page cache, both as the reader
and by selecting the continuing parent task. Its module builder is shared by
the experiment target and that control. Runtime observations
remain pending until that control and the actual composition guest run.

## Continuing-reader run

`components-run` consumes the prepared baseline and transformed packages,
boots the matching Native kernel once, mounts one ext4 loop device, and starts
one unmodified BusyBox `tail -f` before publication. Three rounds publish each
whole package and detach it while the same reader retains its file descriptor.
Each phase appends a distinct line and records that reader's existing file,
inode, address-space mapping and task/start-time identity. It reuses the
image loader and existing observer module; the phase scripts are experiment
controllers, outside the replacement closure.

The existing agent workload's QEMU execution observer now lives in the shared
guest transport package. With `--witness`, the component run observes loaded
entries sequentially, without a target-name list. Controller and application
can both execute a globally published entry; the report explicitly leaves task
attribution and execution of changed member instructions unresolved. Debugger
pauses are untimed. Publication, continuity and object-identity observations
alone do not complete the experiment. Direct interior calls, reclamation,
independent process compositions and all remaining full-experiment conditions
still require actual evidence after this first guest run.

## Stopped-task attribution

The continuing-reader harness takes the running image's `current_task`
per-CPU symbol offset from kallsyms and the application's task pointer/PID
from the native-before object snapshot. At a stopped JIT instruction, the
shared observer reads that virtual CPU's GS base, then its `current_task`
pointer, and records whether it matches the continuing application. It
records other-task hits and readback failures separately. Register numbers
come from the stub's XML target description, including ordered annex includes
and implicit numbering ([GDB target-description format](https://sourceware.org/gdb/current/onlinedocs/gdb.html/Target-Description-Format.html)).
The x86-64 QEMU stub exposes GS base through its register interface
([QEMU 8.2 source](https://github.com/qemu/qemu/blob/v8.2.0/target/i386/gdbstub.c)).
This optional debugger observation is off the execution path and supplies no
admission or publication decision. The host control covers matching and
nonmatching task pointers with chunked XML input; actual KVM attribution and
execution of changed member instructions remain pending.

## Publication duration and remaining references

The image loader's existing optional metadata mode records monotonic duration
around its publication control operation and detach. It preserves the real
operation's errno and return value. These are control-operation durations,
not a measured application switching pause; debugger runs remain untimed.
After the loader closes all its program, map and link descriptors, it probes
each unique loaded program ID once. A successful lookup records a remaining
reference; ENOENT records ID absence; other errors remain unavailable
observations. The observer immediately closes any descriptor it obtains.
ID absence alone does not establish executable-memory reclamation after its
final grace period. That full-experiment condition remains unresolved.

## Shared generator compile repair

A focused check of the updated shared version generator failed on LLVM 18:
`createGlobalDCEPass` and `createStripDeadPrototypesPass` were unavailable.
The optional private-chain cleanup now invokes those same intended transforms
through LLVM's module pass manager and registered analyses. Component unrolling
keeps its existing options. The existing compiled closure control also exercises
extraction with one reachable private helper and two unrelated roots. Its actual
execution still runs in the persistent compiler tree before Source updating.

## Retained binding configuration

The first generated page-view configuration retained an explicit
`EBPFOS_AUTOBIND=n` from the previous image, despite that option's default
being enabled under page views. The isolation fragment now selects the
existing automatic binding mechanism explicitly. This restores the requested
default mechanism over retained configurations; it introduces no new binding
hook or admission check. The affected component run was stopped at its step
supervisor before Source updating. Its current Native/observer make child
keeps the tree lock until it finishes; no other job or child was signalled.
Existing outputs and raw logs are retained for the incremental retry.

## Discovery resource correction

The first full-image reader job (221, revision be21fcdf44) ended Killed after
83 minutes. Its global report had completed: 9,308 function components and
3,094 operations components, with 325 operations components marked eligible
and zero function components marked eligible. This flag remains discovery
eligibility, rather than successful live replacement. The task-view report
was unfinished. The retained global catalog is 1,431,416,805 compressed bytes;
the two scalar CSVs total 1,048,399 bytes. The maintainer observed 41.5 GB
resident memory; the run retained no maximum-RSS receipt, so this is an
observed lower bound, not a measured peak.

Before another full-image run, the same reader was changed to intern source and physical
owner identities, release transitive-copy intermediates, reuse per-body call
facts, and write each scalar component row directly. The pipeline retains a
complete member/entry/table catalog only for its image-selected filesystem
closure, streaming that selection into gzip without parsing the overlapping
whole-image catalog in Python. Selection remains source ownership, then a
file-operations holder, larger membership, entry count and image identity;
all closures still contribute to the reported counts. Existing focused
ELF/IR controls compare the compact report and selected closure against the
complete catalog. Each new reader invocation records its monotonic elapsed time
and POSIX getrusage maximum RSS in discovery-resource.txt. The next full-image run must fit
well below half the node's 61 GB; resource observations remain diagnostics,
and add no compiler, verifier or runtime admission rule.

The maintainer later confirmed that job 221 was intentionally stopped after
81 minutes of discovery to release the tree. Its input image was the old
isolation configuration, before rebuild job 224. The 12,402/325 counts above
are therefore historical diagnostics for that image, not coverage of the
rebuilt image or evidence for the paper's current claim. GNU time was absent
in the Workspace; the existing focused run 225 failed before compact reporting.
The reader now records its own POSIX maximum RSS and monotonic wall time.

The bounded image report now uses LLVM's lazy bitcode reader. It materializes
one function body, records direct calls, address references and inline source
identities, then releases that body. Optimizer inputs are read the same way.
Both global and per-view counts share one source/ownership intake. Readonly
operations-table initializers and BTF/debug callback cells still supply the
same binding-completeness facts. Optional table-address-copy use analysis is
left explicitly unperformed in this report; it neither supplies a live
replacement proof nor changes the existing binding-completeness criterion.
Compact function-source and holder-root CSVs retain the source facts needed
for reason/subsystem diagnostics without every component's private-copy list.
The focused fixture compares both scopes' counts and selected members,
entries, bindings, imports and discovery flags with the complete reader.

The first lazy fixture run (232) matched both count CSVs and all scalar
component rows, then failed the whole-object equality assertion on the planned
unperformed optional address-copy analysis. The compared member/entry/binding
fields were identical. The corrected fixture keeps exact equality on every
other field and explicitly requires address_uses_analyzed=false on that
metadata. This records the reporting-scope deviation; it does not alter a
compiler or runtime acceptance condition. Both-scope closure checks still
must complete before the single full-image discovery.
