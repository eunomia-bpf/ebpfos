# Rebinding a pipe buffer does not rebind an earlier duplicate

A duplicated operation-bearing object owns another stored future call target.
Rebinding its source and completing a grace period do not update that copy,
even when both objects share one page.

## What happened

On 2026-10-10 [42f1a8771](https://github.com/eunomia-bpf/ebpfos/commit/42f1a8771efba427a51daf46c867e253799853b1)
published the actual two-queue comparison. Its
[analysis and CSV](../../experiments/proto/archive/process-versions/tee-operations-rebind/analysis.md)
record native Linux build #63, GCC/G++ 13.3.0, GNU ld 2.42 and QEMU 8.2.2,
four vCPUs/512 MiB, with no product compiler or verifier run.

The [native KVM prototype](../../experiments/proto/archive/process-versions/tee-operations-rebind/README.md)
installed two resident operations tables that count method entries and
delegate to the original Linux methods. It used actual `tee` and actual
pipe reads. Rebinding only the original after duplication left the copy's
old table unchanged in all 24 cases. After native `synchronize_rcu` returned
and a 3 ms hold completed, reads entered 40 old confirm wrappers and 24 old
release wrappers. Old release entry occurred 3.09317–3.19881 ms after grace
completion. Both drain orders exhibit the result.

Rebinding both queues, or rebinding before duplication, routed every later
confirm/release to the new table in the 48 control cases. All 144 pipe
histories matched and all 196,992 seeded bytes returned. File-backed
duplicates observed the source byte mutation; anonymous seeds did not.
Both variants delegate to the same original methods, and wrapper confirms
on anonymous buffers return zero when native Linux has no confirm method.

## Root cause

Linux copies the buffer structure, including its `ops` value, into the
other queue. Page sharing is not sharing of the storage holding that pointer.
A later assignment to one field leaves the other field as a future old-code
call target. A completed grace period accounts for preexisting RCU readers;
it does not overwrite the stored target or prevent a later read from using
it. Effect ownership and rebinding must follow duplication of objects that
carry methods, alongside the original registration.

[Analysis and adjacent CSV](../../experiments/proto/archive/process-versions/tee-operations-rebind/analysis.md)
cover `results/px1-tee-operations-rebind-20261010a/`, 72 cases and 672 control
calls, with compressed raw retained. Tables were edited without concurrent
pipe users and all code remained resident. The control does not establish
atomic publication, compiled eBPF replacement, safe unloading or a general
reclamation protocol; the safety obligations remain in
[the design](../../docs/design.md).

## Options and trade-offs

These runtime choices are inferred from the observed native copies. Editing
only the initial owner and waiting for RCU is simple, but leaves a later
old-method entry reachable. Tracking and rebinding every live stored target
preserves Linux's page sharing and future method calls, with object-copy
discovery and concurrent publication effort. Rebinding before duplication
avoids an old target in these sequential controls, but a real protocol must
close creation races. Keeping old code until every such object is gone
preserves its calls at the cost of retained versions and possibly long waits.
An added per-call copy or native fallback would change the end-state design.
Stock function/type verification remains required for every replacement;
page references do not verify target code or whole-call epochs. The native
timings include observation/syscall/grace costs, so no runtime performance
choice is established. [Design P4/P5, Safety and effect ledger](../../docs/design.md)
require rebound effects and no retired-code use, without a product mechanism
being proved by these resident-table controls.

## Decision and rule location

The existing [design switching/effect obligations](../../docs/design.md) cover copied
method holders as well as entered calls. The
[probe](../../experiments/proto/archive/process-versions/tee-operations-rebind/probe.c) edits only fresh
queues under their mutexes; this is evidence for a runtime obligation, not
implemented concurrent eBPF publication or safe unloading.

## Notice it early

After duplication, record each object's stored table independently of the
shared page count. Log real method entries after grace and drain both orders;
no pre-grace active call is needed for this failure. Preserve old/new get,
confirm and release counts and exact serial insertions. The
[analysis](../../experiments/proto/archive/process-versions/tee-operations-rebind/analysis.md) separates
two repaired parsing views from unchanged raw and measures no steal call.

## Related lessons

[Duplicated-buffer lifetime](px1-tee-pipe-buffer-lifetime.md),
[page references beyond pipes](pipe-page-reference-count-includes-non-pipe-holders.md),
[copies of copies](px1-tee-descendant-retirement.md).
