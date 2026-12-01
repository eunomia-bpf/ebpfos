# Competing whole-image batches caused memory pressure

Owner lanes running their own image-wide batches multiply the memory and disk cost of the same canonical input and compete with the authoritative measurement.

## What happened

The starting lessons name V/P [574e3516](https://github.com/eunomia-bpf/ebpfos/commit/574e3516) and U [92b72088](https://github.com/eunomia-bpf/ebpfos/commit/92b72088) as competing full-run evidence associated with OOM kills. [Implementation lane rules](../../../archive/history/2026-10-25-implementation-before-organization.md) now reserve full runs to WK. The [WK archive](../../../archive/history/2026-10-10-wk-whole-kernel-rounds.md) describes bounded LLVM readers, four-vCPU/4-GiB guests and sequential watcher benchmarks. The OOM attribution is inherited from the original index; this lane has not reproduced the kill.

## Root cause

Inference: each lane optimized its local confidence while paying the global parse/load cost again. Shared host resources made these runs interfere, even when the files were separate.

## Options and trade-offs

Independent full batches simplify local experiments but increase peak RAM, guest count and disk writes. Targeted checks over WK’s affected functions give fast feedback but cannot establish a whole-image delta. One full watcher plus targeted owner checks preserves comparable stock results and leaves resources for differential tests; content-addressed experimental reuse reduces repeated work without changing verifier semantics.

## Decision and rule location

[Implementation Current phase](../../../archive/history/2026-10-25-implementation-before-organization.md) says WK is the only full run. Focused checks cover only touched functions; execution claims require the actual execution records.

## Notice it early

Inspect running image readers and guest launchers before starting a diagnostic. Derive a bounded target set from WK rows and leave the final full-image count to WK.

The [October 11 matching-L1 regression checkpoint/CSV](../../../archive/history/wk-runs/wk-20261011T175901Z-regression-checkpoint.md)
repeats a process-inventory trap: searching all `ps args` text counts the
diagnostic shell containing that same search string as another watcher.
Its publication assertion stops without deleting raw or launching a batch.
The retained shell reproducer and structured `/proc` argv readback under
`results/wk-20261011T175901Z/regression-checkpoint/` distinguish that false
match from the sole real watcher, PID 4042110. The correction changes no
compiler/KVM result and starts no second whole-image run.

TEST repeated the process-inventory trap on November3 while following the
shared rung3 export. A different lane's QEMU exit was mistaken for the
rung3 guest reaching host finalization. A/B remained pending throughout; no
passing execution was inferred. The recorded owner and exact `-kernel` argv
identify the continuing guest correctly. The raw observation is
`results/test-20261103T184002Z/rung3-exact-guest.json`; terminal A/B receipts
remain authoritative. This is a monitoring correction, with no guest replay
or new compiler, verifier or JIT check.

## Related lessons

The [TRAP compression diagnostic/CSV](../../../experiments/p-asm-files/trap-cluster-20261012.md)
repeats the command-text self-match during an interruption: the selector
matched its own bash, so its Python helper also ended with SIGTERM (143).
The intended experiments verifier ended with the same status; raw remained.
Use the recorded process identity for interruption, rather than searching
script text that contains the selector. No watcher or guest was targeted.

[workspace group oom](workspace-group-oom.md), [disk pressure](disk-pressure.md), [zero gain probes](../../../archive/lessons/zero-gain-probes.md).

## Unstarted scoped backlog, October 14

The [22-plan consolidation/CSVs](../../../archive/history/wk-runs/wk-busybox-queue-consolidation-20261014.md) finds that serial scheduling can still defer the useful latest-code measurement behind many obsolete intermediate combinations. None of these 22 plans executed. Their waiting processes are retired while exact plans remain marked superseded; one latest committed compiler/image waits for the active cohort's audited push and retirement. The initial CLI control reproduces an ignored superseded state; nine queue controls, the complete 33-test suite and all 22 actual plan replays pass after the launcher recognizes it. Both active batches keep their pins. The eventual delta is explicitly combined; no isolated intermediate experiment or new admission is invented.

2026-10-18 scheduling recurrence:the whole-image supervisor's compiler key
included receipt reporters and Python tests. Two actual ledger-only commits
changed that key even though source lowering/load inputs did not change.
After the12-hour cadence window,this could schedule redundant inventory work.
The [observed comparison and repair](../../../archive/history/wk-runs/wk-refresh-reporting-20261018/analysis.md)
omit only known reporting/supervision modules and tests,retain the real native
storage rule's invalidation,and recompute an adopted old pin under the same
projection. Eight host methods pass. Only the supervisor is replaced;the
frozen live compiler/KVM continue and P9 recipes/verifier limits stay unchanged.

The same replacement exposed a startup race in the ad-hoc launcher:reading
/proc child argv immediately after Popen can precede exec. Retrying after
that failed assertion left two adopting supervisors,though neither started
a duplicate compiler. The extra owner was terminated and the supervisor now
holds one nonblocking exclusive lease. The corrected restart retains the
Popen handle through readiness and terminates that exact child on failure.
The [adoption receipt and9 host controls](../../../archive/history/wk-runs/wk-refresh-reporting-20261018/analysis.md)
retain the mistake and correction;the original compiler/KVM never stops.

After that census actually completed,the fixed-raw frontier/hint watchers would
remain on its final batch while the sole supervisor started the next epoch.
The [epoch-follow repair and18 controls](../../../archive/history/wk-runs/wk-reporting-epoch-follow-20261018/analysis.md)
follow only a successor with a published batch,include run identity in the
report cursor,and give each hint epoch separate CSV shards. A newly launched
but unpublished census does not erase the completed hint frontier. This
changes reporting only;the one compiler and its content-addressed caches
continue without another full run.

The [October19 accounting cleanup/readback](../../../experiments/eval/agent-evolution-memory-20261018/accounting/analysis.md)
finds a different worker-lifetime failure: the yielded execution session can no
longer be resumed, no cleaner process matches its exact argv, and its output
log is empty. All9 duplicate guest exports and the build still exist. The cause
of disappearance is not established; do not report a completed cleanup or
attribute it to OOM. A detached replacement with file-backed output repeats
the pushed analysis/CSV checks, then retires duplicates and replays the packed
evidence. Raw retirement-worker-loss.json.gz retains the observed refusal and
pre-restart state. Retain an explicit process identity and check actual work,
rather than assuming a yielded execution session remains a durable worker.

The October30 measurement preparation repeated the lost-session case after
instruction interruptions: both controller PIDs and their tool sessions were
gone, with no exit receipts. The first retry overwrote an incomplete native
stage log; it had no completed result and supplies no compiler or KVM verdict.
Measurement retries now retain that stage's old log, command and memory record
before running again. A focused control executes a real host command and
checks both retained output and the new exit receipt. The native preparation
and full test run restart with file-backed output, independent process
sessions and explicit exit records. [Measurement controls](../../../experiments/measure/ladder/runs.csv).

The 07:38 UTC storage restart killed the pending measurement test processes
without an exit receipt. The restored Python environment also lacked pytest.
The first recovery attempt records that setup failure; installing the declared
`requirements-test.txt` restores the test dependencies, and fresh focused
controls pass before the full check restarts through the existing Makefile
lock. Completed native builds and KVM controls are retained. The
[measurement report](../../../experiments/measure/ladder/analysis.md) records the
interruption separately from compiler, verifier and execution outcomes.

A later Workspace start also removed the user-installed test dependencies.
The source-module intake keeps the declared test requirements in the reusable
`/workspaces/measure-inputs/test-python` environment, and focused controls pass
there. Its updated native image passes KVM as well. The remaining lane full
test was cancelled when the operator assigned full-suite runs to the
coordinator; it supplies no completed full-suite verdict.


The completed October 30 startup PIC milestone exposed the opposite cadence
failure: the measurement command skipped a genuinely new image because it
recognized only top-level Done rows, while the all-source parent remained
open. The existing recipe now supplies completed substep names to the same
cadence. Focused controls retain the first failed receipt, permit one attempt
for the new completion, and skip the unchanged declaration. The actual next
native/AOT KVM pair matches BusyBox and virtio stdout/stderr; full-source
compilation remains pending. The [startup milestone report](../../../experiments/measure/rungs/01-minimal/2026-10-30-02/analysis.md)
retains that scope and the first early-boot failure.


2026-10-19 retention recurrence: a following hint reader had moved to the
published successor in memory while its process arguments still named the
older raw corpus. The active-input check correctly refused deletion on
`2850325:argv`. The [restart and refusal evidence](../../../archive/experiments/wk-whole-kernel/open-image/wk-open-image-20261019T194106Z/reader-retention/analysis.md)
retains the actual process arguments and replaces only that owned reader at
the published successor. Do not weaken the reader protection or infer that a
follow flag makes the original path safe to delete. The sole compiler/guest
and all verdicts continue unchanged.

The generic reader repair permits `--follow-current` without a literal raw
argument and chooses only an epoch with a published batch. This avoids a
stale process-argument retention pin;24 host controls retain the unpublished
successor behavior. The guard itself is unchanged.

The [October26 scope preparation and CSVs](../../../archive/experiments/compiler/p-verifier-scope-20261026/current-source/preparation/analysis.md) expose the same resource class inside focused argument readers. Two large readers end with SIGKILL; a completed reader reports a 7,601,944 KiB peak. This record has no host OOM attribution. Parsing retained output finds two truncated bitcode files, which remain raw with their diagnostics. Readers now process at most 256 units per process and reuse only parsed completed files or exact baseline inputs. The affected set comes from real imports, callbacks and event entries, while source closure stays separate. The sole WK census continues; these are option-class comparisons, not another full compiler census.

The W2 completion census repeated the lost-session case: the yielded session
could no longer be resumed and no census controller remained. Its completed
rows and compiler inputs survived. The same run resumes through
`run --resume-compilation`, with file-backed output and an independent process
session; it does not create a second census or repeat completed compilation.
`results/wk-20261029T024158Z/session-interruption.json.gz` retains the observation.
