# Process death does not release a file retained by another process

A dying task can leave its wait and entered call while an inherited file alias in another process keeps the endpoint, operations and release callback alive. Process death alone therefore cannot authorize object or code retirement.

## What happened

On 2026-10-10 [40ce4b2e](https://github.com/eunomia-bpf/ebpfos/commit/40ce4b2e) published this native control: four-vCPU/512-MB KVM Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63, GCC/G++ 13.3.0 and QEMU 8.2.2. This lesson reviews the retained run rather than rerunning it.

The [blocked-reader exit prototype](../../experiments/proto/archive/process-versions/pipe-reader-exit/README.md)
ran 24 native KVM cases with ring and linear objects: a sibling's `exit_group`
or parent `SIGKILL`, with and without a parent reader alias. All waits unwound
with internal `-ERESTARTSYS`, leaving zero read bodies, waiters and registered
wait entries at reap. No read result reached user space. Reader-file release
had occurred in the twelve cases without an alias; in the other twelve it
waited for parent close. Every reader release observed clean wait state.

The [analysis and 24-row CSV](../../experiments/proto/archive/process-versions/pipe-reader-exit/analysis.md) cite `results/px1-pipe-reader-exit-20261010a/`. All 24 interrupted attempts have no successful read/write result; zero successful-read counters do not mean no read slept. Eleven repeated module-wide `run_*` columns are not summed. Twelve exits return status `17 << 8`; twelve deaths report SIGKILL. Timing includes scheduling, both threads' cleanup and reap, with retained outliers and no isolated retirement bound. A pre-module clock diagnostic has no established causal link to those timings.

## Root cause

The trap is treating process death as object or component retirement. An
inherited descriptor in another process still owns the same open file
description. Cleanup of the dying task's wait does not remove that reference.
This prototype also retained a writer endpoint for inspection; object
allocation survived reader release until the writer was closed. All 24
allocations were eventually freed.

The native source explains the separate steps:
[prepare_to_wait_event](../../kernel/kernel/sched/wait.c) detaches the wait
entry when a signal is pending and returns `-ERESTARTSYS`;
[ksys_read](../../kernel/fs/read_write.c) retains the selected file around
`vfs_read`; [do_group_exit and do_exit](../../kernel/kernel/exit.c) kill sibling
threads and perform file/task-work cleanup; and
[__fput](../../kernel/fs/file_table.c) calls the file's release method on its
last reference, then drops its operations reference. An active-body counter
set just before return is only a diagnostic, not a stack-quiescence proof.

## Options and trade-offs

Using reap as a universal retirement point is simple and omits surviving file owners. Retaining endpoint/code references until final file release preserves Linux lifetime semantics, at state/reference bookkeeping cost and possibly delayed retirement. Allocation remains until the writer also closes in this control. Forced alias closure or redirection would change the source contract; migration/rebinding needs additional runtime proof and effort. Source-faithful lifetime accounting fits [Design P4/P5/P10](../../docs/design.md), but this native test supplies no compiled stock admission or performance comparison. An active-body counter reaching zero is not a stack-return proof.

## Decision and rule location

For switching, retain the code needed by entered calls, surviving files and
their release callbacks until those owners have finished. Exit cannot serve
as a universal substitute for those lifetimes. The bounded run studies
interruptible native waits and native module ownership; it executes no eBPF
and does not establish global compiled-code retirement. See the
[analysis and CSV](../../experiments/proto/archive/process-versions/pipe-reader-exit/analysis.md) for
raw evidence, timings, the clock diagnostic and limitations.

[Design Safety](../../docs/design.md) owns calls, effect owners and retirement; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns bounded execution evidence. The native prototype owns endpoint-release and wait-state observations; no product coexistence mechanism or gate is added.

## Notice it early

Compare fatal exit with and without an inherited alias, and inspect both wait cleanup and final endpoint release. Retain a separate allocation owner while inspecting it. Distinguish no user result, interrupted attempts, successful reads and release callbacks; do not infer full quiescence from a counter decremented before C return.

## Related lessons

[Successful exec](px1-pipe-reader-exec.md), [entered-read binding](px1-pipe-inflight-fd-rebind.md), [sleeping object views](px1-sleeping-pipe-views.md), [publication versus retirement](px1-rcu-publication-retirement.md).
