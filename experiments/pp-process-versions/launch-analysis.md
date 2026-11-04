# Select a process view independently before exec, 2026-10-16

RT's C launch client now makes the caller's descriptor table private before
selecting a published view, and clears close-on-exec when source and selected
descriptors are already equal. PP's ordinary BusyBox launch path uses it.
This runs once at process entry, before threads; it adds no policy-call work.
Other open file descriptions stay shared. No kernel change is needed.

Separate native/compiled four-vCPU/2GiB KVM guests reproduce both old-client
failures and pass the corrected launch path. Raw:
`results/pp-launch-20261016-01/`.
[Outcomes](../../archive/experiments/pp-process-versions/launch-data/launch-outcomes.csv),
[requests](../../archive/experiments/pp-process-versions/launch-data/launch-policies.csv).

| Per guest | Direct dup2 control (mode0) | RT launch helper (mode1) |
|---|---:|---:|
| BusyBox exec process groups | 9 | 9 |
| Real split-decision requests | 24 | 36 |
| Results differing from requested policy | 8 | 0 |
| Attachments refused after selected fd closes at exec | 12 | 0 |
| Shared-alias / private-COW checks | 12 / 12 | 18 / 18 |
| Timed callback calls | 786,432 | 1,179,648 |

Three rounds create two process groups with `CLONE_FILES` and distinct
requested versions, choosing among denial, unconditional allowance and the
typed VMA-field policy. Both select before either execs BusyBox. Direct dup2
leaves both with the last group's view. The misdirected group has eight wrong
results and four that match both versions; the other group's twelve requests
already use its requested version.
The helper's groups keep their requested versions for every shared/private
mapping and aligned/unaligned address. Both mappings exist before either
group begins its calls. All launched workers run as UID/GID1000 with no capabilities.
[Process identities](../../archive/experiments/pp-process-versions/launch-data/launch-identities.csv).

Child changes to a sentinel descriptor flag first demonstrate actual table
sharing. After helper entry, those flag changes stop reaching the parent,
while child seeks still move the parent's shared open-file position. This
checks descriptor-table isolation without copying the file object.
[File observations](../../archive/experiments/pp-process-versions/launch-data/launch-files.csv).
Three additional single-group execs per mode test a selected descriptor that
already has close-on-exec set: dup2(fd,fd) leaves it set; the helper clears it.
The twelve old-client missing-view cases execute no policy call and receive
no timing sample. This tests successful exec, not failed-exec rollback.

The launch client uses the existing verified RT manager to publish views.
The three policy graphs freshly verify at6,8 and18 processed instructions,
with two functions each. [Programs](../../archive/experiments/pp-process-versions/launch-data/launch-programs.csv).
All272 retained shared RT bindings, including230 scheduler functions, remain
active during launch and restore.2,062 entry-byte checks pass;41 complete
compiled BusyBox blocks equal native. The earlier two-export,96-update/776-
request concurrent workload,24 fork children/216 decisions/48 independent mm
updates,64MiB alias comparison and field-policy cases also pass. This is the
retained272 cohort, not later RT arrivals or272 observed function executions.
[Shared runtime](../../archive/experiments/pp-process-versions/launch-data/shared-runtime.csv).

Helper-mode callback-plus-loop medians are2.148–2.744ns/call compiled,
versus2.754–3.369ns native. The field policy's private unaligned/aligned cells
are2.451/2.441ns compiled versus3.369/3.369ns native; shared cells are
2.441/2.744ns versus3.037/3.057ns. Each cell has96 windows of1,024 calls
through one loaded copy per version. Selection, descriptor copying, exec and
mm locking precede the timer. These are window averages, not syscall costs,
individual-call tails or causal speedups. Other lanes share the host.
Helper-mode native/compiled maxima are234.400/27.286ns per call; all windows
and control-mode tails remain in [samples](../../archive/experiments/pp-process-versions/launch-data/launch-samples.csv) and
[costs](../../archive/experiments/pp-process-versions/launch-data/launch-costs.csv).

The entire image, all272 shared objects/bitcode/write tables/native sites
and the60-byte ordinary caller prefix remain identical to the preceding
PP export run. No added version-selection instruction, verifier/JIT/budget
change, Linux-function recompilation or whole-image batch.
[Reuse](../../archive/experiments/pp-process-versions/launch-data/reuse.csv). Image:
`results/pp-export-image-20261016-02/`; prepared inputs:
`results/pp-export-integration-20261016-01/`.
Tools remain GCC13.3, Clang/LLVM18.1.3 and retained Linux7.1.8 #6 with its
inherited2,048-subprogram/million-instruction limits. `launch_report.py`
reproduces32 generated CSVs from the raw run; [attempts](../../archive/experiments/pp-process-versions/launch-data/attempts.csv)
retains the two guest outcomes. The existing [exec lesson](../../archive/lessons/px1-pipe-reader-exec.md)
records the descriptor-table/open-file distinction.

This is a userspace process-launch client using stock Linux descriptor
operations and verified view publication. Native VMA attachment/rebinding
remains experimental. General task-entry routing, live multithreaded view
changes, larger private components, layout migration and suspended-stack
retirement remain open.

After evidence commit `6f16aad0c` was pushed, the owned build tree was
removed: 285,200,384 allocated bytes (272.0MiB), with no
live process references. [Retirement](../../archive/experiments/pp-process-versions/launch-data/build-retirement.csv)
records the deletion. Raw guest output, exact sources/binaries and borrowed
image inputs remain; concurrent source edits were untouched.
