# Formal-model audit: live OS-component replacement

Audit time: 2026-08-15.  The implementation observations below refer to the
pinned kernel submodule at `4e9093d9b718f527f34a7cb7c0dedf9a48f18169` and the
superproject files visible at audit time.  This is a specification and review,
not a claim that the current prototype satisfies the theorem.

## Executive verdict

There is a small, defensible theorem at the center of eBPFOS, but the theorem
is not “RCU replacement preserves behavior.”  RCU supplies only one of several
implementation ingredients.  The defensible result is:

> A replacement protocol preserves the contract-level observable behavior of
> any well-formed open context when (1) both versions contextually refine the
> same abstract object contract, (2) migration establishes the same abstract
> state at a precise commit frontier, (3) each operation commits exactly once
> on one side of a monotone epoch switch, (4) capabilities are conserved and
> all effects are mediated, (5) crash recovery selects a valid side of a
> durable commit and never rewinds acknowledged state, and (6) every shared
> invariant is either framed off or included in the replacement transaction.

This theorem is interesting because one proof covers arbitrary object
implementations and graph topologies, not because it proves Linux.  The right
systems artifact is a tiny commit nucleus whose API makes the premises true by
construction.  Components should propose state deltas and effect intents;
only the nucleus should sequence them, mutate authoritative state, publish
routes, and exercise irreversible authority.  Allowing components to mutate
shared maps or issue unfenced external effects directly makes the desired
theorem either false or intractable.

The fastest credible formal route is two-level: use TLA+ and TLC immediately
to make the replacement/crash protocol executable and obtain the required
missing-premise counterexamples; prove the unbounded, compositional theorem in
Rocq/Iris using authoritative ghost state, logically atomic triples, and a
small open operational semantics.  Do not attempt to verify Linux or the eBPF
JIT in the first paper.  Instead, give the nucleus a loss-detecting audit trace
whose events map one-for-one to the protocol actions, replay every KVM trace
through the executable model, and state honestly that this correspondence is
testing evidence rather than universal implementation verification.

## What the current runtime actually guarantees

The current code is useful bootstrap scaffolding, but none of the stateful
replacement premises should yet be presented as implemented.

| Mechanism in the current source | Guarantee it really supplies | Gap relative to the theorem |
|---|---|---|
| `ebpfos_active_graph` is one global RCU pointer and each raw hook runs under one RCU read-side critical section (`kernel/kernel/ebpfos/core.c:26-39,106-136`). | A single invocation of `ebpfos_run_hook` sees one graph object and its program is not freed while it runs. | There is no stable object handle, object state, call ID, state version, or operation-wide epoch.  One syscall can run its entry hook in generation `e` and its exit hook in generation `e+1` (`kernel/arch/x86/entry/syscall_64.c:96-119`). |
| Commit publishes the global graph with `rcu_assign_pointer`, then calls `synchronize_rcu` before dropping the old graph (`core.c:280-309`). | Graph publication has a clear memory-level point, and pre-existing raw-hook readers drain before reclamation. | Publication is not a state-migration commit, does not stop an old provider from producing an external effect, and does not atomically cover typed `struct_ops`, sched-ext, LSM, or TCP links. |
| Pending graphs clone the active graph and may check `expected_generation` (`core.c:75-104,188-200,280-309`). | A client that supplies the exact nonzero generation can reject a stale transaction. | Existing callers use zero.  Two clients can clone generation `g`, commit separately, and the second stale clone can erase the first client's changes.  Also, publication precedes `copy_to_user`; an `-EFAULT` can report failure after the commit happened, creating an ambiguous retry. |
| State slots retain BPF map references and compare schema hashes (`core.c:20-24,240-278`). | The kernel prevents one particular unmarked schema-hash change. | The `MIGRATED` flag is a userspace assertion.  The kernel does not run a migration, validate an abstraction relation or invariant, capture concurrent deltas, bind the map to an object, or make it the authoritative state used by a component. |
| Five typed registries use separate global RCU pointers (`kernel/kernel/ebpfos/ops.c:10-77`) and wrap calls in RCU (`ops.c:165-285`). | A typed call pins one subsystem-wide ops table, and updates drain readers. | Registries are global rather than per object, carry no epoch or state record, and update independently of the raw graph and of each other. |
| ABI hashes and BTF/verifier checks constrain loaded code (`core.c:41-55,203-238`; `ops.c:17-32`). | They provide useful binary-shape and eBPF safety checks. | A signature hash is not a behavioral contract.  There is no proof or monitor for abstract transitions, authority non-amplification, termination, or effect discipline.  Several boundaries pass kernel addresses as scalar `u64` values rather than stable capabilities. |
| The KVM init test installs decision programs and observes syscall override and VFS deny/allow (`initramfs/init.c:90-154`).  The runner accepts a serial `EBPFOS_TEST_PASS` marker (`scripts/run-qemu.sh:20-25`). | It can demonstrate that real loaded programs affect selected guest operations. | It does not keep one stateful object live, record per-call epochs, inject a stateful failure, validate exactly-once effects, check rights, or prove retired-provider extinction.  No raw KVM result directory was present at audit time. |

The strongest accurate current claim is therefore **hook-call generation
pinning**, not operation linearizability or object replacement.

## Minimal semantic model

### Contracts and observations

Let `Obj`, `Call`, `Epoch`, and `Cap` be disjoint sets.  An application-visible
object contract is

\[
C_h=(A_h,a_h^0,Inv_h,Step_h,Req_h),
\]

where `A_h` is abstract state and

\[
Step_h(a,k,op,v,r,\epsilon,a')
\]

means that call ID `k` may atomically perform operation `op(v)`, return `r`,
commit the finite list of externally relevant effects `\epsilon`, and change
state from `a` to `a'`.  `Inv_h(a)` must hold in every quiescent abstract
state.  `Req_h(op)` is the authority needed for the transition.  A transition
may touch several objects; its **coordination domain** is the set of objects
and named global invariants it reads or changes.  This treats rename, DMA queue
submission, socket/route updates, and similar cross-object actions honestly
rather than pretending they are independent per-object calls.

The application alphabet is

\[
\Sigma_{app}=\{inv(k,h,op,v), ret(k,r), effect(k,\epsilon),
capout(k,c), crash, recover\}.
\]

An observation function `obs` hides implementation steps, provider names,
migration copies, shadow calls, and epoch-management events.  It retains UAPI
invocations and returns, committed persistent or externally visible effects,
capability exports, and architecturally visible failure/recovery.  Timing and
SLOs are deliberately not part of this safety semantics; they need a separate
quantitative theorem or experiment.  Traces are finite and prefix closed, so
an in-flight call may be pending at the end of a trace.

Provider and epoch tags belong to a second, trusted **audit alphabet**.  They
are witnesses used to check the theorem's premises in KVM, not events an
unmodified application must observe.

### Concrete representations

Version `v` has concrete state `X_v` and a representation relation

\[
Rep_v(x,a,\rho),
\]

not merely a total function `alpha : X -> A`.  A relation permits partial,
redundant, and nondeterministic representations and records the capability
resource `rho` owned by the implementation.  It must imply `Inv_h(a)`.

Capabilities form a separation algebra with composition `\oplus` and
inclusion order `\preceq`.  The nucleus holds the authoritative element;
components receive unforgeable fragments.  The security condition is not
`Cap(new) subset Cap(old)`: an old implementation's incidental needs are not
the security boundary.  The correct condition is that every capability used
or exported by either implementation is derivable from the current stable
object grant plus explicit grants received from the environment, and is
permitted by the contract.  Linear capabilities must be transferred, not
duplicated, during migration.

The stable application handle names `h`, never a provider or epoch.  An
internal route record is conceptually

\[
H[h]=(e,v,s,x,\rho),
\]

where `e` is a never-reused epoch and `s` is a state/log version.  Cached Linux
pointers may exist inside a legacy adapter, but they cannot be an alternate
path around `H` after the object is enrolled.

### Epoch histories and the migration frontier

A concurrent history is contract-legal if it has an abstract sequential
linearization `L` such that:

1. every returned call occurs exactly once in `L`; a pending call occurs zero
   or one time;
2. `L` respects real time: if `ret(k)` precedes `inv(j)`, then `k` precedes
   `j` in `L`;
3. folding `Step` over `L` produces the recorded results and effects and
   preserves all named invariants; and
4. each externally committed effect is associated with exactly one call ID.

Insert a hidden switch event `switch(h,e,e+1,f)` into `L`, where `f` is the
commit frontier.  Every operation tagged `e` is before the switch and included
exactly once in state `a_f`; every operation tagged `e+1` is after it.  An old
implementation may physically finish after publication, but it may not commit
on the old state after `f`.  It must already be represented in the prefix, or
fail its epoch/version check and retry in the new epoch without exposing an
effect.

If bulk copy starts at frontier `b < f`, concurrent-delta capture must contain
exactly the committed transitions `(b,f]`, in commit order, with no omission
or duplicate.  At publication,

\[
Rep_{v'}(x',a_f,\rho_f)
\]

must hold.  The equality that matters is abstract state at `f`, not equality
of raw snapshots taken at different times.  A simple implementation can drain
all calls and set `b=f`; an optimized one may copy concurrently and prove the
delta-log property.

### Crash and rollback semantics

The minimal failure model is fail-stop failure of a candidate or runtime
transaction while the native nucleus, memory ordering, and capability
enforcement remain correct.  Power-loss claims additionally require the route,
frontier, state root, operation log, and external-effect decisions to be
durable.  These two failure models must not be conflated in the paper.

A crash-resilient execution is durably linearizable when every acknowledged
call is present exactly once after recovery, a pending call is present zero or
one time, and recovered concrete state represents the abstract state obtained
by applying that history.  A response must not become visible before its
abstract transition and required durability point.  An external disk, NIC,
device, or remote-service effect must be committed atomically with the log or
carry a call/epoch ID that the receiver fences or deduplicates.  Exactly-once
external effects are otherwise impossible.

The replacement journal has one authoritative decision.  A failure before
publication aborts to the still-current old provider.  A failure after
publication recovers the new provider, or performs another monotone-epoch
replacement back to old code.  The latter is **forward rollback**: the old code
must be reconstructed from the current abstract state, or replay all committed
post-cutover operations.  Restoring the pre-cutover concrete snapshot would
erase acknowledged calls and is not rollback-safe.  Epoch numbers never move
backward, so a stale completion cannot exploit an ABA cycle.

### Open systems and refinement

For an assumption `A` on legal environmental inputs and capability grants,
define contextual refinement by

\[
P \sqsubseteq_A Q \quad\stackrel{def}{\Longleftrightarrow}\quad
\forall E\models A.\; Tr_{app}(E[P])\subseteq Tr_{app}(E[Q]).
\]

In a mechanization this can be established by an alternating simulation or a
relational program logic: the environment chooses inputs; the implementation
must match permitted inputs, outputs, internal steps, and failures.  Plain
closed-world trace inclusion is insufficient under feedback: a candidate can
appear to refine a component merely by refusing a callback and producing a
shorter trace.

A graph is well formed when edge types agree; every component guarantee
discharges each neighbor assumption; all privileged effects cross typed,
mediated capability edges; and every piece of shared state has either disjoint
ownership or one named invariant whose entire coordination domain participates
in an atomic transition.  Hidden shared memory, legacy callbacks, DMA, and
interrupt paths count as edges.

## Target theorem

**Theorem (crash-safe open epoch replacement).**  Let `G` be a well-formed
contract graph and `E` any legal open environment.  Replace implementation
`M_v` for coordination domain `D` by `M_v'` using protocol `R`.  Assume:

- **P0 — identity and complete mediation.**  Stable handles retain the same
  object identities, and every operation, state mutation, capability use, and
  external effect in `D` crosses the nucleus.  There are no writable aliases
  or provider-specific handles usable after retirement.
- **P1 — contextual version refinement.**  From `Rep_v` and `Rep_v'`, calls of
  each implementation satisfy the same logically atomic `Step` contract for
  every environment satisfying its assumption.  The proof is sensitive to
  refusal/divergence if a progress claim is desired.
- **P2 — exact frontier migration.**  At the publication point there are
  `a_f` and `rho_f` for which the candidate representation holds; every
  pre-frontier committed transition is reflected once, no post-frontier
  transition is reflected, all invariants hold, and in-flight calls are
  assigned to one side of the frontier.
- **P3 — epoch linearizability.**  Route publication is atomic for the entire
  coordination domain.  Epochs are monotone and never reused.  Every call has
  a unique ID and at most one successful commit; its epoch and state-version
  checks place that commit wholly before or after the switch, and stale
  providers cannot expose state or effects.
- **P4 — authority conservation.**  The authoritative capability resource is
  preserved by migration; the candidate's uses and exports are bounded by the
  current contract grant; revocation is fenced; and no ambient or forgeable
  authority bypasses mediation.
- **P5 — failure atomicity.**  Recovery can unambiguously determine whether
  publication committed, acknowledged calls survive, pending calls occur at
  most once, external effects are transactional or fenced, and any rollback
  migrates the current abstract state into a fresh epoch.  The old code and a
  sufficient log/migrator remain available until this obligation expires.
- **P6 — open composition.**  Neighbor guarantees satisfy assumptions; typed
  boundaries are preserved; disjoint state is framed; and every shared
  invariant, reentrant callback, and effect edge touched by the replacement is
  included in `D`.  Local refinement is contextual/alternating, not merely a
  closed trace test.

Then every finite execution `pi` of the replacing system, including permitted
failures and recovery, has an execution `sigma` of the abstract graph with

\[
obs(\pi)=obs(\sigma),
\qquad
Tr_{app}(E[R(M_v,M_v')])\subseteq Tr_{app}(E[C_G]).
\]

In addition, the call history is durably linearizable, object identity is
unchanged, reachable authority is no greater than the initial authority plus
explicit environment grants, and the active concrete state after each
recovery represents the final abstract state.  The result closes under a
sequence of replacements by transitivity and under concurrent replacements of
disjoint coordination domains by framing.

The proof is a prefix/switch/suffix argument.  P1 simulates the old prefix.
P2 supplies one shared abstract state at the switch.  P3 assigns every
operation and effect to exactly one side.  P1 simulates the new suffix.  P5
adds a case split at the unique durable publication decision.  P4 is a framed
resource invariant.  P6 permits substitution of the local simulation into
the graph and hiding of internal wires.

Two qualifications are essential:

1. If both versions refine a nondeterministic contract, the result preserves
   the **contract**, not necessarily the exact trace set of the old provider.
   For example, a contract may allow return `0` or `1`, while old always
   returns `0` and new always returns `1`.  To claim
   `Tr(new) \subseteq Tr(old)`, require direct contextual refinement
   `M_v' \sqsubseteq M_v`, or a deterministic/fully abstract contract.
2. The theorem above is safety.  “Applications continue” as a liveness claim
   additionally needs fair scheduling, terminating or cancellable component
   calls, bounded recovery, and absence of new divergence.  Latency bounds are
   evaluated separately.

## Necessity: counterexamples when a premise is removed

| Missing premise | Small counterexample | Violated conclusion |
|---|---|---|
| P0 stable identity/complete mediation | An fd caches old `file_operations`; route `h` publishes `e+1`; the next write follows the cached pointer and enters retired Linux. | New semantics and the retired-provider count are both false despite a successful route switch. |
| P1 behavioral refinement | V2 passes type checking and migration but, on the 101st valid write, returns success without changing state. | A legal context observes a result/effect pair absent from the contract.  Finite shadow agreement is not a proof. |
| P2 abstract-state relation | V1 stores byte offset `4096`; V2 interprets copied bits as a block index and returns data at byte offset `16 MiB`. | Schema compatibility and byte copying do not preserve object meaning. |
| P2 concurrent-delta exactness | Snapshot sees counter `0`; old call `k` increments to `1` and returns; candidate publishes copied `0`. | An acknowledged operation is lost.  Replaying the delta twice gives the dual duplicate counterexample. |
| P3 single-epoch commit | Shadow old and new both issue a packet for call `k`, or an old update commits after new state is exposed. | One invocation has two effects, or the abstract states fork. |
| P3 monotone epoch/version check | Epoch sequence is `7 -> 8 -> 7` after rollback; a delayed completion from the first epoch 7 passes an equality check. | ABA admits a stale state mutation into the current provider. |
| P4 enforced authority | Candidate declares the same signature and outputs but retains an ambient helper/raw pointer allowing an unrelated inode read or DMA mapping. | Observable calls can match while confidentiality/integrity authority silently increases. |
| P5 unambiguous commit | Route publication succeeds, result copy to userspace fails, and the manager retries the transaction believing it aborted. | Replacement/effects may execute twice; current `EBPFOS_IOC_COMMIT` has exactly this publish-before-ack ambiguity. |
| P5 fenced external effects | Driver submits DMA or a disk write, faults before recording commit, and recovery retries the same call. | The remote/device effect occurs twice even if kernel state is rolled back perfectly. |
| P5 forward rollback | V2 commits acknowledged write `B`; failure handler restores V1's pre-cutover snapshot. | Rollback time-travels and erases `B`. |
| P6 shared-invariant domain | A rename changes the source directory entry under one component while destination entry/link-count state is owned by a separately replaced component.  Each local object transition is allowed in isolation. | The global namespace invariant is broken; local trace refinement did not compose. |
| P6 input-aware refinement | Closed tests never issue `cancel`; V2 refuses the valid callback.  Under a driver context, the graph deadlocks. | Prefix trace inclusion holds vacuously while application continuity fails. |
| Progress assumptions | Old-epoch reader is perpetually scheduled while drain or the replacement manager is starved. | Safety may hold, but replacement and the application need never make progress. |

These should become executable TLA+ mutants.  A paper claim that every listed
premise is necessary is much stronger when the artifact emits the shortest
counterexample trace for deleting each one.

## Fastest realistic mechanization route

### 1. TLA+ first: executable protocol and counterexample generator

Model only the nucleus, not eBPF instructions.  Suggested variables are
`route`, `epoch`, `stateVersion`, `abstractState`, `shadowState`, `deltaLog`,
`inflight`, `opLog`, `rights`, `effects`, `txnPhase`, `journal`, and `crashed`.
Actions should include `Invoke`, `OldCommit`, `BeginReplace`, `Copy`,
`ReplayDelta`, `Publish`, `NewCommit`, `Fault`, `RecoverOld`, `RecoverNew`, and
`RollbackPublish`.  The abstract specification has atomic contract calls and
hidden stuttering switches.  The refinement map forgets concrete phase,
shadow state, and provider identity and reconstructs abstract state from the
committed operation log.

Check at least these invariants with TLC:

- `TypeOK` and contract invariants;
- unique call commit/effect IDs;
- acknowledged implies committed/durable;
- exact migration frontier;
- epoch monotonicity and rejection of stale commits;
- abstract state agrees with folding the committed log;
- authority conservation and no duplicated linear capabilities;
- exactly one publication decision per transaction; and
- every external effect is committed or fenced by the same call/epoch ID.

TLC is the fastest way to explore adversarial interleavings and crash points,
and supports checking step simulation under a refinement mapping.  Its finite
checks are not the final universal theorem.  After the state machine stops
changing, use TLAPS for the simple inductive invariants if that proof is cheap;
do not delay the systems implementation on a large TLAPS development.

### 2. Rocq/Iris second: the paper's unbounded theorem

Iris is the best fit among the listed proof environments because the desired
premises are its native abstractions:

- authoritative ghost state for the epoch, operation log, and capability
  fragments;
- logically atomic triples for calls and `replace`, which connect directly to
  linearizability;
- invariants and separation for disjoint composition and named shared state;
- relational/contextual reasoning through ReLoC-style simulations; and
- crash weakest-precondition patterns from Perennial for the durable variant.

The first proof should target a 200--500-line functional model of the nucleus
with nondeterministic component steps, not C, Linux, or the eBPF VM.  The key
logical atomic specifications are conceptually:

```text
CALL:
  <<< Obj(h,a,rho,e) * Perm(c,op) >>>
      call(h,k,op,v)
  <<< exists a' ret eff,
        Step(a,k,op,v,ret,eff,a') * Obj(h,a',rho',e), RET ret >>>

REPLACE:
  <<< Obj(h,a,rho,e) * Candidate(v',Rep',Need') >>>
      replace(h,v')
  <<< Obj(h,a,rho,e+1) * Retained(v,current-log)
      OR Obj(h,a,rho,e) * Aborted(v'), RET status >>>
```

The quantified `a` in `REPLACE` is the state at its logical publication point,
not the earlier bulk-copy snapshot.  A crash postcondition states that recovery
re-establishes `exists a,e. Obj(h,a,rho,e) * Rep_active(x,a,rho)` and includes
every acknowledged call once.

Lean or plain Rocq can formalize the open-LTS prefix/suffix theorem elegantly,
but they require building or importing concurrency, ownership, logical
atomicity, and crash machinery that Iris already supplies.  Alloy is excellent
for small capability-graph/schema counterexamples, but it adds a second
bounded model finder without improving the core operational proof.  Use TLA+
plus Iris; avoid a five-tool artifact.

Primary methodological anchors:

- [TLC and refinement mappings](https://lamport.org/pubs/yuanyu-model-checking.pdf)
- [Iris concurrent separation logic](https://iris-project.org/)
- [Logical atomicity implies linearizability](https://iris-project.org/pdfs/2021-icfp-intensional-final.pdf)
- [ReLoC contextual refinement](https://iris-project.org/reloc/)
- [Perennial crash reasoning](https://github.com/mit-pdos/perennial)
- [Why Alloy findings are bounded evidence](https://alloytools.org/spec.html)

## Model-to-KVM trace correspondence

The evidence chain must be explicit:

\[
\text{KVM execution}
\xrightarrow{decode}
\text{nucleus protocol trace}
\xrightarrow{refinement\ map}
\text{abstract contract trace}.
\]

The first arrow is not obtained from ordinary `printk` messages.  Add a
nucleus-owned, loss-detecting audit stream.  At minimum each record needs:

```text
run_id, boot_id, global_commit_seq, event_type,
txn_id, call_id, stable_object_id, coordination_domain,
old_epoch, new_epoch, provider_id, schema_id,
state_version_before, state_version_after,
abstract_state_digest_before, abstract_state_digest_after,
rights_digest_before, rights_digest_after,
effect_id, result, flags
```

Use a nucleus-assigned global commit sequence for conflicting actions; TSC and
per-CPU order are insufficient.  Event emission must occur in the same locked
or atomic region as the event it witnesses.  The stream must include an
explicit loss counter and sequence gaps must fail the test.  Components cannot
emit or forge commit records.  Raw addresses are not identities.

| Trusted audit event | Protocol action / check |
|---|---|
| `OBJ_BIND` | Establish stable handle, initial abstract digest, schema, rights, and legacy provider. |
| `OP_INV` / `OP_RET` | Establish call intervals and real-time order. |
| `OP_COMMIT` | Give the unique linearization witness: call, epoch, state versions, abstract digests, and effect IDs. |
| `REPL_BEGIN` / `SNAPSHOT` / `DELTA_APPEND` | Identify bulk-copy frontier and the exact concurrent delta interval. |
| `ROUTE_PUBLISH` | Witness the atomic epoch switch and final frontier; emit from the route CAS/publication critical section. |
| `OLD_DRAINED` / `REPL_COMMIT` | Show no old provider can commit and when rollback retention may be released. |
| `CAP_GRANT`, `CAP_USE`, `CAP_REVOKE` | Replay the authority algebra and detect use after revocation or duplicated linear rights. |
| `EFFECT_PREPARE` / `EFFECT_COMMIT` | Correlate disk, network, and device effects with one call and fence token. |
| `FAULT`, `RECOVER_DECISION`, `ROLLBACK_PUBLISH` | Select the crash case and prove rollback uses a fresh epoch/current abstract digest. |
| `PROVIDER_ENTER` | Establish residual Linux dependence; a nucleus-owned retired-provider counter must agree with these events. |

An offline checker should reject a log unless every event maps to an enabled
TLA+ protocol action and all abstract transitions replay.  It should
independently check:

1. unique call, transaction, effect, and epoch IDs;
2. every `OP_COMMIT` falls between its invocation and return;
3. state versions form a chain and the contract interpreter recomputes the
   logged abstract digest;
4. old/new epoch tags are separated by the recorded frontier;
5. each acknowledged call and effect occurs once after recovery;
6. rights evolve only by explicit grant, transfer, and revoke;
7. PID, fd, and stable object ID remain unchanged;
8. post-cutover retired-provider count remains constant for the covered path;
9. no audit loss or unknown event exists; and
10. the independent application oracle (file bytes/digest, responses, network
    peer transcript) agrees with the nucleus trace.

For the first decisive KVM test, keep the same process and fd open while
multiple threads issue uniquely numbered reads/writes.  Exercise native epoch
`e`, eBPF v1 `e+1`, layout-changing v2 `e+2`, and injected candidate failure
followed by forward rollback at `e+3`.  Inject delays and faults at every TLA+
protocol action, not only after clean quiescent switches.  For volatile
component-fault claims, stay in one boot.  For power-loss claims, terminate the
VM at each journal point, reboot the same disk, and validate the recovered
trace and state before issuing new calls.

Current RCU publication can eventually be logged as `ROUTE_PUBLISH`, and RCU
acquisition can pin an epoch, but neither is an operation commit point.  Add a
version-checked nucleus operation/effect commit before claiming the first
correspondence.  Likewise, “zero retired Linux calls” is meaningful only after
complete mediation for the declared object path is established; a zero count
from incomplete instrumentation proves nothing.

KVM replay establishes that observed executions correspond to the model.  It
does not prove that every C execution does.  The paper should separate three
claims: the Iris theorem proves the model for all executions; TLC exhausts
bounded protocol instances and produces premise counterexamples; KVM traces
show the concrete artifact engaging the modeled transitions on real hardware
virtualization.

## Implementation shape that makes the proof fast

The formal audit recommends the following narrow waist for the next runtime,
because it minimizes both engineering and proof effort:

The converging first vertical slice is a direct instance of the model.  Under
the per-object mutex, `BEGIN` records snapshot `S` and frontier `b`; every
subsequent committed operation appends one ordered abstract delta.  The
candidate is a pure, helper-free transition function
`eval(S, op) -> (delta, result, effect-intents)`: a trap or rejected result is
an internal stuttering attempt because only the nucleus can commit its delta,
return, or effects.  `COMMIT` takes the mutex, chooses frontier `f`, replays the
exact suffix `(b,f]`, checks the reconstructed abstract state/invariant, and
publishes epoch `e+1`.  The capability FD retains immutable rights bounded by
the original grant.  Candidate failure either retries/uses the old provider
before publication, or invokes old code from the current abstract state at a
fresh epoch after publication.  Thus snapshot `S`, ordered deltas, aborted
pure attempts, rights non-amplification, and monotone rollback all correspond
directly to P2--P5 rather than needing special cases in the theorem.

1. A stable object table maps opaque generation-protected handles to one route,
   contract ID, authoritative state/log version, rights fragment, and epoch.
2. Components receive immutable input plus typed capability handles and return
   a proposed abstract delta, result, and effect intents.  They do not directly
   mutate authoritative shared maps or submit irreversible effects.
3. One nucleus `commit(call_id, expected_epoch, expected_state_version,
   delta, effects)` validates the contract/invariant, appends the operation,
   fences effects, and advances state once.  The same sequencer orders route
   publication.  This turns epoch linearizability into one compare-and-commit
   proof rather than proofs for every subsystem.
4. State schemas expose a canonical contract-level serialization.  Version
   migrators translate representations to/from that state or a typed delta
   log; a schema hash alone is never accepted as evidence.
5. Shared-invariant edges form explicit coordination domains.  Disjoint
   domains commute; only overlapping domains need a multi-object commit.
6. The legacy Linux adapter is just the initial provider behind this waist.
   Extension hooks are acceptable enrollment shims, but after enrollment every
   operation and effect must be accounted through the object record.

This design does not make the ambitious vision smaller.  It is the algebraic
boundary that lets one proof and one KVM trace vocabulary scale from a file to
network queues, schedulers, memory objects, syscalls, security state, and
drivers.
