# Distributed rolling upgrade

`Model.lean` instantiates `ResourceSystem` with storage and an outgoing reply
log. Both wire versions retain the same idempotent shared effects. A store
sets a key; an acknowledgement is enabled only after that key is stored.
`protocol_preserves` proves that every acknowledged key remains stored.
`rolling_composition` uses the general resource composition theorem; the proof
has no address or process-memory interpretation. `durable_writes_commute`
includes duplicate requests. `rolling_history` additionally preserves one
version per node request through arbitrary node-local switches and returns.
`rollback_available` keeps storage and replies current. The checked
`lost_acknowledgement_rejected` example excludes incompatible data loss.

`../Examples/rolling.c` uses separate TCP node and storage processes. Concurrent
clients use both versions; node 0 is replaced and returned at drained request
boundaries. The storage process outlives workers, including the old reader's
return. The key range is a protocol precondition. There is no version guard or
adapter in a request and no extra per-message safety bookkeeping.

This is a native illustration, not a verified database or a C-to-Lean proof.
The abstract store is assumed to preserve acknowledged data. The executable
preserves data across worker replacement but does not survive storage-service
or machine crashes. Network delivery is reliable for these TCP runs; eventual
delivery under partitions, crash recovery, schema-incompatible wire formats,
and distributed consensus are outside the proved fragment. The model retains
already sent replies and does not claim to reverse external I/O.

## Version-labelled trace equivalence

`Consistency.lean` distinguishes live selection from the reference machine's
captured request configuration. `versioned_trace_equivalence` derives exact
node/version/response trace equivalence from the initial invariant and drained
replacement; it does not assume snapshot/current equality on action steps.
`infinite_versioned_consistency` handles explicit infinite runs. The labels
include node identity and producing version, matching the reply version exposed
by the executable. These are node-local requests, not distributed multi-node
transactions or consensus.

The native example uses separately compiled old/new worker functions selected
once on deployment, with no per-message version test or safety dispatcher.
After a worker change, it reads previously acknowledged data before new writes
can mask a lost store. The storage and reliable-TCP/native execution assumptions
remain as stated above; no C-to-Lean or crash-recovery proof is implied.

The shared-memory controller bounds count control-plane work, not network
latency. In this instance, the checked replacement transition occurs after the
node drains. The native coordinator uses `stop` and `node` in Examples/rolling.c
after clients finish; `storage` outlives worker replacement. TCP transfer,
retries and eventual delivery are not bounded by the controller theorem.
The exact version-labelled protocol results above keep their existing scope.

The native workers and storage process are unverified surroundings. Their
resource contracts are supplied by `protocol_preserves` in Model.lean and the
versioned request rules in Consistency.lean; the C implementations remain
subject to the stated native execution and transport assumptions. The new
directed `LocalTrust` obligations concern shared-memory command bodies. They
are not silently substituted for these storage/message contracts, and a
verified scalar leaf or proof-tier promotion proves no TCP delivery or native
storage property. The resource composition result and this third instance
therefore retain their own explicit contract and liveness scope.

The shared-memory representation extension likewise proves no distributed
schema transfer. Its hidden private fields cannot erase a network-visible
message or acknowledged value. Storage retention and version-labelled reply
histories here still follow Model.lean and Consistency.lean. Native storage
conversion, crashes and delivery keep the separate assumptions above.

The new fair-controller result assumes productive controller turns in its
modeled interleaving. It does not imply a distributed node drains, TCP delivers
a message, or storage finishes an operation under a network partition. The
node replacement here remains a drained atomic transition. A concrete queued
distributed controller would need its own progress measure and scheduling/
delivery assumptions; they are not inferred from the shared-memory example.

The raw-trace lifting and invocation-suffix results remove a supplied ghost
annotation from the shared-memory controller theorem. They do not supply a
request-phase implementation for this separate node/storage transition model,
or derive network delivery from controller scheduling. The existing distributed
version-labelled request/reply refinement and acknowledged-state preservation
remain its checked guarantees.

The conditional implementation endpoint additionally permits finite private
controller work between abstract transitions. This instance has no supplied
certificate for a queued network controller or storage/delivery waits. A finite
local private-work measure cannot establish progress through arbitrary network
partitions. Its existing drained-node and acknowledged-state results keep
that boundary explicit.

`Queued.lean` joins node/request code selection, in-flight messages and the
stored/acknowledged-key invariant. Actual receivers use their selected direct
wire decoder; the reference uses the request's captured version and the
message's logical key. `composition` and `infinite_composition` preserve both
views on the same histories. `rollback_after_history` restores an old node
selection at a boundary while keeping the current queue and storage, and
proves the retained reader decodes every pending message correctly. Local
format admission and stopped-producer retention use Core/Channels.lean.

The new native `../Examples/queued_messages.c` sends bytes before deploying a
consumer on the existing listening socket, first old producer/new reader and
then new producer/old reader. Its storage process survives both phases and
checks earlier keys before any replacement write could mask their loss. It
also runs the direct-field shared-record case and evaluates the incompatible
reader arithmetic. This fixed uint32 protocol has an unchanged common layout;
it is not a serializer/C-to-Lean, arbitrary schema-change, crash durability,
partition tolerance or delivery-time proof. No version discriminator is added
to either original consumer body. The formal message provenance is ghost data.

`Queued.byte_formats` checks the same compatibility law on finite-width
serialized payloads rather than unbounded Nat fields. It is a byte resource
interpretation, not an extraction of the TCP encoder/decoder or an extension
of the native storage service's bounded-key input contract. Delivery and
crash-durability assumptions remain unchanged.

`Queued.byte_private_stores` proves retained-byte interpretation survives
arbitrary statically separated private-store histories. The shared byte theory
also proves observation-preserving read/write and write/write commutation.
The in-process `byte_fields.c` now executes original store bodies concurrently
with retained reads; the eBPFOS fixture separately validates those same bodies.
This does not extract the distributed queue/storage implementation or infer
its network, publication, native ownership or serializer contracts.

`Words.record_words` interprets the serialized retained/private fields as
exact word cells. `queued_word_after_history` preserves the full reference
send/receive trace and proves that a retained decoder's current physical
word read equals the queued key after arbitrary admitted format histories.
This interprets payload bytes locally; it does not replace remote storage or
network semantics with shared RAM, nor discharge the native serializer or
transport-progress interfaces.

`ByteEpoch.retained_payload/current_payload_return` interpret retained local
payload words across stopped transfer and representation return. Current
logical payload state survives; remote storage/delivery remain the separate
rolling model. The shared native payload-layout illustration does not supply
a new distributed serializer, network progress or crash-recovery proof.

`FiniteTransfer.lean` interprets a finite stopped local payload batch:
`FiniteCopy.payload` proves both retained fields of every record survive
conversion, and `current_batch_return` proves return reads current batch data.
Source snapshots and destination ownership are local buffer contracts.
This does not turn a multi-node upgrade into a global stopped epoch; channel
admission, retained message formats, remote storage, delivery and crashes
remain governed by the separate rolling model and its stated interfaces.
The common `finite-records` native example illustrates only local conversion.

`InPlace.lean` gives `InPlaceBatch.payload/current_return` for a node's stopped
local batch in one buffer. Arbitrary record counts and both retained fields
are covered, with explicit retired-capacity clearing on the return path.
This imposes no distributed global stop or atomic remote migration: storage,
message formats, delivery, crashes and channel ownership remain in their
separate model. The native one-buffer array example illustrates only this
local memory conversion, without a network or C/compiler extraction proof.

## Request rules and inherited continuations

`RuleSelection.lean` allows a pure context rule to choose each root request's
complete configuration instead of permanently attaching a version to a node.
`Rolling.Rules.histories` proves the identical fixed-root trace through rule
changes and queued/forwarded continuations, together with preservation of the
existing durable-store/acknowledgment invariant. The origin's decision travels
with its continuation; unrelated requests may resolve from different contexts.
Resources remain storage/messages. This new selection layer does not assert
that the earlier TCP example implements a general wire format for carrying
arbitrary decisions, or prove network delivery, process failures or C code.
The earlier deployment-selected node is one restricted rule policy.
