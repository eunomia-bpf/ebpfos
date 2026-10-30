# Formal work: design

This is the current position of the formal work, as one text. It consolidates:
- the plan in [../docs/design.md](../docs/design.md) ("What is proven, and how");
- the decisions of 2026-10-28 recorded in [../docs/design/changes.md](../docs/design/changes.md).

Superseded wording stays in git history. The Lean development is indexed in [README.md](README.md), and the paper is in [paper/](paper/).

## Problem

The subject is a running system with these properties:
- it is concurrent and shares memory;
- several versions of its code run at once. A binding rule over each operation's context (global, per process or cgroup, per object, or any other rule) selects among them, resolved late at binding points;
- versions are switched and rolled back while the system runs.

The questions are which guarantees such a system keeps, and whether they can be obtained by static checks alone, with nothing checked or mediated at run time.

**Why it is hard.** Separation between versions usually comes from address spaces, virtual machines or a mediating runtime. Here none of these is available:
- memory is shared;
- threads truly interleave;
- code reads and writes objects directly.

Every guarantee must therefore be proved before the code runs.

**What existing theory covers.**
- Cordis (Shi, Zhang and Cui, arXiv 2608.25512) handles a temporal and a spatial dimension. It assumes that a runtime context mediates all shared state and that execution interleaves atomic steps. It has no versions per scope.
- Dynamic software update theory (Neamtiu et al., POPL'08; Hayden et al., VSTTE'12; Ginseng; Kitsune) covers time only, with one active version at a time.
- Kernel live patching (livepatch, kpatch, DynAMOS) has no formal guarantee.

The full positioning is in [../docs/related-work/](../docs/related-work/).

## Guarantees

Each guarantee below is obtained by static checks, with no run-time checks.

1. **Spatiotemporal version consistency (the floor).** Every execution is equivalent to one in which each logical operation runs entirely under one version configuration, the one resolved at its outermost binding point. A logical operation is a syscall, an operations-table call on an object, or an interrupt handler, together with the deferred work it queues.
2. **Per-scope refinement.** Each scope behaves as if it had its own system running its own versions. Shared state interacts only through declared contracts.
3. **Cross-scope non-interference.** A version bound in one scope cannot change what another scope observes, except through declared shared data and within its contract. This needs memory safety, which the verified tier provides. For the trusted and native tiers it holds under a stated trust assumption.
4. **Switch linearizability.** A switch takes effect at one instant per scope. Every logical operation lies entirely before it or entirely after it.
5. **Progress and rollback availability.** Every switch completes or rolls back in bounded steps once operations reach their boundaries. A previous configuration can always be restored, up to observational equivalence for I/O that has already happened. No entry point is ever left without a runnable version.
6. **State-transfer correctness.** A migration is a simulation between old and new states.
7. **Compositionality.** Adding or replacing a component needs only that component's own obligations.
8. **End to end, for the verified tier.**
   - The compiled eBPF is memory safe; the verifier proves this.
   - It refines its source. This is shown by translation validation for unmodified source, and by differential effects for changed source.

## Calculus

An operational semantics with:
- components, each with its dependencies, provided entry points and owned state;
- unbound versions, selection rules and cached operation decisions;
- link transactions, each with an inverse;
- logical operations with explicit boundaries;
- unmediated memory access;
- true interleaving of threads.

## Proof method

1. **Local two-version obligations.** A version is checked only against the version it runs beside or replaces:
   - **Shared invariants.** Each version preserves the other's representation invariant on every shared key it writes. This is a two-version rely-guarantee. Source/BTF scalar contracts now check matching layouts, field meanings and entry protocols, with every store inside both peers' intervals; the intervals may differ when the original invariant statically implies each new peer's entry invariant (`Core/StateContract.lean`, `runtime/link/state_contract.md`); separate component fragments naming one object are checked together against its original; complete writers, initial state and original locking/lifetime remain explicit owner obligations.
   - **Effects.** On shared keys, the two versions' effects are identical or they commute. Otherwise the effects are confined to keys the version owns.
   - **Backward compatibility.** Every state the new version can write is one the old version accepts, so rollback can resume from it.
   - **Boundaries and retirement.** Switching happens only at operation boundaries. Binding follows objects. Old code is retired only after quiescence.
2. **Composition theorem.** If every version satisfies its local obligations, then the guarantees above hold for any number of versions, in any scopes, under any sequence of switches and rollbacks.
3. **Extended results from Cordis.** Preservation, recovery exactness, ordering and resolution coherence are extended to scopes and true concurrency.

## Mixed trust

Verified, trusted and native components coexist.
- Each guarantee is stated relative to the assumption that the trusted and native components meet their contracts.
- Guarantees only become stronger as more components are verified.
- This part states what the eBPF verifier guarantees about the whole system when a verified program is linked into code that is not verified.

## Checkability

Every obligation is checked automatically on real code at link or deploy time. In eBPFOS the verifier and the link-time checks discharge them. Execution-context certificates now check declared entry contexts and lock, IRQ, RCU, reference and sleeping obligations over complete supplied CFGs; the Lean call-stack theorem proves typed calls respect those contexts. Actual entry typing, source coverage, resource identities and opaque Native effects remain producer obligations (`Core/ContextTyping.lean`, `runtime/link/context_contract.md`).

## Instances

1. **eBPFOS.** The main and hardest instance: shared memory, true concurrency and no mediation.
   - Every rule of the model names the kernel or runtime code that implements it.
   - Every assumption names the link-time check that discharges it.
   - The KVM interleaving stress tests check the guarantees differentially.
2. **An in-process shared-memory system.** For example, a plugin host or a multi-threaded server whose modules run different versions per connection or tenant. It keeps shared memory and the absence of mediation outside the kernel.
3. **A distributed rolling upgrade.** Its state is shared through storage and messages. It shows two things:
   - the obligations and the composition theorem do not depend on shared memory;
   - the theory applies to the practice of rolling upgrades.

## Mapping Cordis to eBPFOS

| Cordis | eBPFOS |
|---|---|
| component (d, p, e) | A component version. d: the callee entries and the owned or read types it uses. p: its entry points. e: its link actions, namely entry patches, operations-table bindings, side tables and migrations. |
| inverse held by the runtime | Unlink and rollback: the previous generation of each entry, the old tables, inverse migrations, and code kept until the stack check retires it. |
| fiber and lifecycle | One binding of a component version in a scope. Inactive = loaded; Reloading = link transaction in progress; Active = linked; Unloading = unlink or rollback. |
| committed view | The resolution, at link time, of each callee entry and type version the version depends on. |
| realms | Binding rules and the operations they resolve. |
| ordering theorem | A version links only when every dependency is provided. A provider is not unlinked while a linked dependent resolves it. |
| resolution coherence | A link transaction aborts and rolls back if a dependency changes underneath it. |

Where the kernel departs from Cordis's assumptions, and how each departure is handled:

1. **No mediating context.** Keys are taken statically: the owned types and the entry points. Effects come from the source effects analysis, and writes are confined to owned types.
2. **Steps are not atomic.** Each logical operation is made atomic with respect to version changes in three ways:
   - a task changes version only at its syscall boundary;
   - an object invalidates its cached decision only when no operation is in flight;
   - old code stays until the stack check retires it.
3. **Versions entangled on the same objects.** Versions follow objects. For global state and shared helpers, the effects must be identical or commute, or co-running is refused.
4. **Data effects cannot be reversed.** Objects keep their layout and code until they are freed (draining). Data written into shared objects must satisfy the original's contract.

## Paper

The paper is a LaTeX document in [paper/](paper/), aimed at a PL venue. Every theorem in it names its Lean theorem, and nothing is claimed without a checked proof. Lane FORMAL writes it together with the proofs.

Sections:
1. Problem and motivation: the guarantees, and their cost, which is zero run-time overhead.
2. The calculus.
3. The guarantees.
4. The local obligations.
5. The composition theorem and rollback availability.
6. Mixed trust.
7. Mechanization.
8. Instances: eBPFOS, an in-process shared-memory system, and a distributed rolling upgrade.
9. Evaluation:
   - the guarantees on real eBPFOS components, with versions bound per cgroup and per object;
   - the static checks on real kernel code and real versions of it;
   - known upgrade failures, for the distributed instance;
   - proof size;
   - checking cost.
10. Related work.
