# Experiment Plan: atomic read/write provider split

## Decision

Admit one topology-changing RQ1 experiment.  An already-open tmpfs object moves
from one signed V2 provider that implements both reads and appends to an
atomically published pair: a read replica and an authoritative append provider.
The application keeps the same PID, inode, file descriptors, and rights.  The
experiment is positive only if the old provider is fully retired, the pair
survives a fault after the writer commits but before the reader catches up, and
the independent trace oracle observes no stale, lost, or duplicated operation.

This plan admits the formal model first.  Runtime implementation is gated on
the canonical model and its premise-removal mutants.

## Research Question

- RQ exactly as written in the paper: **RQ1 — Theory:** What local
  compatibility, state, authority, concurrency, and failure conditions are
  sufficient for component replacement to preserve whole-application
  observable traces under composition?
- Specific uncertainty: whether the current one-provider replacement rule
  composes when one node becomes two operation-specific providers with coupled
  state, rather than remaining one implementation behind one unchanged route.
- Why it matters: K42 explicitly leaves object splitting as a hard boundary.
  Without a real split, eBPFOS can still be explained as ordinary online object
  replacement plus a BPF implementation substrate.

## Paper-Value Admission

- Planned role: decisive RQ1 experiment and prerequisite for broader
  filesystem/network component graphs.
- Largest credible story unlocked: a signed, authority-conserving graph rewrite
  can change both implementation and topology while an unmodified application
  continues to use the same live Linux object.
- Strongest reviewer rejection addressed: the existing Native -> V1 -> V2 ->
  E3 -> E4 chain changes code and representation but never splits an interface
  or maintains a coupled invariant across separately replaceable providers.
- Independent evidence: atomic pair publication, authority partition, a
  machine-checked lag/recovery rule, operation-specific retirement counters,
  and an injected fault after one component has already committed.
- Positive decision: use the same graph transaction for later read/cache,
  protocol/transport, and policy/mechanism splits.
- Negative decision: retain the one-provider result, reject the compositional
  graph claim, and localize the first broken premise before adding subsystems.

## Mathematical Contract

Let the pre-split graph be

\[
G_0 = \{p_{rw}\}, \qquad A_0 = \alpha_{rw}(x_{rw}),
\]

and the post-split graph be

\[
G_1 = \{p_r, p_w\}, \qquad
A_1 = \alpha_w(x_w).
\]

The writer owns the authoritative append state.  The reader owns a private
replica.  Let `f_w` and `f_r` be their committed sequence frontiers and let
`L(f_r,f_w)` be the unique ordered delta suffix not yet acknowledged by the
reader.  New read acquisition is allowed only when

\[
open_r \Rightarrow
  f_r = f_w \land \alpha_r(x_r) = \alpha_w(x_w).
\]

During a pending append the writer may be ahead, but `open_r` is false and the
only legal recovery is replay of exactly `L`.  The application-visible append
linearizes at the writer commit.  Its syscall does not return, and no new read
can begin, until the reader acknowledges the same frontier or a fresh reader is
rebuilt and catches up.

Pair publication is one graph-epoch transition and requires

\[
\begin{aligned}
&f_r = f_w = f_{rw},\\
&\alpha_r(x_r) = \alpha_w(x_w) = \alpha_{rw}(x_{rw}),\\
&Auth(p_r) \cup Auth(p_w) \subseteq Auth(p_{rw}),\\
&Append \notin Auth(p_r), \qquad Read \notin Auth(p_w),\\
&signedPair(p_r,p_w,p_{rw},transition,policy).
\end{aligned}
\]

All calls capture one immutable graph epoch.  No call may select a reader from
one epoch and a writer from another.  The old provider is reclaimable only
after pair publication and drain of every pre-publication call.

The target trace property is

\[
Trace_{app}(G_0 \leadsto G_1) = Trace_{spec}(Read, Append)
\]

for the declared workload, together with authority non-amplification and zero
post-retirement control-flow, state, allocation, or authority use by
`p_rw`.

## Selected Mechanism

### Split transaction

1. Atomically claim two fresh signed grants.  The descriptors name distinct
   reader/writer roles, one transition ID, one predecessor content identity,
   one policy generation, and a joint pair identity.
2. Import the same immutable predecessor snapshot into private V2 maps for
   both candidates.
3. Replay every predecessor delta to both candidates in sequence order.
4. Close new predecessor acquisitions, drain old calls, and require equal
   candidate/frontier digests.
5. Publish one immutable graph object containing both bindings and one graph
   epoch.  Partial route publication is not representable.
6. Wake operation-specific waiters and retire the combined provider after its
   counters freeze.

### Post-split append

1. The route gate selects the writer and reserves the next global sequence.
2. The writer commits authoritative bytes and the nucleus records the exact
   immutable delta at that sequence.  This is the append linearization point.
3. While `f_r < f_w`, new reads wait without holding the publish gate.
4. The reader applies the same delta as an internal replica operation and
   acknowledges the sequence.  Only then may the append return and reads open.
5. A reader fault never replays the writer.  It fences reads, preserves the
   committed writer/delta frontier, rebuilds a fresh signed reader, and replays
   the missing suffix exactly once.

The nucleus routes, sequences, moves opaque deltas, and enforces gates.  It
does not decode the V2 map representation or implement file reads/appends.

## Rejected Shortcuts

- **One shared map with two programs:** lowest code cost, but it avoids coupled
  state migration and requires a new per-program map-write confinement proof.
- **Two routes changed by separate ioctls:** admits an observable mixed graph
  and cannot satisfy failure atomicity.
- **Best-effort asynchronous read replica:** exposes stale reads and weakens
  the current POSIX-visible trace claim.
- **Reader-first mutation followed by writer commit:** a writer fault leaves
  the visible replica ahead of authority; recovery is less local and can
  invent an append that never linearized.
- **Kernel-decoded byte copying:** makes native C the file implementation and
  invalidates the provider-extinction direction.

## Formal Model Gate

Add a bounded `ProviderSplit.tla` model with one stable object, a combined
provider, reader/writer candidates, graph epochs, writer/reader frontiers,
ordered deltas, signed pair state, authority sets, in-flight calls, and
retirement state.  The canonical model must check:

1. application trace refinement at every externally visible boundary;
2. atomic graph publication and single-epoch acquisition;
3. reader coherence whenever the read gate is open;
4. exactly-once writer sequence and delta replay;
5. authority conservation and operation-role separation;
6. no retired-provider acquisition or use;
7. failure recovery from writer-committed/reader-missing state; and
8. reachability of successful split, failed-reader recovery, and retirement.

Required mutants remove one premise each: partial pair publication, open reads
while lagging, dropped delta, duplicate replay, reader append authority,
writer read authority, mixed graph epoch, unsigned/wrong-predecessor pair,
writer replay during reader recovery, and retirement before drain.  Every
mutant must produce a counterexample under the declared bounds.

## Runtime Implementation Slices

1. Replace the route's single published binding with an immutable graph object
   whose combined form aliases both operations to one binding and whose split
   form contains distinct read/write bindings and frontiers.
2. Add a paired signed-admission transaction.  Claim/burn/consume of both
   grants is atomic, and both component roles are enforced at acquisition.
3. Reuse the existing snapshot, ordered-delta, drain, and recovery machinery
   to import/catch up both candidates and to rebuild only a failed reader.
4. Build role-specific V2 programs from the existing provider logic.  External
   dispatch permits only READ on the reader and WRITE on the writer; internal
   replica apply is separately typed and audited.
5. Extend status/history with graph epoch, pair identity, reader/writer
   content IDs, frontiers, lag, per-role calls, and predecessor retirement.
6. Extend the stock BusyBox/open-FD test with a reader process and an injected
   reader fault after a real writer commit.

## Threat Model And Negative Controls

The attacker controls userspace buffers, FDs, scheduling, loader crashes, and
old signed packages, and may race pair claim, copy, drain, publication, append,
reader catch-up, and control-FD close.  It may not modify the locked kernel,
forge the root signature, break SHA-256, or write arbitrary kernel memory.

The real kernel test must reject or safely recover from:

- one valid role plus one unsigned, stale, wrong-policy, wrong-predecessor, or
  wrong-pair descriptor;
- duplicate role, duplicate grant, swapped role, or amplified capability set;
- control-FD close before publication;
- writer commit followed by deterministic reader fault;
- stale/duplicate/out-of-order reader delta;
- retirement with an old call still in flight; and
- any legacy single-binding mutation after enforcing mode is active.

## Workload, Oracles, And Metrics

- Workload: the existing statically linked BusyBox parent and three append
  workers keep their open tmpfs descriptions; add one independent process that
  repeatedly reads validated prefixes through its already-open FD.
- Concurrency: four KVM vCPUs; operations must complete during candidate copy,
  predecessor drain, pair publication, and post-writer reader recovery.
- Ground truth: ptrace/syscall history reconstructs accepted appends and every
  read result.  The host checker rejects a stale prefix, a byte not justified by
  the history, a lost/duplicate append, sequence ambiguity, or identity change.
- Primary correctness metrics: exact final bytes, exact read prefixes,
  unchanged PID/FD/inode/rights, equal open-gate frontiers, consumed pair
  grants, frozen retired counters, and zero retired-provider use.
- Practicality metrics: split pause, append completion delay, maximum reader
  lag, recovery delay, delta bytes, CPU time, memory overhead, and added source
  lines.  These are descriptive until repetitions support distributions.

## Comparisons And Runs

| Run group | Role | Repetitions | Decision consequence |
|---|---|---:|---|
| current signed combined V2 | matched control | 1 clean rerun at final SHAs | isolates split overhead and new failure surface |
| split preflight | dependency | 1 | localizes model/runtime correspondence failures |
| split canonical | proposed | 3 | all must satisfy trace/authority/retirement gates |
| post-writer reader fault | integrated negative/recovery | in every canonical run | must catch up without writer replay |
| partial/stale/authority mutants | fail-closed controls | 1 each | any accepted mutant rejects the claim |

The exact kernel, initramfs, workload, schedule, and host checker must match the
combined control except for split roles and their evidence.  K42 is the closest
published protocol comparison; this cell tests the unsupported split boundary
rather than pretending a clean-slate PowerPC system is a runnable Linux
baseline.

## Execution And Completion Rule

- Authoritative command remains `RUN_ID=<id> make kvm-test` on Will with
  `/dev/kvm`, four vCPUs, the pinned kernel submodule, and signed packages whose
  private material stays outside Git and the initramfs.
- Formal checks and all premise-removal mutants pass before a kernel UAPI is
  frozen.
- Static/component/admission tests pass before KVM.
- One real preflight, three canonical split boots, and a clean matched combined
  control exit zero at committed parent/kernel SHAs.
- Raw result directories record command, hashes, config, KVM proof, graph
  identities/frontiers, syscall history, inventory boundary, status, stdout,
  and stderr.
- Any partial publication, stale visible read, writer replay, authority growth,
  object identity change, or post-retirement old-provider use is a hard
  contradiction, not a flaky retry.

## Expected And Alternative Outcomes

- Expected: the pair publishes atomically, appends linearize once at the
  writer, reads wait only while the replica lags, injected reader failure
  rebuilds/catches up without replaying the writer, and the old provider dies.
- Strongest alternative: coupled recovery requires a global transaction whose
  pause or native logic destroys the claimed local composition advantage.
- Contradictory result: the independent history admits a trace impossible for
  the abstract Read/Append object, or a declared authority/retirement invariant
  fails despite the model assumptions.
- Mixed result: correctness passes but disruption or engineering effort is too
  large; retain the theorem/mechanism evidence and reject the practicality
  claim until a different replication strategy is measured.

## Reproducibility Boundary

Git stores the model, mutants, source, plans, public schemas, validation
commands, and result adjudication.  Raw chats, result logs, generated packages,
private keys, credentials, and image contents remain in their declared runtime
stores.  Each validated implementation milestone is a separate commit and is
pushed before the next slice begins.
