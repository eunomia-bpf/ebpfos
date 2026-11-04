# Views delivered to running component workers

The shared named runtime now offers an already verified immutable view to a
worker that is already running. The worker receives ownership at an idle batch
boundary and switches with its existing caller-owned trial journal. Two
persistent credential services run the existing paired-copy and batched-copy
implementations of `__x64_sys_getgroups`; both execute both implementations.
This extends live evolution beyond a list of versions fixed before exec.

The final separate-native/compiled KVM pair passes **1,792 IPC requests**
(896 per guest), **80 prelude checks**, two exact stdout differentials and all
per-worker phase tables. Observers record **512 compiled calls** at the
original Linux syscall entry. Six offers are acknowledged; four actual graph
loads/links occur after the two workers have started. Both producers unwind
their two history entries while worker leases remain live. Each worker then
re-selects its retained second compiled view after receiving native from its
already unwound producer. Eight worker trials include four rollbacks; both
workers close under native selection. The seven batches overlap in both arms;
four compiled batches run different algorithms simultaneously. Their observed
overlap is 3.682–6.323 ms. These instrumented workload intervals are not
per-call costs or usefulness measurements.

Raw evidence is `results/rt-delivery-20261019-01/`. Final `pipes/` is the only
pair credited above; the earlier `run/` failed pair is retained separately.
[Extracted summary](../../archive/experiments/rt-live/delivery-20261019-01-data/summary.csv),
[worker phases](../../archive/experiments/rt-live/delivery-20261019-01-data/workers.csv),
[shared objects](../../archive/experiments/rt-live/delivery-20261019-01-data/objects.csv) and
[named receipts](../../archive/experiments/rt-live/delivery-20261019-01-data/live/named-commands.csv) are committed.
The reader uses the shared task collector, which checks offered history,
candidate/version bindings, acknowledged worker/index, entry observations and
separate native output. Receipts establish ownership; observed calls establish
execution, without pretending aggregate counts are per-phase traces.

## Protocol and checked obligations

`spawn` with `inherit_views:[0],view_channel:true,ready:true` launches each
worker under native selection. Subsequent ordinary `link` commands load and
verify each candidate on the actual guest image. `offer_view` names a current
or historical checked view. A private pipe pair and a producer pidfd pinned
before fork allow stock `pidfd_getfd` to duplicate the actual immutable view
file. The producer retains that descriptor until acknowledgement. The worker
marks control descriptors CLOEXEC, receives CLOEXEC view references, and adds
an index without changing its selected graph. `begin`/`finish` then perform
the switch and rollback at the worker's explicit idle boundary.

| Obligation | This run checks | Limit |
|---|---|---|
| Representation | Same 4,097-ID vector; every returned ID, authorization result and full IPC reply matches native; real observer sees one shared nonzero group_info address across both versions/PIDs | Immutable object, no layout change |
| Synchronization/lock order | Two concurrent readers; no lock algorithm changes; all seven batches overlap | No competing mutable writers or new lock ordering |
| Ownership/lifetime | Linux credential/reference helpers retain native lifetime behavior; distinct credentials share group_info; received view references work after producer rollback | No independent compiled credential allocator or exact physical reclamation |
| Callbacks | Original syscall entry invokes selected compiled body; no persistent callback replacement | Interior callback components remain open |
| In-flight calls | Calling owner switches only between completed request batches; active-trial reception refuses EBUSY eight times; child owner refuses EXDEV | Cooperative single control owner; no forced remote update/cancellation |
| Migration | No representation change; no migration is needed or claimed | Mutable migration remains open |
| Rollback/effects | Four trials restore preceding code while complete prior user copies and IPC replies remain; final worker/producer native restoration passes | Completed effects are preserved, not reversed |

Producer rollback precedes the last native offer. The worker receives that
offer before its native phase4, then re-selects its still-owned second view in
phase5. This ordering tests retained code leases after producer rollback,
without an inferred timing relationship between unrelated clocks. The two
implementations and their original source/admission evidence are unchanged;
this step reloads them through the common current-image link interface.

61 host controls pass, including real process/pipe framing and ack failures,
closed-pipe SIGPIPE handling with preserved pending signals, actual manager-ELF
request-layout checks, existing rollback/oracle checks and seven counterfactual
mutations of final KVM receipts. Host transport tests do not claim host
pidfd_getfd transfer: the guest application performs that actual operation.
Successful receipt leaves selection/journal unchanged; a lost acknowledgement
retains any appended worker lease and closes the producer's channel. No later
message can be misidentified as the missing acknowledgement. A transport
receipt does not assert state compatibility.

## Identity, failure and scope

Both arms use the retained ed435a749 Linux 7.1.8 image, Clang/LLD18.1.3,
four vCPUs, 4GiB, forced TSC. bzImage SHA256 is
`fdc2a01f8a48d25aff4810d8987e2003edc977f1e6e41d0d5388905f6a269e13`.
The ordinary verifier/entry checks and existing native kfunc boundaries remain
unchanged. No kernel/configuration change, verifier relaxation, new operation,
whole-image batch or per-function routing code is added.

The first application build missed the original shared-groups C fixture in its
frozen snapshot and failed before execution; copying the unchanged dependency
fixed it. The initial KVM pair used a UNIX socket descriptor channel; native
passed, compiled `spawn` returned ENOSYS because this image has CONFIG_NET
unset. That failed pair is retained, not counted as success. Reading the actual
kernel image/source identified existing stock pidfd_getfd support. Replacing
that cold transport with pidfd/pipes produced the final passing pair without
rebuilding the kernel. Native and compiled final arms both pass independently.

**New functions linked in place: 0** (one existing function, both existing
graphs). Per-call cost is unmeasured. The prior adaptive getgroups and residency
uniform controls still defeat the stronger usefulness claim; this run does
not reopen those closed negative experiments. Full mutable-state compatibility,
a useful conflicting-policy application pair and automatic evolution of a new
stateful component remain unaccepted.

Replay through the common interface:

```sh
python3 tools/rt.py run --plan .build/rt-distinct-components-image-20261018-01/delivery/plan/plan.json \
  --work .build/rt-distinct-components-image-20261018-01/delivery/replay \
  --out results/rt-delivery-replay --guest-jobs 1
python3 experiments/rt-live/cooperative-delivery/analyze.py \
  --run results/rt-delivery-20261019-01/pipes \
  --out archive/experiments/rt-live/delivery-20261019-01-data
```

After retirement restore this step's inputs.zip/outputs.zip from the repository
root first. Build/start/result logs and final input hashes remain alongside
those raw bundles; the referenced kernel/borrowed candidate inputs are retained.

After `40aa854d4` and the extracts were pushed, retired 2,178 own build/raw files (26,165,890 logical bytes) under the five paths recorded in raw retirement.json.gz. Both ZIPs passed CRC and exact file/hash readback before removal. The two RT build roots remain below3GiB each; borrowed kernel/candidate inputs remain in place.
