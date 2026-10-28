# Spatiotemporal consistency

The original design, in its "What is proven, and how" section, planned to model the switching protocol on the dynamic-composition calculus of Cordis. No formal model exists in the repository yet. This document maps Cordis onto eBPFOS, states the consistency property eBPFOS needs, and lists what is missing. Source: Shi, Zhang and Cui, "A Programming Paradigm for Spatiotemporal Composability" (Peking University and DeepSeek-AI, arXiv 2608.25512), which is the theory under DeepSeek Harness.

## What Cordis gives

- **Two dimensions.**
  - Temporal composability: when a component is removed, its effects on the shared environment are completely reverted.
  - Spatial composability: dependencies are declared and managed reactively. A component activates only when what it depends on is provided.
- **Component.** A triple (d, p, e):
  - d, the dependencies it reads;
  - p, the keys it provides;
  - e, its effect function. Every context change it makes carries an inverse, which the runtime holds.
- **Fiber.** An instance of a component, with a lifecycle (Inactive, Reloading, Active, Unloading) and a committed view ω that resolves each dependency to a provider.
- **Rules.** Orchestration rules insert, retire and remove fibers. Lifecycle rules begin, iterate, finish, divert, leave and unload transitions.
- **Main results (Section 4.3).**
  - Preservation: the registry stays well formed.
  - Pairwise independence.
  - Recovery exactness (Theorem 68): running a fiber's accumulator leaves every other fiber's table as if that fiber had never begun.
  - Ordering (Theorem 70): a transition begins only when its dependencies are provided, and a provider withdraws only after its dependents have deactivated.
  - Resolution coherence (Theorem 71): a transition runs against one fixed resolution, or diverts and is fully undone.
- **Assumptions.**
  - Every shared location is bound at a key and mediated by the context. A location the system cannot reify as a key lies outside the theorems.
  - Provisions are disjoint within one realm (Section 4.4 relaxes this per realm).
  - Operations at a key shared by entangled fibers commute.
  - Each step is atomic.
  - Reversal restores bindings only up to the key's equivalence. Sent messages and allocator history are not rewound.

## Mapping to eBPFOS

| Cordis | eBPFOS |
|---|---|
| component (d, p, e) | component version: d is the callee entries and owned or read types it uses; p is its entry points; e is the link actions (entry patches, operations-table bindings, side tables, migrations) |
| inverse held by the runtime | unlink and rollback: the previous generation of each entry, the old tables, inverse migrations, and code kept until the stack check retires it |
| fiber and lifecycle | one binding of a component version in a scope. Inactive = loaded; Reloading = link transaction in progress; Active = linked; Unloading = unlink or rollback |
| committed view ω | the resolution, at link time, of each callee entry and type version the version depends on |
| realms (Section 4.4) | binding scopes: global, per cgroup, per object. The same entry point has different providers in different scopes |
| Ordering theorem | a version links only when every dependency is provided; a provider is not unlinked while a linked dependent resolves it |
| Resolution coherence | a link transaction aborts and rolls back if a dependency changes underneath it |
| entangled fibers with commuting operations | two versions that run at the same time on the same objects; their operations on shared keys must commute |

## The property eBPFOS needs

**Spatiotemporal version consistency.** Every execution is equivalent to one in which each logical operation runs entirely under one version configuration of the components it touches, and in which every scope sees its own configuration. A logical operation is a syscall, an operations-table call on an object, or an interrupt handler.

## Where the kernel departs from Cordis's assumptions, and the plan for each

1. **Kernel memory is not mediated by a context.** Code writes objects directly, with nothing added at run time.
   - Plan: take keys statically. Keys are the owned types and the entry points; effects come from the source effects analysis; a version's writes are confined to its owned types (write authority).
   - This replaces Cordis's runtime mediation with link-time proof.
2. **True parallelism and long in-flight operations.** A step is not atomic.
   - Plan: switch per operation boundary:
     - a task changes version only at its syscall boundary;
     - an object keeps its binding from creation;
     - old code stays until the stack check proves no frame is inside it.

   These boundaries make each logical operation atomic with respect to version changes.
3. **Entangled versions on the same objects.**
   - Plan: avoid entanglement. Versions follow objects, so the code of only one version ever operates on a given object.
   - What remains is global state and shared helpers. There the link-time compatibility check must show that the effects commute or are identical, or co-running is refused.
4. **Reversal of data effects.** Unlinking restores bindings, not the values a version wrote into objects. Cordis bounds its theorem the same way.
   - Plan: objects created by a version keep their layout and their old code paths until they are freed (draining).
   - Data written into shared objects must satisfy the original's contract (differential effects), so the old version can continue from it.

## Status and next steps

- **Status.** The design and this mapping exist; there is no formal model. Partial mechanisms are in place: link transactions with rollback, stack-checked retirement, per-task transition, per-object binding, and effects checks.
- **Next step 1, a model.** Build a small model of the eBPFOS calculus, in Lean, following Cordis's rules extended with scopes (realms), operation boundaries and static keys. State the consistency property and prove Preservation, Recovery exactness, Ordering and Resolution coherence for it.
- **Next step 2, links to the implementation.**
  - Every rule in the model must name the kernel or runtime code that implements it.
  - Every assumption must name the link-time check that discharges it.
  - The KVM interleaving stress tests check the property differentially.

## A general formal contribution (supplement, 2026-10-28)

Operator: "我们能先做出一个比较大的通用的形式化语义的贡献吗?"

The goal is a semantics of live, multi-version code replacement that is general and not tied to Linux, mechanized in Lean, with eBPFOS as its main instance.

1. **Calculus.** An operational semantics for a concurrent, shared-memory system:
   - components, each with declared dependencies, provided entry points and owned state;
   - versions and their binding scopes (global, per process, per object);
   - link transactions, each with an inverse;
   - logical operations with explicit boundaries;
   - unmediated memory access, which Cordis does not model;
   - true interleaving of threads.
2. **Property.** Spatiotemporal version consistency, stated as trace equivalence: every execution is equivalent to one in which each logical operation runs entirely under one version configuration, the one of its scope.
3. **Sufficient static conditions.** These are checked at link time, with nothing added at run time:
   - writes are confined to owned keys;
   - effects on shared keys are identical, or they commute;
   - binding follows objects;
   - switching happens only at operation boundaries;
   - old code is retired only after quiescence.
4. **Metatheorems.**
   - Soundness: the static conditions imply consistency for all executions.
   - Recovery exactness for link effects under rollback. Data effects are covered by draining.
   - Ordering and resolution coherence, extended from Cordis to scopes and concurrency.
5. **Mechanization and instances.**
   - The Lean development is checked by CI.
   - Instances: eBPFOS (kernel components), and one non-kernel system (a plugin host or an agent harness), to show generality.
   - Each eBPFOS rule names the code that implements it.

Related work to position against:
- Cordis: sequential interleaving, mediated context, no scopes or versions per process;
- DSU version consistency: Neamtiu et al. (POPL'08), Hayden et al. (VSTTE'12), Kitsune and Ginseng; these have one active version and no spatial dimension;
- DynAMOS and livepatch: no formal guarantee.

## Stronger guarantees (supplement, 2026-10-28)

Operator: "这个是不是还能有更强的保证? 你想想?"

Spatiotemporal version consistency is the floor. The target is the following stronger set. Each guarantee states what it adds and the static condition that carries it.

1. **Per-scope refinement.** Every scope observes behaviour that a single-version system running that scope's configuration could produce, as if the scope had its own kernel. Shared state interacts only through declared contracts. This is stronger than consistency because it relates whole observable traces, not single operations.
2. **Cross-scope non-interference.** A version bound in scope A cannot change what scope B observes, except through declared shared keys and within their contracts. This bounds the blast radius of a faulty canary. It needs memory safety (the verified tier) and effect confinement. For the trusted and native tiers it holds under the trust assumption, which must be stated.
3. **Switch linearizability.** A version change appears to take effect at one instant per scope, and every logical operation is entirely before or entirely after it.
4. **Progress and rollback availability.** Every switch either completes or rolls back in bounded steps once operations reach their boundaries. A previous configuration is always restorable, and the system is never left without a runnable version for any entry point.
5. **State-transfer correctness.** A migration is a simulation between old and new states, so the new version continues from the migrated state exactly as it would from its own history.
6. **Compositionality.** Proofs for components compose by rely-guarantee: adding or replacing a component needs only its own obligations, never a re-proof of the system.
7. **End to end, for the verified tier.** The compiled eBPF version is memory safe (the verifier) and refines its source semantics (translation validation for unmodified source, differential effects for changed source), so the guarantees above hold for the code that actually runs.

## The paper (supplement, 2026-10-28)

Operator: "这个 lane 要让它直接去写论文".

Lane FORMAL writes the paper together with the proofs. It is a LaTeX paper under `docs/paper/formal/`, aimed at a PL venue (POPL, PLDI or OOPSLA style).
- **Theorems.** Every theorem in the paper names its Lean theorem, and nothing is claimed without a checked proof.
- **Sections.**
  1. Problem: live multi-version replacement in kernels, plugin hosts and agent harnesses.
  2. The calculus.
  3. The properties above.
  4. The static conditions.
  5. The metatheory.
  6. Mechanization.
  7. Instances: eBPFOS, and a plugin host or agent harness.
  8. Evaluation: proof size; checking cost; and eBPFOS link-time checks applied to real kernel components and fixes.
  9. Related work: Cordis, DSU version consistency, livepatch and DynAMOS, rely-guarantee, and non-interference.

## Mixed-version safety: the topic of the formal work (supplement, 2026-10-28)

Operator: "形式化的部分能不能是一个通用的更大的更难的但是实际上很重要的问题?" and "可以, 先补进设计文档, 让 FORMAL 按这个写".

The formal work addresses a general problem, not only the eBPFOS switching protocol: **when can two versions of code run at the same time on the same state, and when can a system safely return to the old version after a change?**
- **Where old and new versions run at once.** Rolling upgrades, canary releases, feature flags, online schema changes, kernel live patches and plugin reloads all do. They share memory, storage or messages.
- **The gap.** No general theory says when this is safe, and practice relies on testing.

What the theory contains:

1. **Local two-version obligations.** A change is checked only against its previous version. The obligations:
   - **Shared invariants.** Each version preserves the other's representation invariant on every shared key it writes. This is a two-version rely-guarantee.
   - **Effects.** On a shared key, the two versions' effects are identical or they commute. Otherwise the effects are confined to keys the version owns.
   - **Backward compatibility.** Every state the new version can write is one the old version accepts, so the old version can resume from it. This is what rollback needs.
   - **Boundaries and retirement.** Switching happens only at operation boundaries, and old code is retired only after quiescence.
2. **Composition theorem.** Suppose every change satisfies its local obligations. Take any number of versions, bound in any scopes, under any sequence of switches and rollbacks, with true concurrency and no run-time mediation. The system then satisfies:
   - spatiotemporal version consistency;
   - per-scope refinement;
   - cross-scope non-interference;
   - switch linearizability;
   - rollback availability. The previous configuration can always be restored, up to observational equivalence for I/O that has already happened.
3. **Mixed trust.** Verified, trusted and native components coexist.
   - Each guarantee is stated relative to the assumption that the trusted and native components meet their contracts.
   - Guarantees only become stronger as more components are verified.
   - This part includes a statement of what the eBPF verifier guarantees about the whole system when a verified program is linked into an unverified kernel.
4. **Checkability.** Every obligation must be checkable automatically on real code at link or deploy time. In eBPFOS they are discharged by the verifier and the link-time checks, with nothing added at run time.

Instances:
- **eBPFOS.** The hardest instance: shared memory, true concurrency and no mediation.
- **A distributed rolling upgrade.** Its state is shared through storage and messages. It shows that the theory is general and has practical value.

For eBPFOS, the spatiotemporal consistency property and the stronger guarantees above become consequences of the composition theorem. The following are unchanged:
- the Lean mechanization;
- the rule that every theorem in the paper names its Lean theorem.

The paper (lane FORMAL) follows this main line:
1. Problem and motivation: mixed-version execution and rollback in practice, with evidence from studies of upgrade failures and from incident reports.
2. The calculus.
3. The local obligations.
4. The composition theorem and rollback availability.
5. Mixed trust.
6. Mechanization.
7. Instances: eBPFOS, and a distributed rolling upgrade.
8. Evaluation:
   - the obligations checked on real changes (kernel fixes in eBPFOS, and known upgrade failures for the distributed instance);
   - proof size;
   - checking cost.
9. Related work.

## Correction: the object of the theory is the running system (supplement, 2026-10-28)

Operator: "把理论的对象从"系统"换成"一次改动" 我觉不对? 是不是还是围绕改动和扩展? 也丢掉了有趣的保证吴运行时检查等等" ("吴" here means "无").

This corrects the framing of the section above. Its content stays.

- **Object.** The theory is about the whole running system: a concurrent, shared-memory system in which several versions of code run at once in different scopes. It is not about a single change, an upgrade procedure or an extension.
- **Headline.** Static checks alone give the guarantees that normally require separate systems or a mediating runtime:
  - **Per-scope refinement.** Each scope behaves as if it had its own system running its own versions.
  - **Cross-scope non-interference.** Scopes cannot affect one another except through declared shared data.
  - **Switch linearizability.** Every switch is atomic per scope.
  - **Rollback availability.** A previous configuration can always be restored.

  Nothing is checked or mediated at run time, and code reads and writes memory directly.
- **Why it is hard.** Separation usually comes from address spaces, virtual machines or a mediating runtime (the context in Cordis). Here none of these is available:
  - memory is shared;
  - threads truly interleave;
  - code writes objects directly.

  Every guarantee must therefore be proved before the code runs.
- **Local two-version obligations.** They are the proof method that makes the composition theorem checkable. They are not the subject of the paper.
- **Second instance.** It must keep shared memory and the absence of mediation. The instance is an in-process system, such as a multi-threaded server or database whose modules run in different versions per connection or tenant. It replaces the distributed rolling upgrade, whose state is mediated by messages and storage.
- **Motivation and evaluation.**
  - Motivation leads with the guarantees and their cost, which is zero run-time overhead. It does not lead with upgrade practice.
  - Evaluation covers:
    - the guarantees on real eBPFOS components with versions bound per cgroup and per object;
    - the static checks on real kernel code and real versions of it;
    - proof size;
    - checking cost.
