# Host preparation of the high-frequency operation observation

Question: can two entries reached within one real serving operation keep
their selected version through frequent publication/rollback, while peer
tasks and deferred work continue?

Setup: pinned c6426300d83284b1a41d6fc039ca20944912e017 Linux function
definitions. The chosen pair is filemap_splice_read → splice_folio_into_pipe,
called by nginx sendfile on an ext4 file. A/B carry version constants1/2.
The inner is global and noinline in both new source variants. Entry records
name the actual current task, pid/tgid and pipe; outer return records close
that operation. Existing Linux expressions/returns are preserved, with the
requested observation calls added. No task state field is reused as scratch.
Actual emitted/JIT call boundaries remain a producer/guest observation.

| Prepared or tested item | Result | Evidence boundary |
|---|---|---|
|Two versions of both functions|4 committed C fragments|Source preparation only; no object emitted here|
|Existing source producer recipe|Dry-run succeeds|versions.py:build/source_proposal; USECASE runs it|
|Scoped controller|Dry-run succeeds; UAPI function12/version40 bytes|Existing library APIs and actual program IDs; no host BPF syscall|
|Switch schedule|2000 cycles/4000 transitions planned|No transition measured on VERIFY|
|Operation/queue/timer reader|9 focused observation cases pass|Part of133 existing host controls; not KVM evidence|
|Full host controls|133/133 pass in1245 on0080e0e9ae|Existing reader binaries; CC/LD/AR0/0/0|
|Actual mixed operations/peer entries/deferred completions/pauses|Unmeasured|Producer/guest runs belong to USECASE|

The manually invoked checker pairs actual per-task outer/inner events,
retains PID/task identity mismatches and orphan/incomplete records, and
counts mixtures with a nonempty paired-operation denominator. Placement
markers and fork inheritance identify selected/peer/unknown tasks. It
preserves capture loss rather than treating missing observations as zero.
Its CLI requires complete zero-loss per-CPU overrun/commit-overrun/drop
records before capture coverage can be observed; absent stats keep it open.
Events outside the declared window stay in raw output and do not inflate
the measured operation count; in-flight operations/work can close during
the declared drain.

The controller loads neither version nor a new image. Two existing
image-link staging loaders keep A/B alive in disjoint cgroups. The guest
controller reopens their observed IDs, reads actual current BTF targets and
uses the existing two-version kernel-rule API for one selected cgroup.
Two preloaded policies alternate with expected-policy replacement. It
therefore tests4000 policy changes rather than4000 cold component loads.
The fixed-A control uses the same instruments, probes and workloads.

Kernel workqueue/real hrtimer queue/start/end events keep separate generations
and actual completion timestamps. The probe arms100ms ITIMER_REAL/SIGALRM,
so cache-hot serving still exercises deferred expiry. Cancellations and
restarts are separate; userspace's late collection of already-completed AIO
is not counted as a completion after a switch. Scope-owned completions and
the subset owned by a paired operation are distinct counts. Unfinished
selected work leaves coverage open. Callback composition inheritance remains
an explicit open field because timing alone does not record its decision.

Per-transition controller syscall latency and overlapping getpid completion
gaps have separate distributions. Neither is called an all-CPU quiescent
pause; that field stays open pending an actual independent observation.
Interval indexes avoid comparing every operation/probe with every planned
transition. Chronological task/work state is evaluated in event order.

The preliminary static filemap_get_pages choice was replaced before any
VERIFY producer or guest run: private/inlined helper records cannot alone
establish two independently bound entries. The retained final pair still
requires confirmation of its actual two-root emitted call surface. A missing
binding, trace literal, library export or event is returned as its exact run
failure, not silently replaced by another pair or dropped from the report.

Sources, controller/probe, plan and handoff are committed. Host generation,
producer/controller/probe/checker CLI dry runs and all host workers have
CC/LD/AR0/0/0. No image, Native, kernel, loader or producer was built/run by
VERIFY; no pipeline, design or paper was changed. USECASE runs the component
producer and Native/AOT guest arms in its one existing Workspace/image.
This host-preparation step is complete; execution results remain open.


## Phobos producer and first guest attempts

Jobs2350/2351 produced A/B through the existing Source producer, each with
the two bound roots filemap_splice_read and splice_folio_into_pipe. Actual
maps, entry records, objects and before/after disk estimates are retained in
phobos-producer. Their Native image entries are resident at
ffffffff81407ad0 and ffffffff81407de0. Production did not establish loading.
Four actual guest arms2356–2359 used6144MiB/four pinned vCPUs, the ext4
data disk and nginx selected/peer plus PostgreSQL. All failed before policy
selection: both program loads return ENOENT because the new source's
trace_printk_fmt constants were imported as absent Native symbols.
The controller then reports KeyError for splice_folio_into_pipe, with
zero loaded programs. The loader also diagnoses the variadic __trace_bprintk
path. Full guest files, raw load diagnostics and exact job records remain
under phobos-2356 through phobos-2359. No2000-cycle switching denominator,
mixed-operation count or zero-loss success is claimed. The next correctness
work belongs to the existing Source constant/trace import path, with the
frozen image/backend/loader unchanged.

The next source observation renderer uses the frozen image's existing
bpf_trace_vprintk symbol through its actual fixed five-u64 Native wrapper
(BPF_CALL_4;the fifth register is unused). It passes the same event/version
format and a four-u64 task/PID/TGID/pipe array,retaining every requested
observation call and field. This removes the new trace_printk_fmt table
import and variadic Native boundary;it changes no Linux operation statement,
function pair,switch count,probe interval,guest budget or trace-ring size.
Both A/B use the same renderer. Its existing bpf_trace/bpf_trace_printk
event is enabled with the other requested records,because direct Native
invocation does not run the helper-prototype getter's enable work item.
Native symbol inventory and retained post-LTO type independently record
i64(i64,i64,i64,i64,i64),unused formal4. Frozen helper code accepts the
existing %px fields. This is preparation for the actual loader decision,
not a successful guest or mixed-operation denominator.

Updated producers2398/2399 completed in12.36/11.99s. Each emits the same
two distinct roots with text targets requested;A/B retain32,157,291/
32,157,244 logical bytes against0.5GiB per-version estimates. Actual
objects,plans,entry metadata,transport maps,job logs and emitted splice
function symbols are in vprintk-producer. Native/AOT fixed controls
2401/2402 have passed actual generated-script syntax/CLI previews and are
queued at the existing lower priority. The2000-cycle switch commands are
also prepared;actual loading,nonempty operation records and kernel-rule
results remain guest observations. No new mixed-operation denominator is
claimed from production alone.

## will execution,2026-11-24 (RQ4)

The four frozen-parameter runs are now complete. Will-results-20261124.csv
links their actual guest and standalone-report jobs to exact denominators;
each run directory retains raw archive parts, compressed operation/work/
transition rows, receipts and limitations. Native fixed1364's guest succeeds
but its original host summary returns1 for absent diagnostic snapshots;
1369 recovers the summary from the same raw with missing snapshots null.
The remaining guest jobs1372–1374 and readers1371/1375–1377 return0.

| Image/arm | Paired operations | Mixed | Peer entries | Successful updates | Operations spanning update | Cross-update scope work | Unfinished selected work |
|---|---:|---:|---:|---:|---:|---:|---:|
|Native fixed|774870|0|0|0|0|0|93|
|Native switch|816749|0|0|4000|288|5807|96|
|AOT fixed|630265|0|0|0|0|0|120|
|AOT switch|656769|0|0|4000|281|5980|118|

Four-CPU capture loss counters are zero in every arm. Both labels occur in
each switching denominator. The Native prefix example separately observes
an A operation's inner call after the first B update returns, followed by
a new B operation; it remains excluded from the strict window denominator.
All A/B loads are actually trusted2/verified0, with2 entries published and
restored per label and zero errors. Existing144 host controls and the
focused application-image test pass. The operation reader reuses the shared
parallel CPU decoder, retained gzip framing and explicit window markers;
no check runs in the guest or publication path. Additional image CC/LD/AR
and component compilation are0/0/0 and0 during execution.

These are finite observed mixtures and scope entries. Unfinished selected
work, the Native window-prefix censor, missing generic midrun snapshots,
callback composition inheritance and an all-CPU quiescent pause remain
explicit open boundaries. Scope-work timing alone does not close callback
lifetime or decision premises. Policy syscall distributions remain separate
from those open fields. Concurrent census precludes an isolated performance
comparison, and none of these observations is promoted to a proof for all
executions. Item8's four-arm experiment is reported; the ext4 normal census
and repeated held-retirement experiments continue separately.
