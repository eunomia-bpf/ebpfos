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
