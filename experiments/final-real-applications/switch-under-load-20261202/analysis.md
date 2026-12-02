# Switching under concurrent application load

RQ4 / paper items 8, 9 and 11. The requested observation is the application
latency and throughput around a machine-wide component selection and restoration,
runtime memory, and the existing version-consistency checks under that load.
No application cohort has been submitted at this preparation step.

## Inputs and comparison

Kernel c6426300d83284b1a41d6fc039ca20944912e017 remains frozen. Both arms
boot inputs/native.bzImage in the existing edit-loop-native tree, as required
by Native versus Native plus the component. The native arm loads no experiment
component. The native-component arm uses the complete original Native package
from job 3417 and the original Native M10 A/B packages. The existing Native
map_create dependency component remains in that arm. There is no kernel,
image, verifier or Native build.

Job 3424 returned 0. Its two client compilations returned 0/0; its AOT
component preparation retained 64 records, including 62 text entries and
64 IR inputs. preparation-3424.json preserves that receipt and output,
including reported source commit 08f0b24c4a01bff9a5eb672794f2339190437ada.
The initial AOT choice was an agent assumption; the task explicitly asks for
Native versus Native plus component. The AOT binding remains recorded but is
not used by this cohort. prepare.py now locates the existing Native package;
it no longer rebinds a component.
This is supporting evidence for the question of what running applications
observe during a switch. Existing 87 ms publication and 4,000-switch records
do not contain this concurrent application time series. Results can supply
application pause distributions and memory deltas, or leave those quantities
unrecorded when the guest/client output is absent. No paper is edited.

The planned component cohort is one guest with PostgreSQL pgbench, Redis SET/GET through
independent redis-benchmark processes, and nginx through wrk. The target is
200 alternating publication/restoration boundaries at 2 s absolute monotonic
deadlines from second 5 through second 403, within a 410 s measured window.
Both boots use four vCPUs, 6144 MiB and the same application client configuration. Requests are assigned by completion
time to transition brackets expanded by 100 ms on both sides, or to the
complement. Overlapping switch windows form a union for pooled statistics;
per-switch rows retain their own denominators. Throughput bins are 100 ms.
Percentiles use the nearest-rank method in config.json. Baseline-selection
periods in the main guest retain the component in memory; the separate Native
boot supplies the no-component memory observation.

## Client observations

prepare.py adds observations to upstream Redis 7.2.5 and wrk 4.2.0 sources in
the existing shared application build trees. Existing source files and
standard client binaries are not overwritten. Only the observed client
translation units and their executable targets are added. Both Native arms
use these same binaries, with pipeline 1. Each thread writes records of at
most 4096 buffered bytes to a shared client log FD. The parent streams that
pipe through gzip; the gzip status and client status are separate observations.

Each completed Redis reply records its upstream first-read latency plus a
separate CLOCK_MONOTONIC completion timestamp and reply error flag. An error
reply preceding the upstream early exit is also logged. Each wrk completed
HTTP response records its original per-connection latency, monotonic completion
timestamp and HTTP status. Neither Redis nor wrk requires FIFO matching
between unrelated connections. A Redis first-read latency is not subtracted
from its completion timestamp to infer a start. PostgreSQL retains pgbench's
own transaction logging; the guest runner still needs the wall/monotonic
clock join.

Redis's existing 250 ms timer checks a shared absolute end timestamp and
stops its event loop. On return the benchmark records issued, finished and
outstanding requests. Samples after the common measured deadline must remain
in raw logs and be separately counted. Connection/read failures and wrk
socket errors remain in the original client outputs. Buffered logs flush
every 100 ms and at normal process exit; abrupt process loss may leave a
tail unexported and must be reported with its observed counts.

## Host preparation records

| Host invocation | Python syntax rc | Redis make -n rc | wrk make -n rc | component entries | text entries | retained IR files | guest boots |
|---|---:|---:|---:|---:|---:|---:|---:|
| 14-dry.sh | 0 | 0 | 0 | 64 | 62 | 64 | 0 |
| 15-dry.sh | 0 | 0 | 0 | 64 | 62 | 64 | 0 |
| 16-record.sh | 0 | 0 | 0 | 64 | 62 | 64 | 0 |

The first two dry-run summaries are recorded above. Subsequent preparation
attempts keep timestamped raw subdirectories under
/workspaces/store/trees/edit-loop-native/raw/switch-under-load-20261202/preparation.
These host observations are not guest measurements. The next queued command
is python3 experiments/final-real-applications/switch-under-load-20261202/prepare.py;
its commit must be pushed before submission.

## Plan review and remaining execution work

A fresh read-only research-experiment-design reviewer checked this plan.
The review identified image-specific component binding, absolute switch
deadlines, a shared client barrier, clock joins, explicit percentile/window
rules, and memory accounting as required execution details. This preparation
step provides the AOT binding and upstream client observations.

The existing M10 checker observes the instrumented filemap_splice_read /
splice_folio_into_pipe pair. Running that existing checker during the same
applications can report its observed operation/mixed/unfinished/loss counts;
it cannot establish that every scheduler operation uses one version. Policy
update counts alone are not operation version checks. The guest adapter reuses the existing A/B packages and controller, followed
by the existing standalone switch_records.py reader. It creates no probe
workload. Its M10 window starts at second 5 and uses 2000 cycles with 20 ms
holds, as in the original 4000-update checks.

## Runner and host preparation

run.py reuses ext4_together.py's application setup, file staging, map_create
dependency wrapper and KVM executor. guest.py supplies the common client
barrier and absolute update schedule through the existing entry_segments
staging/retention/teardown implementation. PostgreSQL uses the default
TPC-B-like transaction (no -S), matching job 3417. Redis SET and GET are
separate standard benchmark processes. All client processes record actual
spawn/completion clocks and return codes.

The frozen source kernel/kernel/ebpfos/kernel_rule.c:111 snapshots each
rule's generation and evaluates its own program; rule_views at line 210
collects all selected views before ebpfos_ptview_compose. The fair and M10
target sets are disjoint. This source observation does not substitute for
the guest's link/update return codes. The generated nginx configuration
uses sendfile on and serves the existing 4096-byte page. M10's actual
complete/mixture/unfinished/loss counts remain to be recorded.

summarize.py retains each client's raw requests, all 100 ms bins, one
percentile row per actual switch window, pooled near/away distributions,
client/gzip statuses, official benchmark output counts, all transition
durations and lateness, and memory fields. PostgreSQL completion clocks
join pgbench wall timestamps to bracketed wall/monotonic samples by linear
interpolation; bracket widths remain in the raw evidence. Requests outside
the common interval remain raw and are separately counted. No missing
latency is filled in.

The memory records distinguish warmed applications before load, M10 loaded
before fair load, loaded graph before first selection, before/after each
of 200 updates, application completion and inventories after restoration.
Native retains 200 corresponding memory/clock boundary observations with
zero policy updates. JIT bytes, ELF SHF_ALLOC code/data, map logical payload
capacity and memlock are separate fields. Fair, M10 A/B and map_create ELF
sizes are recorded separately; shared objects are not summed across packages.

| Host invocation | Arm | Files | Shell rc | vCPUs | MiB | Planned seconds | Guest boots |
|---|---|---:|---:|---:|---:|---:|---:|
| 27-native.sh | native | 1541 | 0 | 4 | 6144 | 410 | 0 |
| 27-native.sh | native-component | 1547 | 0 | 4 | 6144 | 410 | 0 |
| 29-read.sh | native | 1541 | 0 | 4 | 6144 | 410 | 0 |
| 29-read.sh | native-component | 1547 | 0 | 4 | 6144 | 410 | 0 |

The fresh plan reviewer identified graph composition, the actual nginx
sendfile path, clock bracket retention, separate gzip/client statuses,
unfinished operations and memory accounting as execution concerns. The
source and generated-configuration observations above address the setup;
the guest must still supply its actual counts. Compat/trusted execution
supplies isolation, not static verification. Finite M10 observations do
not establish a universal scheduler consistency or callback-inheritance proof.

Next: commit and push these scripts, rebuild only the observed clients for
the streaming FD, pass host prepare-only, then submit one KVM job containing
the single Native memory boot followed by the single Native-plus-component
cohort. Run no second cohort. Keep raw output under the configured persistent
root, and commit the resulting tables after the queued job is resumed.

The 200 publication/restoration durations are policy-update syscall brackets on a resident graph. The initial loader receipt records its separate bootstrap load. Neither duration is an all-CPU quiescent pause measurement; the client traces provide the application observations.

## Cohort submission

Code/configuration f9ef488cd6e49641e606fbe43fa0672255238e7c was pushed before submission. The post-commit host dry run (36-host.sh) returned 0 for Redis/wrk make previews and both guest shell preparations; Native files 1541, Native-plus-component files 1547, four vCPUs and 6144 MiB per boot.

Job 3430 (clients): python3 experiments/final-real-applications/switch-under-load-20261202/prepare.py. Receipt /workspaces/store/queue/job-3430/trials/1796221818402266010/receipt.json. Dependencies [].

Job 3431 (cohort): python3 experiments/final-real-applications/switch-under-load-20261202/run.py. Receipt /workspaces/store/queue/job-3431/trials/1796221821850032388/receipt.json. Dependencies ['3430'].

The KVM job runs exactly one Native memory boot followed by exactly one Native-plus-component cohort. The configured measured windows are 410 seconds each, with 200 main policy updates at two-second absolute deadlines in the component cohort and 4000 M10 updates in its own recorded interval. These are submitted settings, not observed guest results.

## Job 3431 exported records and postprocessing exception

Code/configuration commit f9ef488cd6e49641e606fbe43fa0672255238e7c.
Job 3430 receipt returncode 0. Job 3431 receipt returncode 1; queue start
2026-12-02T14:30:26.050639033Z, end 2026-12-02T15:08:48.028895453Z.
The worker printed execute_returned true for both arms, then the traceback:

    summarize.py:39: with gzip.GzipFile(fileobj=outer) as inner, io.TextIOWrapper(inner) as text:
    AttributeError: 'int' object has no attribute 'startswith'

The caller run.py exited after summarize.py returned 1. result.json and
the decoded M10 summary were absent when these records were collected.

| Exported observation | native | native-component |
|---|---:|---:|
| Scheduled measurement seconds | 410 | 410 |
| Launch / driver returncode | 0 / 0 | 0 / 0 |
| PostgreSQL / nginx / Redis SET / Redis GET returncode | 0 / 0 / 0 / 0 | 0 / 0 / 0 / 0 |
| Client gzip returncode, nginx / Redis SET / Redis GET | 0 / 0 / 0 | 0 / 0 / 0 |
| Main publication / restoration records | 0 / 0 | 100 / 100 |
| Main update returncode 0 | 0 | 200 |
| M10 controller transitions / returncode | absent | 4000 / 0 |
| Memory records | 203 | 406 |
| Request/transaction series files | 7 | 7 |
| Series stored bytes | 59165300 | 64769375 |
| pg_amcheck / nginx byte-check returncode | 0 / 0 | 0 / 0 |
| Redis checked / bad lengths | 50 / 0 | 50 / 0 |
| Redis DBSIZE | 99986 | 99996 |
| Original serial matcher selected lines | 5 | 38 |

[job-3431/windows.csv](job-3431/windows.csv) retains job id and code commit.
The directory also retains both queue receipts, worker traceback, process
outputs, memory tables, all 200 transition rows, original serial matcher
outputs and the UART prefix before WK_HOST_EXPORT_COMPAT. series.csv lists
all 14 compressed raw series paths and byte sizes in the persistent raw
root. Raw paths, result-file presence and stop location are in raw-paths.json.

The serial artifact contains WK_HOST_EXPORT_COMPAT (archive framing on host;
not UART data), then RT_COMPONENT_RESULTS_BEGIN and the archive text.
tools/kvm_guest/memory.py:239 emits that marker. The original matcher
selected one Redis WARNING line per arm and 4/37 archive-text lines after
that marker; the complete selected lines are retained compressed here.
The UART-prefix files retain the Redis warning, RAM export open message,
RT_VIRTIO_BEGIN/END and RT_RAM_OK output. Export metadata reports channel
virtio-serial-file for both arms. No kernel or sysctl change is made.

The remaining command is offline postprocessing of these existing exports.
Neither guest window, application clients, main switches nor M10 control
loop will be run again.

## Offline reader change after job 3431

summarize.py now passes mode='rb' to the inner gzip.GzipFile. Serial
selection skips the host archive block from WK_HOST_EXPORT_COMPAT through
the derived framing end line, then resumes scanning subsequent UART lines.
The original 5/38 selected lines remain in job-3431/. The updated scan of
the same two serial artifacts selected 1/1 lines, both the retained Redis
WARNING text.

Python compilation returned 0. Prefix decoding of each of the 14 existing
double-gzip client files read 3 lines, 42 lines total. These are decoded
prefix-line counts, not complete request denominators. The check's per-file
outputs are retained in job-3431/gzip-mode-prefix-check.json.

The remaining command is summarize.py --out
/workspaces/store/trees/edit-loop-native/raw/switch-under-load-20261202/postprocessing-gzip-mode-20261202.
It reads the same job-3431 exports and writes separate offline metrics,
M10 reader outputs and result.json. It invokes no guest, application client,
component producer or switch controller.

## Offline continuation submission

Job 3433 reads source job 3431. Reader commit e1dfac805325fd24ebfb7e566e247b72f5f1ae5a was pushed before submission. Command: python3 experiments/final-real-applications/switch-under-load-20261202/summarize.py --out /workspaces/store/trees/edit-loop-native/raw/switch-under-load-20261202/postprocessing-gzip-mode-20261202. Receipt: /workspaces/store/queue/job-3433/trials/1796230897667782324/receipt.json. Output: /workspaces/store/trees/edit-loop-native/raw/switch-under-load-20261202/postprocessing-gzip-mode-20261202. Guest boots, application launches and policy updates scheduled by this command: 0, 0, 0.

## Job 3433 output

Job 3433 returned 0 on reader commit e1dfac805325fd24ebfb7e566e247b72f5f1ae5a. Source guest job 3431 used f9ef488cd6e49641e606fbe43fa0672255238e7c. job-3433/ retains its full result.json, worker output, receipt, 100 ms tables, per-switch tables, memory rows and client outputs. Its M10 child returned 1 with ModuleNotFoundError: No module named runtime; its summary is null. That traceback remains in job-3433/m10-reader.log. The reader call now uses the same existing parser as a Python module from the repository root.

## Full tables for jobs 3431 and 3433

[results-3431-3433.md](results-3431-3433.md) records complete latency/throughput, error, publication/restoration, serial and memory tables with source commits. job-3433/ retains all 100 ms and per-switch tables. The original M10 import traceback remains recorded. Offline module-reader job3434 returned0 on 8ee0877ae61a12e37284ea5d46da898e7ad27eac and decoded the same job3431 trace:4000 updates,1223127 complete paired operations,0 mixed,1 orphan outer exit,1 orphan work end,4 CPU loss sum0; its outputs are in job-3434/. No new guest or cohort was run.
