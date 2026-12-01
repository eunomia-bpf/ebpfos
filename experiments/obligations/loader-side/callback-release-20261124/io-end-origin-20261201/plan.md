# Per-request ext4 decision retention (RQ2, RQ4)

This component version implements the first owner-side step: each newly
allocated `io_end` retains the task decision seen by its constructor. Each
request has its own object-keyed side entry, including when that captured
decision is NULL. A later lookup must distinguish an absent entry from this
captured NULL; neither case means re-resolve the rules at completion time.
There is no mm reference or shared inode-work origin field.

The original `io_end` allocation, layout, refcount, list and bio protocol stays
in place. Side insertion uses BPF_NOEXIST, so an existing lease is never
overwritten. Insertion failure drops the acquired decision and returns the
original constructor's normal allocation-failure result after freeing its
unpublished object. The common final free copies the decision under RCU,
deletes the key before the original address is reused, exits RCU, and drops the
decision. Preexisting objects have no side entry and keep their original free
behavior. This implementation uses the existing side-map loader and its
RAM/original-size capacity calculation. A nonpreallocated hash allocates actual
request entries as they arrive. This is per-request state, not a new registry
of kernel versions, an admission check or benchmark tuning.

The candidate changes one existing page-io translation unit through a small
fragment and two hook insertions. The producer selects its four real external
request/completion roots: ext4_init_io_end, ext4_put_io_end,
ext4_put_io_end_defer and ext4_end_io_rsv_work. Existing source_proposal.prepare
uses that frozen image's saved page-io command, shared tools, Native ABI route
and providers. Only this new component version is compiled, under the existing
exception. The missing source-declarations.so name is restored as an alias to
the existing shared binary; it is not built. No image, kernel, Native or tool
build is requested. No guest or application replay is part of this job.

The exact producer CLI is dry-run first, then queued independently with the
existing 12 GiB address-space limit. Source diff, hashes, selected roots,
producer diagnostics and actual ended worker CC/LD/AR counts are retained.
The component's new C frontend/lowering work is reported separately from
image rebuilding. Preparation success does not imply loading or execution.

Completion context entry/restore, nested request inheritance, whole-version
code ownership for a NULL/global decision and final retirement remain open.
The storage service must cover all final frees of its captured requests. It
has not yet been integrated into whole-ext4 private closures or rollback
handoff, and no claim is made that unlinking these four roots would preserve
that coverage. The original lifetime's asynchronous release contexts also
need to be qualified against the decision destructor before publication.
This version is prepared for inspecting that concrete implementation and its
actual lowered references; it is not submitted to a guest yet. Keep all old
2544 OOM/partial results and all previous cohorts unchanged.

Producer2546 failed before emitting bitcode: its existing AST plugin has no
LLVM pass-plugin entry point. The host producer now exposes the declaration
plugin's two roles separately, with its previous default retained. Only this
component invocation selects the restored binary's frontend-only role. The
Clang AST action, selected definitions, saved ABI-types mode and unrelated
init-sections pass stay requested. No binary, optimization pipeline, verifier
or toolchain is changed. Two offline command controls compare both declaration
modes, and the exact dry command now includes the plugin arguments. A corrected
producer continues this unbuilt version; 2546's failed command and log remain.

Producer2547 emitted all four objects. Its constructor BTF has only a forward
declaration for the original type, while the three completion roots have its
full 64-byte layout. The side payload now adds a zero-length array of that
original type as a layout witness. It requests complete type information for
the existing loader's sizing path without storing another original object,
changing request fields or choosing a different map capacity. The intended
side payload remains 16 bytes; actual resulting BTF and sizes are reported
after the producer, not inferred from this declaration. The original four
objects and the failed producer remain preserved as raw results.
