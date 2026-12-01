# Exec ends a sibling call without replacing a surviving file's operations

Successful replacement of a user program image can remove sibling execution while preserving open file descriptions. A new process kernel view must respect the layouts, methods and release callbacks of files that survive exec, rather than treating exec as their retirement.

## What happened

On 2026-10-10 [d61eee6a](https://github.com/eunomia-bpf/ebpfos/commit/d61eee6a) published this native control with four-vCPU/512-MB KVM Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63, GCC/G++ 13.3.0 and QEMU 8.2.2. This lesson reads its evidence; it executes no new guest.

The [sibling-exec prototype](../../experiments/proto/archive/process-versions/pipe-reader-exec/README.md)
ran 24 native KVM cases with ring/linear objects and the reader descriptor's
close-on-exec flag set or cleared. Every original interruptible read unwound
with internal `-ERESTARTSYS`; its thread disappeared and no completion was
reported. All twelve surviving descriptors retained their original object
layout and read method, and the new program image read 32 checked bytes through
each. The twelve flagged descriptors were closed and returned `EBADF`.

The [analysis and 24-row CSV](../../experiments/proto/archive/process-versions/pipe-reader-exec/analysis.md) cite `results/px1-pipe-reader-exec-20261010a/`. Twelve surviving-file payloads match all 384 bytes. Flagged cases call no second read: their zero data/timing fields mean absent operations, not EOF or zero-cost reads. Module totals retain 36 entries, 24 interruptions, 12 successful reads/writes and 24 clean endpoint releases; repeated `run_*` columns are not summed. Trigger-to-image timing includes command delivery, cleanup/loading and client checks; tracing-clock diagnostics and outliers have no established causal relation.

## Root cause

The trap is treating replacement of a user program image as replacement or
retirement of its kernel objects. Exec can remove an in-flight sibling while
leaving the same open file description available to new calls. Choosing a new
kernel implementation for a process at exec must still respect the layouts,
methods and release callbacks owned by those surviving files. In this native
diagnostic, the opposite task selector changed creation policy only; it did
not redirect an installed file's operations.

The source separates the steps. In
[begin_new_exec and de_thread](../../kernel/fs/exec.c), exec kills other threads
and waits for their exit before unsharing the file table and applying
close-on-exec. [zap_other_threads](../../kernel/kernel/signal.c) sends `SIGKILL`
to the siblings; [prepare_to_wait_event](../../kernel/kernel/sched/wait.c)
removes this interruptible wait's entry on a pending signal. Then
[do_close_on_exec](../../kernel/fs/file.c) closes only the flagged descriptors.
A surviving file keeps its installed operations until
[final file release](../../kernel/fs/file_table.c).

Parent dropped every reader alias before exec, held a writer for inspection,
and observed clean wait state at each final reader release. All 24 allocations
were eventually freed and the native module unloaded. An active-body counter
set just before C return is a diagnostic, not a proof of stack quiescence.
The [analysis and CSV](../../experiments/proto/archive/process-versions/pipe-reader-exec/analysis.md)
record timings, retained raw, the tracing-clock diagnostic and limitations.
No eBPF or actual component replacement ran, and the bounded experiment does
not establish global compiled-code retirement or failed-exec behavior.

## Options and trade-offs

Treating exec as a global kernel-object reset simplifies version selection and changes surviving file behavior. Applying close-on-exec only to flagged descriptors and retaining other installed operations preserves Linux at ordinary file-reference cost. A new creation policy can apply to later objects while old objects retain their contracts. Layout migration or method replacement needs complete reference/call and state proofs with more compiler/runtime effort; this control implements neither. [Design P4/P5/P10](../../docs/design.md) requires that distinction; compiled stock acceptance and switching cost remain unmeasured. Failed exec and uninterruptible waits cannot inherit the successful-exec result.

## Decision and rule location

[Design Safety and Per-process kernels](../../docs/design.md) own object binding and retirement. Native Linux owns successful exec's sibling cleanup and descriptor-flag handling; the prototype owns its bounded wait/release observations. [CONTRIBUTING.md](../../CONTRIBUTING.md) owns evidence scope. No product gate or native coexistence rule follows.

## Notice it early

Compare set/cleared close-on-exec flags with an actual sleeping sibling, then inspect old TID disappearance, wait cleanup and surviving method/layout after the new image starts. Observe final file release separately from allocation release. Keep successful and failed exec evidence separate.

## Related lessons

[Process exit and aliases](px1-pipe-reader-exit.md), [signal-time fd lookup](px1-pipe-restart-fd-rebind.md), [sleeping object views](px1-sleeping-pipe-views.md), [publication versus retirement](px1-rcu-publication-retirement.md).

## A process-view descriptor also needs launch-time isolation, 2026-10-16

The [PP launch run](../archive/experiments/pp-process-versions/launch-analysis.md)
extends the descriptor/open-file distinction. `CLONE_FILES` lets separate
processes share one descriptor table: selecting a view with `dup2` before
exec changes the peer's selection too. Direct `dup2(fd, fd)` also preserves
close-on-exec, so a supposedly selected view can disappear during exec.
Native and compiled KVM each reproduce eight requested-policy mismatches
and twelve missing-view attachment refusals at
`results/pp-launch-20261016-01/`.

The RT launch client now unshares the descriptor table before selection and
clears close-on-exec even for the same source/destination. Existing open file
descriptions remain shared: parent-observed file offsets still follow child
seeks while descriptor flags stop leaking. All36 requested policy decisions
and18 shared-alias/18 private-COW checks pass per guest after launch. This
helper is for process entry before threads; it does not migrate existing
objects or provide a general multithreaded task-view switch. All work precedes
the existing bound callback; the ordinary policy path adds no instruction.

## Private descriptor tables do not imply private address spaces, 2026-10-16

The [PP private-entry run/CSVs](../archive/experiments/pp-process-versions/private-analysis.md)
extends the process/object distinction. A CLONE_VM child can have its own
process group and private file table while retaining the parent's mm. Its
mm-wide policy rebind changes the parent's mappings despite the parent's
unchanged selected view. Both native and compiled KVM reproduce six such
parent-policy mismatches at `results/pp-private-20261016-02/`. The earlier
launch diagnostic remains at `results/pp-private-20261016-01/`.

RT's private-component entry now calls stock unshare with CLONE_VM plus
CLONE_FILES. Linux refuses shared address spaces and live thread groups before
copying descriptor tables or selecting a view. It does not copy a shared mm.
All six refused cases preserve parent policy; a leader-with-sibling case also
refuses. PID equal to TID cannot establish a single-threaded process. Read
/proc/thread-self/fdinfo when inspecting a thread's private descriptor table.

Successful exec creates the new mm: two BusyBox groups refuse private entry
before exec and accept it afterward, with eight correct policy requests and
an unchanged parent. The existing FD-only client remains useful to prepare a
view before exec. CLONE_VM launch actors also share libc/TLS state unless it
is separately established; the final fixture serializes launch code until
exec, then runs the policy callers together. This checks entry-time scope,
not future reachability or automatic object migration. Later mm sharing and
live component updates still need their own ownership protocol.

## Successful view updates must retain the selected descriptor policy, 2026-10-17

The [RT PP success-path run/CSVs](../archive/experiments/pp-process-versions/success-flags-analysis.md) catches the complementary close-on-exec error in in-process updates. Process entry deliberately clears FD_CLOEXEC, but an application's later selected-slot flag change must survive an update. The updater saved/restored flags on failure while using dup2 for successful publication, clearing FD_CLOEXEC before apply. Four unwanted selector inheritances per separate pre-fix native/compiled KVM guest become zero with atomic dup3 publication using the saved flag; four deliberately inheritable cases still survive exec. The identical worker runs eight real fork/exec probes and sixteen successful updates per guest. Both versions' existing/new object split/remap results, failed-update waiters and real restore-refusal recovery remain correct. These are cooperating process-view updates on the historical272/230-scheduler replay, not automatic task-entry routing, general exec lifetime proof or new current362 entry coverage. Ordinary policy ELF sections stay byte-identical; no timing study or live migration ran. Existing design and CONTRIBUTING.md remain the rule locations.

The [October20 CLI collision control](../experiments/rt-live/live-views-20261020/stdio-analysis.md) reproduces three failures per KVM arm when stdin/stdout are available to open or pipe. The launcher used dup2 followed by unconditional source closes, so a source already at fd0/1 lost its stream or retained CLOEXEC. Preserve both sources above the standard descriptors before duplicating, then close only surplus descriptors; all four closure combinations pass in both fixed arms. This repairs the userspace test launcher, without changing component selection or verifier checks.
