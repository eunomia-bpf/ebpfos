# A failed exec attempt is not a call or file lifetime boundary

Attempting exec does not itself end entered sibling calls or authorize closing their files. Early native failure leaves the original wait, descriptor and object usable; retiring them on the attempt would change Linux behavior.

## What happened

The 2026-10-10 [7fb90247](https://github.com/eunomia-bpf/ebpfos/commit/7fb90247) commit records the failed-exec control.

The [failed-exec prototype](../../experiments/proto/archive/process-versions/pipe-reader-exec-failure/README.md)
ran 24 native KVM cases: ring/linear objects, a missing pathname or unsupported
executable format, and reader close-on-exec flags set or cleared. Exec returned
`ENOENT` or `ENOEXEC` in child main while its sibling remained asleep in the
original read. Every descriptor flag and object identity remained intact.
All original reads later completed through their first entry with 32 matching
bytes, on the original TID, and zero interrupted waits.

The trap is treating entry into exec as permission to retire old calls or
close their files. These attempts returned before exec's point of no return;
the close-on-exec flag did not close the reader on failure. Removing its wait,
discarding its file, or restarting it merely because exec was attempted would
change the measured Linux behavior. A replacement runtime likewise needs a
commit boundary after which lifetime changes are actually authorized by the
source operation's outcome.

The native source makes that distinction. In
[alloc_bprm and search_binary_handler](../../kernel/fs/exec.c), pathname opening
or format recognition can fail before a new image commits. The
[ELF handler](../../kernel/fs/binfmt_elf.c) checks its magic before
`begin_new_exec`; the fixture has neither ELF magic nor a script interpreter
line. [begin_new_exec](../../kernel/fs/exec.c) sets `point_of_no_return` before
`de_thread` and later close-on-exec processing. The error path in `bprm_execve`
also makes failures past that point fatal rather than ordinary user-space
error returns. This experiment does not make a claim about those later failures
or rollback of all exec preparation effects.

Each worker actually returned to user space and was joined before final reader
close; release callbacks saw clean wait state and all 24 objects were freed.
Native module references retained the code. This bounded check executes no eBPF,
replaces no component and does not prove global code retirement. The
[analysis and CSV](../../experiments/proto/archive/process-versions/pipe-reader-exec-failure/analysis.md)
document raw output, timings and three console-message interleavings repaired
only in the parsing view.

The [24-row CSV and analysis](../../experiments/proto/archive/process-versions/pipe-reader-exec-failure/analysis.md) cite `results/px1-pipe-reader-exec-failure-20261010a/`: Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63, GCC/G++ 13.3.0/GNU ld 2.42, QEMU 8.2.2, four-vCPU/512-MiB KVM. Twelve cases return errno 2 and twelve errno 8. After a 30-ms quiet interval, all 24 original readers return 32 matching bytes (768 total). All waits remain uninterrupted; final close releases all readers cleanly, and writer close frees all allocations. Repeated `run_*` totals describe one run and must not be summed across rows. An empty successful build log is not guest-execution evidence.

## Root cause

The selected pathname and format failures precede native exec's committed sibling termination and close-on-exec processing. The [source paths above](../../kernel/fs/exec.c) and observed persistence establish this narrower boundary, not rollback of every preparation effect or failures after the point of no return. A creation-only task selector does not rebind an existing object's layout. User-space completion and actual thread join add evidence beyond a counter decremented just before C return; that counter alone is not stack quiescence.

## Options and trade-offs

Treating every exec attempt as a switch simplifies lifetime handling but would remove the observed blocked call and close-on-exec file before Linux does. Preserving old ownership until a committed source transition retains Linux behavior and requires outcome-aware cleanup and restart rules. A runtime could model preparation/commit/rollback explicitly, but these two early failures do not validate all such effects. Native module owners and the companion writer keep code/allocation available during this control; removing those pins would require a different retirement experiment. The test executes no eBPF, so it grants no stock admission or replacement proof. Extra protocol analysis is required; measured exec latency is not runtime-switch cost. These choices fit [Design P4/P5/P10 and Safety](../../docs/design.md).

## Decision and rule location

[Design Safety](../../docs/design.md) owns whole-call epochs, restart and rollback; the [prototype analysis](../../experiments/proto/archive/process-versions/pipe-reader-exec-failure/analysis.md) owns this native failed-transition observation. No compiled runtime or per-process view policy is implemented by the task-name selector. The successful-exec control remains a separate lesson and cannot supply evidence for every failed-exec path.

## Notice it early

Record the actual errno and whether failure occurs before commitment. Check the original TID, wait, entry count and descriptor flag after failure, then require the original call to complete and join before claiming unwind. Preserve the complete console: mouse, watchdog and TSC messages split three measured rows here, and only their observed shapes are removed in the parsing view. No cells are supplied from expected values. The [analysis](../../experiments/proto/archive/process-versions/pipe-reader-exec-failure/analysis.md) retains those messages and unexplained timing extremes; the full read interval includes the imposed quiet delay.

## Related lessons

[Successful exec](px1-pipe-reader-exec.md), [exit and retained file aliases](px1-pipe-reader-exit.md), [in-flight descriptor rebinding](px1-pipe-inflight-fd-rebind.md), [outcome selection](result-outcome-column-selection.md), [queued socket ownership](scm-rights-lifetimes.md#px1-scm-rights-queued-file).
