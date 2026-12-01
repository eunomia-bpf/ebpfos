# Publishing a binding is not retiring the old version

The recorded failure or scope limit shows why publishing a binding is not retiring the old version.

## What happened

On 2026-10-10 the prototype/archive workstream recorded the following evidence. These are its reported observations; this lessons workstream did not rerun the experiment.

Four-vCPU native KVM measurements put entry publication at 30–250 ns and
RCU retirement at 35.89–207.75 ms (32 replacements under four-thread load).
Zero mixed markers and zero calls after retirement were observed in
60,650,745 calls. Raw: `results/px1-rcu-20261010c/console.log.gz`.

The ordinary-call control contains RCU read-side operations and an indirect
binding; it cannot substantiate the zero-per-call-cost direct binding in
`docs/design.md` (Safety and Performance). Host timing noise also overwhelms
a precise overhead estimate. The experiment distinguishes publication from
retirement, and bounded observations from a protocol proof.

The [compiled helper replacement prototype](../experiments/proto/archive/runtime/active-helper-rebind/analysis.md)
on 2026-10-11 distinguishes a live caller from its mutable callee entry.
All 16 stock `freplace` changes between two helper calls produce mixed versions,
matching 16 native Linux static-call cases. All 16 changes after caller return
preserve one version; all following calls select the new helper. RCU protection
around the caller does not freeze that binding. Both code objects remain loaded,
so this tests whole-call consistency rather than unloading. Raw:
`results/proto-active-helper-rebind-20261011-04/`; the linked analysis/CSVs retain
earlier return rejection, partial execution and preparation failure.

## Root cause

Inference: publishing a new pointer and waiting until no old reader can execute are different events.

## Options and trade-offs

RCU supplies a useful native retirement baseline with read-side cost and long noisy waits. Direct compiled binding can avoid ordinary lookups/counters, but needs complete quiescence and context proof. This is more runtime/discovery effort under P5/P6; finite native calls do not prove arbitrary schedules or stock eBPF switching.

## Decision and rule location

The existing rule remains in [CONTRIBUTING.md](../../CONTRIBUTING.md) (honest evidence and prototype scope) and [design.md](../../docs/design.md) (the relevant compilation, context, switching or performance property). The implementation detail above fixes or limits this diagnostic; it adds no admission policy.

Prototype work is listed in [implementation.md](../../docs/implementation.md); native/host controls do not establish compiled component execution.

## Notice it early

Measure publication and final retirement separately, including sleeping and interrupted readers.

## Related lessons

[px1 direct binding retirement cost](px1-direct-binding-retirement-cost.md), [effect ledger retirement](effect-ledger-retirement.md).

## A compiled real entry separates publication from callback drain, October 14

The [real BusyBox entry switch/CSVs](../archive/experiments/rt-component-runtime/rseq-entry/switch-analysis.md)
now measures verified compiled policy updating an actual native tracing link.
Each of eight old callbacks is held before its unchanged direct source call;
new-version calls complete while it is held, but synchronous update does not
return. All old first/last markers agree. Compiled C commits its epoch after
L1's entry/execution/return grace periods, with no hot-call journal lookup.
The median observed publication is2.052 ms versus258.813 ms full update return.
All512 explicit results and eight BusyBox outputs match separate native Linux.
Forty invalid/stale updates preserve complete bindings. Ordinary timings are
instrumented and cannot isolate switching overhead.

The target is specifically the RSEQ-disabled nonzero-return syscall stub;
stock fmod_ret suppresses its native body under a checked whole return domain.
Both source versions remain loaded through the trials. Callback quiescence
and no observed post-return old calls do not measure physical code free,
sleepable/device/saved-callback closure or layout migration. A stable syscall
exit tracepoint supplies conservation because replacing a trampoline image
may deliberately skip its own fexit callback. This extends compiled real-entry
evidence without promoting the earlier native prototype or bounded calls to
a general reclamation proof. Raw final: `results/rt-rseq-switch-20261014-06/`.

October24 [entry-journal retirement/CSV](../experiments/v-linking/native-generations-20261024/retirement.md): an RCU-tasks grace period does not exclude a sleeping module frame. Follow-up KVM runs also find that a reliable stack walk can refuse the manager’s own BPF frame and that an unrelated running task can stall retries. The same journal’s native ioctl shares all retirement checks; per-CPU snapshots inspect running stacks and scheduler locks protect sleeping stacks. The corrected control identifies the held old frame with EADDRINUSE, preserves its return, then retires and unloads all eight modules. This bounded native fixture does not prove general kernel task transitions or retirement of escaped BPF callbacks.

October24 [real Linux inline unit/CSV](../experiments/v-linking/linux-inline-unit-20261024/analysis.md): the preemptible canonical image refused retirement on every retry because the shared relinker hard-coded objtool flags and omitted the saved --orc option. Boot still completed, but warned that its empty unwind tables disabled the unwinder; stock reliable walks failed for every observed task. Replaying the configured final objtool command restores real ORC tables and four module unloads. A proposed scheduling-stop retry did not help and was removed; kernel lifetime rules stay unchanged. The shared native-module builder also leaves delayed LTO/IBT objtool processing to ordinary Kbuild. The linked raw retains both failed runs, the read-only stack diagnostic and the successful native/held-frame controls.

October24 [task boundary/CSV](../experiments/v-linking/task-boundary-20261024/analysis.md): publish queued syscall views from the actual return-to-user notify path, after task work and every old syscall frame return; general task-work callbacks can also run inside syscalls. Cancellation and fault revocation release incoming leases, and fork inherits only the active view. KVM preserves an old nested sleeping call and retires all five graphs. Program-ID disappearance precedes deferred module unpinning: the unload check must retain and report ordinary retry results rather than treating the first EWOULDBLOCK as a failed drain.

October26 [combined object and class journal steps/CSVs](../archive/experiments/rt-linking/object-scheduler-20261026/analysis.md): the library passes, but the first command replay returns EBUSY while unlinking the deadline journal; cleanup then waits until the paused object clients exhaust their release handshakes. The original reply does not distinguish restore from audit. Keep that failed boot, rather than treating the earlier library result as command evidence. The controller now reports the unlink substep and audit attempts, and an optional bounded cold wait repeats the complete kernel retirement audit only after EBUSY. A detected old frame (EADDRINUSE), unsupported audit or other error still refuses immediately; the default remains one attempt. All six new host controls cover those outcomes. Both complete replays subsequently pass; the command records one busy fair-journal audit followed by a successful repeated audit. The earlier failure remains distinct and retained. This changes no version body, kernel audit, verifier budget or call-path operation.

The [V operations-map execution and CSVs](../../experiments/v-linking/operations-entry-20261027/analysis.md) retain a cgroup regression with all 284 controller assertions passing but rmmod returning EAGAIN after a fixed one-second sleep. Publication and retirement are distinct; the test now records bounded unload retries and requires eventual success, reached on attempt 12. The operations test separately keeps an old sleeping return and its program alive across publication, then observes retirement after the object closes. The original unload failure remains in runs.csv; no exact grace-period duration is claimed.

The [V mixed global publication and CSVs](../../experiments/v-linking/mixed-entry-20261028/analysis.md) replace the old refusal for a link containing both direct entries and operations maps with the existing stopped-CPU text transaction. Prepared generations hold both map sets, so publication can change the table default and all entry instructions without allocating or freeing a last set while stopped. A held old call returns, old objects retain their immutable tables, 519 caller iterations have no errors, and both modules retire. This is an unchanged-layout, task-context fixture result; source contracts still exclude NMI and transaction users, and the checks establish no formal linearizability, source equivalence or Linux admission.
