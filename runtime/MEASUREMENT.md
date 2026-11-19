# Measure work through the named link interface

`runtime/link/host/function_measure.cpp` is a client of the resident command interface. It owns
no linker, verifier, entry adapter or policy. Use the same controller, manager,
ready catalog and running image as named linking.

Build the client through the shared builder:

```python
from pathlib import Path
import sys
from runtime.measure.measurement_build import build_measurement
build_measurement(Path("BUILD"), Path("RECEIPTS"))
```

Run it inside the guest, keeping `/output` available for receipts:

```sh
BUILD/function-measure CONTROLLER CATALOG MANAGER /output resident PLAN
```

Replace `resident` with `native` for a separate oracle with no controller,
objects or entry bindings loaded. A plan contains arbitrary catalog names
and executable argument vectors:

```json
{
  "functions": ["__x64_sys_munmap"],
  "rounds": 4,
  "samples": 4,
  "warmups": 1,
  "workloads": [
    {"name": "application", "argv": ["/workload", "@OUTPUT@"]}
  ]
}
```

`@OUTPUT@` is replaced with a unique per-job output prefix. `@JOB@` supplies
its basename (`job-N`) for applications with their own output naming. A task
workload may specify `peer_argv` alongside `native_peer`: both processes receive
the same job tag for rendezvous, and distinct `@OUTPUT@` prefixes. Omit it to
run the same argv in the native sibling. This supports co-running applications
with different client roles without an extra guest runner. Commands execute
directly through `execv`; no shell parsing or function-specific adapter is used.
The client initially pins itself and selected children to CPU0; a native sibling starts on CPU1. Workloads may explicitly change their own affinity. Cold verification/link and
restoration precede measured rounds. Every round runs native, linked and native
phases with identical argv, recording warmups separately. Native neighbors
retain the same loaded controller and program bodies. Refusals or incomplete
active sets stop the run; a successful application exit alone cannot turn a
failed link into a compiled timing sample. EOF invokes the service's existing
restoration and descriptor close.

`measurement-jobs.csv` records complete subprocess walls and return status.
`command-times.csv` records complete cold/warm command walls, including IPC,
verification where applicable and journaling. Both default to CLOCK_MONOTONIC_RAW.
Set plan `"clock": "CLOCK_MONOTONIC"` when matching ordinary kernel-call
windows timed by bpf_ktime_get_ns. The reader requires the selected clock in
every actual job, command and summary; timing sources are never mixed.
Application-owned inner timing tables may be retained separately. Command
walls are not isolated switch pauses, and syscall/application measurements
are not an ordinary inner-function binding price. Probe-free and observed
arms stay separate. The default scope is global; task selection is described below.

For cold task-selection timing, the existing entry builder accepts
`--measure-task-select`. Its optional manager map brackets the selection kfunc
with `bpf_ktime_get_ns` and records a separate consecutive-clock control.
Use plan `CLOCK_MONOTONIC`; the client exports `RT_MEASURE_CLOCK` to workload
children so application windows can use that same clock. The reader emits
`measurement-kernel-selections.csv` and `measurement-kernel-selection-costs.csv`
only when observations exist. Failed or unobserved selections receive no
successful cost. These instrumented spans include timing overhead; do not
subtract the clock control or label the result a global pause or ordinary-call
price. The API wall also includes observation-map reads outside this span.
The default manager instructions remain unchanged without the flag.
[Four-arm KVM measurement](../experiments/eval/task-select-timing/analysis.md)
retains kernel spans, API walls and application windows separately.

For global entry switching, `--measure-function-switch` adds the analogous
cold manager map around `bpf_ebpfos_function_entries_switch`. The named service
exports `switch-kernel-times.csv`; the common reader separates publication,
restoration and native no-op costs in `measurement-kernel-switch-costs.csv`.
Actual from/to operands, result and a before/after sequence distinguish a fresh
observation from a stale map value. The bracket excludes the preceding state
query and subsequent recovery attempt. It includes the kfunc's own checks,
draining and patching, plus clock overhead and possible descheduling. It is
neither an isolated global pause nor an ordinary-call cost. Untimed managers
keep their original instructions; observations belong to separate timing arms.

The common reader `python3 tools/rt.py measure report --raw RAW --out TABLES` consumes the
standard `component_run.guest` output under `RAW/kvm/` and the exact plan from
`RAW/consumed-inputs.zip` member `build/plan.json`. It checks actual clocks,
job counts/results, acknowledged active sets and entry-byte receipts, then
extracts paired application and command-cost tables. Workload-specific
differential checks remain in the workload reader.

Long extracts are numbered `NAME-01.csv`, `NAME-02.csv`, and so on, each at
most 1 MB. Small extracts keep `NAME.csv`. `runtime.measure.measurement.table_rows`
reads either representation in row order; the compressed raw retains all rows.
When an extraction changes, its complete previous CSV table moves into
`NAME-previous/001/`, then `002/`, and so on. This includes pages replaced
at the same filename and pages left over by a shorter extraction. Current
readers use only the top-level table; prior result pages are retained.

[First real KVM use and bounded costs](../experiments/eval/named-measure/analysis.md):
the already-linked munmap entry, unchanged libsodium and a syscall control.
This adds no linked original, verifier rule or execution runtime on the call path.

The shared CLI builds and executes the complete fixed four-arm measurement:

```sh
python3 tools/rt.py measure build --work BUILD --out RECEIPTS
python3 tools/rt.py measure run --plan SESSION.json --work BUILD --out RAW
python3 tools/rt.py measure report --raw RAW --out TABLES
```

A session plan uses the same named controller,manager andcatalog as linking:

```json
{
  "image": "/existing/kernel/bzImage",
  "files": {
    "function-link": "controller",
    "manager.o": "manager.o",
    "catalog.json": "catalog.json",
    "plan.json": "workloads.json",
    "workload": "workload"
  },
  "controller": "function-link",
  "manager": "manager.o",
  "catalog": "catalog.json",
  "measurement": "plan.json"
}
```

Add every object andfield-authority file named by the guest catalog to `files`.
Host paths resolve against the session plan. If `function-measure` isabsent,
the shared builder supplies it. Optional `count_environment` configures the
named service's existing removable observer in the counted arm only;it adds
no observation to pricing. The fixed order isnative-before,counted,priced,
native-after. Four vCPUs and2048MiB are the existing default. Retained inputs,
clock checks,real guest return statuses andcompressed outputs feed the common
reader. It rejects changed consumed files between separately invoked arms.
The caller supplies workload-specific functional checks andpublication.

[Shared-framework KVM repeat](../experiments/eval/framework-measurement/analysis.md)
retains the exact compiled client andsource bodies;it adds no newly linked name.

To compare a retained original with an agent proposal, supply explicit named
phases. Each catalog is an offer to the same public link service:

```json
{
  "phases": [
    {"name": "native"},
    {"name": "original", "catalog": "/original.json"},
    {"name": "native"},
    {"name": "proposal", "catalog": "/proposal.json"},
    {"name": "native"}
  ],
  "reverse_rounds": true,
  "evolution": {
    "proposal": "proposal", "reference": "original", "workload": "application",
    "future_jobs": 100, "minimum_gain": 0.05, "minimum_win_fraction": 0.75,
    "known_cost_file": "/known-cost.ns"
  }
}
```

These keys extend the usual `functions`, `rounds`, `samples`, `warmups` and
`workloads` plan. Odd rounds reverse the complete phase list. All actual
candidate offers are preflighted before sampling; a repeated offer creates a
new verified candidate through the service. Its cost is reported as verification,
materialization and linking, never as a warm cached selection.

The optional decision compares each proposal sample with the faster native
sample at the same repeat index in that round and the unchanged reference.
It requires the configured gain and fraction of wins, plus projected savings
on the fixed future horizon greater than the supplied known preparation cost
and all guest time from preflight through decision. It then executes those
future jobs under the actual accepted selection and restores native. Native
or observer arms always choose native for future jobs. The runner sets
`RT_MEASURE_OBSERVED=1` automatically in an evolution study's counted arm. Known costs are nonnegative durations from the selected clock, not
absolute timestamps across machines. Historical preparation and any excluded
boot/transport costs must remain explicit; this is a measured lower bound.
The client records `measurement-decision.csv`; the reader recomputes the
criterion and checks every future job's acknowledged selection.

[Real application migration and limits](../experiments/eval/framework-evolution/analysis.md)
retains the original/proposed memory bodies and an unchanged real library client.
This global experiment adds no independently admitted original, new linked name,
or per-process compatibility result. Functional workload checks and native-entry
byte decoding accompany the generic measurement tables.

Set workload-plan `"scope":"task"` to measure the existing caller-task service.
Its current backend selects actual, unaliased syscall-table exports. A helper
that is globally linked may still be unavailable in task scope: the retained
`is_mergeable_anon_vma` trial loads its object, then refuses cold linking because
the native function is outside that table. No candidate workload or pricing arm
runs after that refusal. [Evidence and limits](../experiments/eval/framework-task-crypto/analysis.md).
The client sends workloads through its public `exec` operation,so the service's
forked children inherit the selected immutable view. It never selects a view in
the measurement client itself. `"native_peer":true` concurrently launches the
same argv from that unselected client on CPU1;selected jobs stay on CPU0. The
native-only boots fork both groups without a service. Adjacent native phases
in a resident boot use the same exec/RPC/drain transport as compiled phases.
Outer RPC walls and application-owned inner timers remain different metrics.

Task job receipts record the actual exec PID;the service acknowledges successful
exit and descendant draining. The removable common entry observer optionally
exports `call-counts-pid.csv` as well as its legacy aggregate counts. Its PID
map shares counters across loaded copies,with atomic increments across CPUs.
The reader sums threads by TGID,requires agreement with aggregate counts,and
checks that native-phase jobs and unselected peers have no compiled hits. The
counted-arm check runs before pricing. Native and priced arms attach no observer.
Old observer objects without the PID map retain aggregate-only behavior;they
cannot establish this task-isolation measurement.

For a long task study that recycles Linux PIDs, set `"job_counts": true` in
the workload plan. In the counted resident arm, the unselected measurement
client snapshots the observer's CPU and PID counters before launching either
process and after both owned trees drain. It writes `job-N-counts.json` with
positive deltas, the actual job number and an enclosing interval in the chosen
clock. Maps are never reset. The loader exports its actual counter-map IDs in
`server/sample-maps.csv`; the client opens those maps read-only and checks
their shapes. Kernel map-info names can be empty even when the ELF maps have
names, so they are not used to distinguish equally shaped maps.

The reader requires ordered, disjoint job intervals, CPU/PID agreement, the
offered execution version, and zero compiled root calls in native phases or
the unselected sibling. Other descendant calls remain separate from root
credit. End-of-run counters still reconcile across CPUs and PIDs. Without
this option the legacy counted reader continues to refuse ambiguous reused
root PIDs. Priced/native arms have exec and peer receipts but no call
observations. These snapshots run outside the priced call path and do not
measure binding overhead. The [credential-service counted control](../experiments/eval/accounting-service-agent-20261019/analysis.md)
checks 5,504 job intervals across 76 recycled root PIDs; its EOF and interval
totals agree, while the earlier PID-only control remains refused.

Build that observer through the shared builder,or include it with the client:

```sh
python3 tools/rt.py measure build --work BUILD --out RECEIPTS --observer-sdk SDK/kernel-source
```

Task cost tables separate actual restoration from native noops;all include
complete API/IPC/journal walls. Each supplied catalog still triggers real
verification/materialization. [Task-scoped application trial](../experiments/eval/framework-task-evolution/analysis.md)
retains one generated guarded mmap proposal,SQLite jobs,a co-running native peer,
actual PID membership and rejection-controlled future work. It adds no original
linked name or general shared-state compatibility result.

For a single unchanged task candidate, set `"resident_reuse": true` and omit
explicit `phases` and `evolution`. Cold preflight verifies and links once, then
unlinks. Each measured compiled phase uses the existing public `rollback`
operation to select that saved resident view; its following native phase
unlinks again. The reader checks the same candidate bindings throughout and
reports `resident_select` separately from `verify_materialize_link`, restoration
and native noops. These are complete API/IPC/journal walls, not isolated pause
or binding-only cost. Multiple proposed versions require explicit version
selection and are refused by this measurement mode.

For task or global evolution with explicit catalog phases, set `"resident_versions": true`.
Preflight offers each catalog normally and retains its actual candidate numbers.
Subsequent phases use the named service's existing `link` request with a
`"candidates": {"function_name": candidate_number}` object instead of a catalog.
The service accepts only its already verified candidates for the requested
native symbol. Task selection composes a view with the existing kernel operation;
global selection switches the retained entry journal to the requested logical
version. Both retain their existing recovery path. Program leases remain owned by
the service; there is no new verifier, JIT or code cache. This mode also supports
the fixed evolution decision and future jobs. The reader checks each phase
against its real preflight binding and labels `resident_compose_select` (task)
or `resident_entry_select` (global) separately from catalog offers. These
include selection and IPC/journal, with no fresh program load. They are not
isolated switching pauses or ordinary-call costs. Global candidate numbers
start at one; task candidate numbers may start at zero. Always use the numbers
returned by that service's preflight, rather than carrying them across sessions.

Stock function-graph event readback is available through
`runtime.link.kernel_trace.report_switch_trace(boot, events, cpus)`. The caller
supplies public-libtraceevent-decoded per-CPU rows with `cpu`, `event_ns`,
`event` (entry/return), `pid`, `function_ip` and `depth`, plus the actual guest
formats, symbols, trace clock, loss counters and command table. The cold
switch reader pairs raw monotonic endpoints and reports stock stop-machine
spans and common CPU-stopper residence separately from API wall time.
Function-graph pretty durations use a different local clock even when the
trace clock is mono and cannot reconstruct matched mono endpoints. The
[real run and capture/decoder](../experiments/eval/entry-switch-trace/analysis.md)
retain that refusal, actual record-loss checks and tracing overhead. This is
optional measurement, with no change to the ordinary linked call path.
