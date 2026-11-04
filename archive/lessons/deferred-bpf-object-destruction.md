# Closing descriptors did not reclaim BPF objects immediately

Last-reference release and physical object reclamation can occur at different times. An immediate ID lookup after close can misreport retained ownership when destruction is correctly deferred.

## What happened

The 2026-08-18 [lineage-retirement result](https://github.com/eunomia-bpf/ebpfos/blob/e40a3a1/docs/tmp/provider-split-20260818/split-lineage-retirement-result.md), commit `51a6506f`, records a failed preflight that exposed program-used-map teardown through RCU/workqueue. The oracle changed to bounded eventual ENOENT after all held E4 FDs were closed. Raw successful rerun: `/home/will/workspace/ebpfos/results/split-lineage-retire-committed-20260818a`. It explicitly does not establish revocation while another process retains a descriptor or liveness for a nonreturning call.

The [complete retirement test patch](https://github.com/eunomia-bpf/ebpfos/commit/51a6506fb998d3c160967a9efde11609f74eae92) shows exactly what the repaired observation does. After confirming that the route has detached the predecessor, the guest closes its old program, map and admission FDs. `wait_bpf_id_retired` tries the appropriate `BPF_*_GET_FD_BY_ID` up to 5,000 times, closes any FD obtained by that observation, and sleeps 1 ms between successful lookups. It accepts only `ENOENT`, propagates other lookup/close errors, and reports `ETIMEDOUT` if attempts are exhausted. This is an attempt budget, not a measured five-second reclamation guarantee: scheduling and syscall time are additional. The [contemporary retirement report](https://github.com/eunomia-bpf/ebpfos/blob/be0703037/docs/tmp/provider-split-20260818/split-lineage-retirement-result.md) attributes the successful rerun to parent `51a6506f`, kernel `158f71e2`, Linux `7.1.8-g158f71e2b25a`; this documentation lane has not rerun it.

The [kernel retirement patch](https://github.com/eunomia-bpf/ebpfos-linux/commit/158f71e2b25abdc795b6ea66cef698392249984a) separately closes call admission, waits for acquired calls to drain, validates the complete reader/writer state, copies the reply, and detaches the old binding and map lease. It releases those detached references outside the locks. Its `wait_event` has no timeout; inference from that source: the guest's later bounded ID polling supplies no bound on the earlier call drain. The [contemporary retirement report](https://github.com/eunomia-bpf/ebpfos/blob/be0703037/docs/tmp/provider-split-20260818/split-lineage-retirement-result.md) explicitly excludes a nonreturning acquired call and independently retained userspace descriptors. [Retained authority versus execution](effect-ledger-retirement.md) and physical object destruction are separate observations.

The [active replacement closure prototype](../../experiments/proto/archive/runtime/active-helper-close/analysis.md)
on 2026-10-11 observes the other side of this lifetime distinction. In all
16 stock `freplace` cases closed while a replacement helper was paused,
link destruction and closure of its last user-space program object return
before the helper resumes. Program-ID enumeration already omits that program,
yet it completes with checked helper/caller locals intact. The next helper
call selects the original implementation. Sixteen after-return controls and
a separate native Linux static-call guest have matching functional results;
the native module stays loaded. Raw:
`results/proto-active-helper-close-20261011-01/`; the linked analysis and CSVs
retain all 64 enclosing calls / 128 helper calls per guest and 33 stock loads.
No code-page freeing event is observed. ID absence is therefore not a witness
that old code has stopped executing, just as ID presence alone need not
establish a leaked holder.

The [stock JIT retirement observation](../../experiments/proto/archive/runtime/jit-helper-retirement/analysis.md)
adds the missing allocation-release boundary. In 32 compiled cases, a stock
return probe matching the actual helper's JIT address observes exactly one
`bpf_prog_pack_free` entry and return, both after the carrier's caller-return
marker. All 16 paused-helper holds (requested 1/5/20/50 ms) end before freeing
starts, although closure and ID removal have completed. Each freed block is
1,024 bytes; zero probe misses, result/local errors or timeouts are observed.
Native functional results match in a separate guest, with native code still
resident. Raw: `results/proto-jit-helper-retirement-20261011-01/`; the linked
analysis/CSVs retain the actual timings and 33 unchanged-budget admissions.
Returning from the stock block-free routine does not establish that a shared
allocation pack's backing pages were unmapped. General retirement remains open.

## Root cause

The test equated synchronous close with completed deferred destruction, while programs still release map references asynchronously.

In the new measurement, the mistaken inference would run in the opposite
direction: treating ID removal as a completed execution drain. The program
registry and the lifetime of already-started machine frames are different
observations. Current source removes the ID before RCU-deferred program
destruction; the measured fixture explicitly retains an RCU-protected caller.
This source explanation is not a measured physical-free trace or a general
retirement proof.

## Options and trade-offs

Closing the observation FD on every successful ID lookup prevents the poller from retaining that reference indefinitely. A finite retry budget keeps this test from waiting forever for ID disappearance, but an expired budget reports an incomplete observation rather than diagnosing a leak by itself. Waiting for a configured number of sleeps is easy to implement; measuring actual elapsed time would answer a latency question at instrumentation effort. Neither rewrites stock BPF reference/RCU teardown, proves arbitrary-holder revocation or establishes compiled replacement liveness. [complete retirement test patch](https://github.com/eunomia-bpf/ebpfos/commit/51a6506fb998d3c160967a9efde11609f74eae92), [contemporary retirement report](https://github.com/eunomia-bpf/ebpfos/blob/be0703037/docs/tmp/provider-split-20260818/split-lineage-retirement-result.md).

Immediate absence is simple but rejects legal stock lifetime behavior. Bounded eventual absence plus exact holder accounting costs waiting and diagnoses this observed issue. Waiting alone can hide a leak, so old acquisition/use counters and known references remain necessary observations. This preserves stock semantics and Linux ownership; it establishes no bound on general retirement latency or runtime speed.

## Decision and rule location

[Design component replacement and ownership](../../docs/design.md), [AGENTS.md bounded evidence](../../AGENTS.md). The historical oracle defect was repaired; complete compiled retirement remains open.

## Notice it early

List program, map, userspace and deferred holders separately. Observe acquisition closed, references released and eventual disappearance without claiming synchronous destruction.

Include an active compiled frame in the observation when the claim concerns
code execution. Handle closure or registry disappearance cannot replace the
actual call drain; do not let ID probing itself retain a program descriptor.

## Published native-entry graphs are a different retained owner

On2026-10-18 WK's [dup3 preflight and CSVs](../../experiments/eval/dup3-entry-costs/analysis.md),
both direct-entry roots verify,count exactly once per actual syscall and restore
the native entry,then remain visible after descriptor release and5000 bounded
ID lookups each. The exact execution-image pin's native-entry substrate marks
published sets retained to protect possible old frames;its close path frees
only unpublished,error-free sets. This is not an immediate-last-close oracle
or merely a deferred-RCU wait. Do not turn a successful restoration/release
journal into program retirement,or remove that graph ownership without a
whole-call quiescence argument. The same unchanged bodies through task views
retire after native selection and owner close. Direct pricing is withheld;
task-view pricing can proceed independently. Raw
`results/wk-dup3-cost-20261018T024731Z/`keeps the source,admissions,entry bytes,
release results and failed-retirement diagnostic. Lookup attempt counts do
not establish wall-clock reclamation bounds or physical code-page release.

The subsequent [separate direct-entry cost protocol and counted readback](../../experiments/eval/dup3-direct-costs/analysis.md)
keeps the failed retirement preflight unchanged while separating its lifecycle
question from steady-state syscall pricing. Safe retained graph ownership
does not require withholding all call measurements. The new counted KVM
arm admits both unchanged bodies,counts1,024 selected calls with zero native
or inactive hits,and restores native entry words while both IDs remain live.
It records retention and makes no graph reclamation,whole-call drain or pause
claim. No old reference is removed and no verifier/kernel policy is changed.

The [October28 V global-selection composition and CSVs](../../experiments/v-linking/composition-20261028/analysis.md) expose the acquisition side during source review: an RCU reader can still see a removed selection whose storage awaits a grace period after its reference count reached zero. Unconditional refcount_inc cannot revive that object. Creation-time selection instead uses refcount_inc_not_zero and retries the published pointer while still inside RCU. Cold publication retains both complete snapshots so that no last-reference put occurs in a stopped-CPU callback. The dedicated deferred-resolution fixture races object creation with 64 updates without refcount warnings; that bounded control is not a general reclamation or liveness proof. Ordinary method calls gain no checks.
