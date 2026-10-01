# Design

The measured compilation choices and the recommended build algorithm are in
[`algorithm.md`](algorithm.md).

## Principle

Object identity and application-visible abstract state persist;
implementations may die. Linux is the bootloader, the first implementation of
every object, and the semantic oracle — not source text to be forced through
the BPF verifier.

## The two problems eBPFOS must solve

1. **Replaceable OS components.** Every live OS object (file, pipe, socket,
   task policy, block queue, ...) sits behind a stable handle and a typed
   contract; its implementation can be swapped at run time with checked state
   migration, atomic cutover and rollback while unmodified applications keep
   running.
2. **Automatic componentization of arbitrary kernel code.** Linux has no
   component boundaries: subsystems share one heap and pass raw pointers
   everywhere. Turning Linux code into components therefore means discovering
   object ownership, cutting boundaries, replacing cross-boundary pointers
   with handles, and mapping locks/RCU onto runtime primitives — automatically,
   not by hand-writing subsystems.

Both are required, and they meet at one interface: the component contract.
The componentizer's output format is the runtime's input format.

## Replacement model

A component contract is

\[
C = (I, O, A, \longrightarrow, Inv, Cap),
\]

where `I` and `O` are typed calls and results, `A` is abstract state,
`\longrightarrow` is the allowed transition relation, `Inv` is the invariant,
and `Cap` is the authority required by the implementation. A concrete
implementation is

\[
M = (X, \delta, \alpha), \qquad \alpha : X \rightarrow A,
\]

where `X` is concrete state, `\delta` executes calls, and `\alpha` maps concrete
state to the contract state. The running OS is

\[
K = (G, H, Q, \rho, e),
\]

with typed component graph `G`, stable object-handle routing `H`, uniquely
sequenced in-flight calls `Q`, capability ownership `\rho`, and epoch `e`.

Replacing `M` with `M'` using migration `\mu : X \rightarrow X'` is admissible
only if:

1. `\alpha_M(x) = \alpha_{M'}(\mu(x))` at cutover;
2. imports and exports satisfy the same contract or an explicit adapter;
3. `Cap(M')` is a subset of the authority delegated to `M`;
4. every call linearizes wholly in the old or new epoch, never both or neither;
5. the new implementation refines the contract's application-visible traces;
6. the old implementation remains rollback-safe until the new epoch commits.

A component is a package of 1..N independently loaded BPF programs; admission,
publication and rollback are atomic over the package
([`component-model.md`](component-model.md)).

## Non-negotiable direction

Componentization is fully automatic compilation of existing kernel code; no
component is rewritten by hand or by an AI agent. Every kernel component that
runs after handoff is eBPF accepted by the stock verifier. Native Linux is
only the bootloader and the semantic oracle.

## Architecture

```
┌──────────────────────────────────────────────────────────────┐
│ L1  Component runtime                                         │
│     handle registry · typed contracts · package admission ·  │
│     atomic epoch publication · state export/import/migrate · │
│     drain · rollback                                          │
├──────────────────────────────┬───────────────────────────────┤
│ L2  Compat components         │ L3  Clean components          │
│     generated from Linux C    │     verifier-strict restricted│
│     arena-SFI BPF             │     C / Rust → canonical BPF  │
│     safety = isolation        │     safety = verification     │
│     correctness = diff tests  │     correctness = diff tests  │
│                               │     (+ proofs where cheap)    │
└──────────────────────────────┴───────────────────────────────┘
        ▲ componentizer: Linux source + runtime state →
          ownership graph → boundaries → handles → contracts +
          migration functions → compat component packages
```

Run-time story: Linux boots and supplies every object. The componentizer's
compat components take ownership of objects one class at a time behind L1.
Clean components then hot-replace compat components through the same
replacement path. The host-dependency metric

\[
D_L(K,W) = E_{\tau \sim W}[\text{calls into retired Linux providers per operation}]
\]

is the progress measure; counting hooks, programs or verifier frontiers is not.

### L1 — component runtime

The kernel delta is the smallest policy-free substrate: typed component call
entries, an exclusive lease of each provider's state maps, a per-handle routing
table and call gate, transactional package admission, atomic epoch publication,
and generic effect services. The live route and per-call epoch lease are
kernel-side because native OS objects invoke them in kernel context. Userspace
loads and admits providers, quiesces the handle, exports and imports state,
then requests compare-and-publish or abort. The stock verifier checks every
program; root controls publication. Application behavior and migration
invariants are checked by contract oracles, not by declared image identity.

### L2 — compat components and the arena trade-off

Compat components keep Linux semantics by compiling the Linux code of one
object class to BPF whose private heap is one BPF arena. The arena is the
isolation boundary, so the trade-off must be stated honestly:

| Arena property | Consequence | Mitigation |
|---|---|---|
| Untyped pointers, any ALU, accesses confined to the arena | Safety is isolation (SFI), not verification; in-component UAF/type confusion is undetected | Differential testing against Linux; clean components replace compat ones |
| Faulting access to an unpopulated page loads 0 / drops the store | Bugs become silent wrong values | Populate eagerly; enable arena fault reporting; diff tests compare full results |
| 32-bit offsets, objects outside the arena not addressable | Linux objects owned elsewhere must be handles | This is exactly the componentizer's boundary cut |
| One arena per program, ≤ 4 GiB | No shared heap across components | Matches component isolation; shared core objects stay in a substrate component behind handles |
| Arena is designed to be user-mappable | Private kernel state could be exposed | Never map a component arena into user space |
| No `bpf_spin_lock`/RCU inside the arena | Linux locking must be re-provided | Runtime supplies arena locks and an epoch-based RCU replacement |
| vmalloc pages, not DMA-able | Drivers/MMU cannot hand arena memory to hardware | Hardware-facing effects go through typed KOperation primitives |
| 512 B stack, 8 call frames | Not solved by the arena | Measure in E1; upstreamable substrate change (arena stack) or componentizer splitting |

Whether eBPF is the right carrier for compat code is an open question decided
by experiment E1, not assumed.

### L3 — clean components

Clean components are written for verifiability: typed pointers (kptr/BTF),
BPF collections (lists, rbtrees), `bpf_loop`/`may_goto` loops, bounded state.
They are not generated by rewriting Linux code by hand or with AI agents;
the current plan produces every component by automatic compilation (L2).

### Componentizer

Input: Linux source (via clang/LLVM) plus a snapshot of live kernel state.
Output: a compat component package plus its contract. Steps: object
inventory → ownership/access graph (which code reads/writes which struct
fields) → boundary selection minimizing cross-boundary accesses → rewrite of
cross-boundary pointers into handle calls → lock/RCU mapping → state schema,
export/import and migration functions → arena-SFI BPF build. The share of
cross-boundary accesses converted to handles is the measurable progress of
problem 2.

Toolchain form: the componentizer is a set of LLVM passes run inside the
normal Kbuild, the way KASAN/KCSAN/KCFI instrument the whole kernel today. It
works on types, address spaces and ownership at the IR level and leaves code
generation to the LLVM BPF backend. No bytecode rewriting after code
generation, no matching of specific IR or instruction shapes, no regex over C
source on the product path; Python is limited to orchestration, reports and
tests. Experiment harnesses may cut corners but must say so.

Two front ends are measured on the same candidates: a separate `ebpf` arch
layer, and normal x86 Kbuild IR (layouts identical to the running kernel)
with machine operations lowered through the KOperation table before the BPF
backend. On 139 candidates the arch layer reached BPF codegen for 0 after four
rounds of generic headers, the x86 IR for 37; neither has an object admitted
by the verifier yet. The front end is chosen by verified and differentially
tested coverage, not codegen reach (analysis in `algorithm.md`).

### Automatic within a defined subset

Full automation for arbitrary kernel code is not claimed: ownership inference
is undecidable in general, shared core objects belong to no subsystem, and
synchronization is only partly inferable. The componentizer is fully automatic
within a measured subset. An object class or module is in the subset when its
private state is reachable from one anchor (ops table or `private_data`), all
its imports fall in the L1 service catalog or existing handle interfaces, it
has no inline assembly of its own, its locks guard only owned state or go
through lock services, and it blocks only through wait-queue patterns. The
coverage of this subset over all modules and object classes of a kernel build,
and the per-subsystem cost of every service added to grow it, are the
headline measurements of problem 2.

### Discovery, composition and granularity

Components are discovered from registered ops tables (BTF function-pointer
structs and their initializers), module boundaries (exported symbols), the
syscall table and callback registrations (timers, workqueues, notifiers, IRQ
handlers). Composition is automatic: each component's imports are matched by
symbol and BTF type to other components' exports or to L1 services, forming
the component graph `G`.

Granularity has three levels: the unit of replacement is one object class's
implementation or one module; the unit of verification is one BPF program per
entry (ops slot) with its subprogram closure; the unit of publication is the
package of all entries of a class, published and rolled back atomically. The
planner starts at class/module level, splits by entry when verifier limits are
exceeded, and merges classes that share heavily mutated state.

Package glue (call-frame wrappers, packaging, route method masks) must be
generated from the ops-table BTF and the planner contract, never written per
target. Upstream `struct_ops` already lets BPF implement kernel ops tables
with BTF-typed trusted arguments; generating one `struct_ops` registration per
ops-table type is the candidate route mechanism to evaluate against the L1
route.

### Whole-kernel coverage (operator requirements, docs/user-instruction.md)

Every running kernel part ends as eBPF; no native base is retained.

- Ordinary kernel C — every subsystem, driver and module, including the
  scheduler, MM, VFS, networking, and the verifier and JIT themselves — is
  compiled to canonical eBPF by the componentizer.
- Assembly, privileged instructions and blocking/context/memory-model
  operations that the eBPF ISA cannot express become KOperations: a vanilla
  eBPF proof/simulation sequence expresses the x86 operation's semantics and
  is checked by the verifier, and the JIT emits the corresponding native
  instruction bound to that semantics. A KOperation is a one-to-one execution
  cache of its owning eBPF component, never a separate component.
- The boot/root executor runs only until handoff.
- Verification bootstrap: before handoff the upstream verifier and JIT verify
  and compile every reachable component and the artifacts are frozen; after
  handoff new components go through one generated compiler portal to the
  isolated donor compiler service (reported as donor-assisted); then the
  Linux verifier and JIT sources are compiled into eBPF components and the
  donor is unmapped and reclaimed.
- Writable state comes only from admitted arena or map roots; state
  reification moves live kernel state into successor arenas with
  BTF-generated migration. The verifier confines every arena access; it does
  not type-check arena contents, so differential tests cover semantics.
- IRQ, softirq, timer and NMI code runs as non-sleepable eBPF programs with
  imports filtered by execution context.
- An inventory classifies every function, block, entry and state object as
  compiled or KOperation; anything unknown fails the build, and
  classification is never counted as execution.

### Whole-program build

The toolchain works like whole-program compilation for a new target rather
than per-driver porting: the upstream Clang LTO build yields whole-kernel IR
with layouts identical to the running kernel; symbols resolve inside the whole
program first; every function is lowered and verified as its own unit; the
main metric is the share of all kernel functions that compile to eBPF and pass
the stock verifier; failures are clustered by pattern and fixed once in the
compiler; components are cut along existing interfaces only after their
functions verify, then differentially tested and replaced at run time.

### Import resolution order

For each call the componentizer resolves, in order:

1. compile the callee's C into the component (helpers, library code);
2. bind to the export of an already compiled component;
3. a KOperation when the callee is assembly or a machine-level operation;
4. a native donor wrapper — transition only, counted as donor-dependent in
   `D_L`, never a final state.

Lock, reference and sleep contracts are needed only for step 4. In steps 1-3
the verifier checks the compiled code itself: mutex code compiled from C, with
its atomic instructions as KOperations on the same memory, interoperates with
the remaining native code during migration.

### Self-improving compilation loop

Each round compiles the whole target tree, records where every component
stops (codegen, verifier, differential test), clusters failures by pattern,
and adds only generic lowering rules or L1 services that cover every instance
of a pattern — never a per-function case, never weaker verification, never
bytecode rewriting that hides structure. A rule is kept only if whole-tree
pass coverage rises and differential results do not regress. The coverage
curve over rounds is the measure of progress.

## Prior systems we build on

- **KSplit** (OSDI'22) automates shared-state and synchronization analysis to
  isolate Linux drivers and generates the interface; the ownership analysis
  follows its field-level approach.
- **KFlex** (SOSP'24) pairs eBPF verification with a runtime-enforced heap;
  the arena compat tier is the same carrier idea on upstream BPF arena.
- **PROTEOS** (ASPLOS'13) and **Theseus** (OSDI'20) show live update with state
  transfer in OSes built for it; eBPFOS applies object-level live replacement
  inside a running monolithic Linux.

What is new is the combination: automatic decomposition of existing kernel
code into components plus live, rollback-safe replacement of individual
objects under unmodified applications, with Linux as the semantic oracle for
verifier-strict replacements.

Compat components keep Linux's own synchronization: locks stay kernel-side and
are reached through L1 lock-handle services, never as lock structs in arena
memory. Synchronization contracts are inferred only where they are needed —
the quiesce set for state transfer at cutover and the contract a clean
replacement must honour.

## Experiments that decide the design

Each runs in a real 4-vCPU KVM guest where execution matters.

- **E1 carrier feasibility.** Compile one whole Linux object class (pipe, then
  tmpfs regular file) to arena BPF with `may_goto` loops on the stock
  verifier. Output: the complete blocker list. If only stack/call-depth
  remain, propose the upstreamable substrate change; if many classes of
  blocker remain, eBPF is the wrong carrier for compat code and the design
  changes.
- **E2 ownership analysis.** For the same object class, compute the
  cross-subsystem access graph (struct fields × functions × subsystems).
  Output: number and kind of boundary crossings that must become handles;
  whether automatic boundary cutting is realistic.
- **E3 replacement loop.** A stock BusyBox process holds open descriptors
  while the object's implementation goes Linux → compat → clean, with an
  injected faulting migration that rolls back. Success: same PID/FD/OFD and
  inode, no lost or duplicated operation, zero post-cutover entries into the
  retired implementation.

## Terminal goal (long term)

The zero-native-C end state in [`zero-c-architecture.md`](zero-c-architecture.md)
remains the direction: every OS object owned by components, then CPU, IRQ,
MMU and device roots switched, then donor Linux unmapped. It is not the
current acceptance bar; L1–L3 and E1–E3 are.

## Abandoned route

The 2026-06 → 2026-10 "successor" route compiled the Linux execve closure to
one BPF unit and fought the upstream verifier instruction by instruction. Why
it could not converge, and the verifier-blocker taxonomy it produced, are in
[`history/successor-retrospective.md`](history/successor-retrospective.md).
