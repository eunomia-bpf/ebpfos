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
│ L2  Compiled components       │ L3  Clean components          │
│     Linux C, one BPF program  │     verifier-strict restricted│
│     per function, data in     │     C / Rust → canonical BPF  │
│     place, BTF-typed access   │     safety = verification     │
│     safety = stock verifier   │     correctness = diff tests  │
│     correctness = diff tests  │     (+ proofs where cheap)    │
└──────────────────────────────┴───────────────────────────────┘
        ▲ componentizer: whole-kernel LTO IR → per-function units +
          imports → lifted machine operations / KOperations →
          components by ownership and ops tables → type versions +
          migration functions → component packages
```

Run-time story: Linux boots and supplies every object. Compiled components
take over the implementation of objects one class at a time behind L1.
Clean components then hot-replace compiled components through the same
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

### L2 — compiled components: data in place, static proof

Compiled components are Linux C compiled per function to BPF that the stock
verifier accepts. They work on Linux's objects in place: same memory, same
layout (the matching build's BTF), same locks and RCU. Accesses to kernel
objects are BTF-typed pointer accesses that the verifier proves, the same
model tracing and `struct_ops` programs use for kernel structs; type
information the lowering loses (pointers through integers, byte offsets
instead of fields, container-of casts) is carried or recovered from BTF.

Runtime checks are not a main path. An arena check only proves that an
access stays inside the arena, so code verified against an arena cannot be
rebound to kernel memory afterwards. The arena is used for component-private
state that Linux never shares, and as a diagnostic mode that separates
memory-typing failures from all others. A runtime-checked fallback for code
the verifier cannot prove is explicit, counted apart from verified functions,
and falls back to native on failure instead of returning substitute values.
Per-call copy-in with staged writeback (the current route for pointer
outputs) is a transition, replaced by direct typed access.

Code the verifier cannot accept as compiled is handled by the compiler and L1,
not left native:

- **Writes follow field ownership.** A component may write the fields it
  owns (from the ownership analysis), declared through the standard
  per-program-type field access declaration; offsets, sizes and types are
  still checked. This replaces per-call copy-in with staged writeback.
- **Pointer-tag idioms** (flag bits kept in pointer low bits) become typed
  KOperations that return a typed pointer.
- **Paired scopes split across functions** are linked into one component
  program, or tracked by L1 as caller-held state.
- **Loops without a provable bound** run as resumable bounded steps: the
  compiled loop keeps its state, returns after a bounded number of
  iterations, and the L1 entry re-enters it on the same CPU until it
  finishes. Each step is verified; no step falls back to native.

Attach mechanisms (fentry, freplace, ftrace redirection, `struct_ops`) are
only the vehicle for loading and verification. At run time a compiled
function is entered through its own entry: compiled-to-compiled calls are
linked directly, and native call sites into a compiled function call its
entry directly. The entry stub is generated from the same BTF contract the
verifier checked, so the proof still holds.

### L3 — clean components

Clean components are written for verifiability: typed pointers (kptr/BTF),
BPF collections (lists, rbtrees), `bpf_loop`/`may_goto` loops, bounded state.
They are not generated by rewriting Linux code by hand or with AI agents;
the current plan produces every component by automatic compilation (L2).

### Kernel versus toolchain

Only what must happen at run time inside the kernel is kernel code (L1, kept
small and policy-free); everything about how code is produced is the
compiler's job.

Kernel (L1):

1. **Direct call entry.** Upstream has no way to call a BPF program like an
   ordinary C function with typed arguments; fentry, freplace and `struct_ops`
   are attach mechanisms. L1 provides one generic entry: a native call site
   or another component calls a bound slot, which enters the JITed program
   with the C calling convention. Bindings are set when a component is
   published. Redirection through ftrace remains a diagnostic only.
2. **Binding, epochs and rollback**: atomic rebinding of entries, drain of
   old calls, rollback on failure.
3. **Authority tables supplied by the toolchain**: callable native functions
   (standard kfunc registration) and writable fields per component (standard
   per-program-type field access declaration).
4. **KOperation emission in the JIT**: the verifier checks the proof sequence,
   the JIT emits the bound native instruction (generic, as for `xadd64`).
5. **Re-entry of resumable steps** for loops without a provable bound.

Toolchain (LLVM passes in C++, libbpf's C API for BTF; Python only for
orchestration, reports and tests): per-function compilation, the native cut
and import resolution, static linking within a component, BTF type
recovery, each function's entry calling convention emitted while compiling
it, per-instruction lifting and KOperation selection, component discovery,
ownership, type versions, migration code, the authority tables, and the
resumable-step split of loops.

Not used: changes to verifier rules or limits, Python or regular-expression
generators, per-shape hand-written stubs, per-call copy-in with staged
writeback, and post-codegen rewriting of BPF objects.

### Componentizer

Input: Linux source through the upstream Clang LTO build, plus the running
kernel's state for migration. Output: per-function BPF objects with their
import bindings, components grouped from them, contracts, type versions and
migration functions. Steps: whole-kernel IR → one unit per function, callees
as imports → machine operations lifted per instruction or bound to
KOperations → stock verifier → components by ownership and ops tables → type
versions and BTF-generated migration functions → component packages.

Toolchain form: the componentizer is a set of LLVM passes run inside the
normal Kbuild, the way KASAN/KCSAN/KCFI instrument the whole kernel today. It
works on types, address spaces and ownership at the IR level and leaves code
generation to the LLVM BPF backend. No bytecode rewriting after code
generation, no matching of specific IR or instruction shapes, no regex over C
source on the product path; Python is limited to orchestration, reports and
tests. Experiment harnesses may cut corners but must say so.

The front end is the normal x86 Kbuild IR (layouts identical to the running
kernel); a separate `ebpf` arch layer reached BPF codegen for 0 of 139
candidates and was dropped (analysis in `algorithm.md`). Inline assembly is
parsed with LLVM's X86 MC layer and lifted per instruction; instructions with
no eBPF meaning become one KOperation per opcode.

### Automatic within a defined subset

Full automation for arbitrary kernel code is not claimed: ownership inference
is undecidable in general, shared core objects belong to no subsystem, and
synchronization is only partly inferable. The componentizer is fully automatic
within a measured subset. An object class or module is in the subset when its
private state is reachable from one anchor (ops table or `private_data`), all
its imports fall in the L1 service catalog or existing handle interfaces, its
machine operations lift or bind to KOperations, its locks guard only owned state or go
through lock services, and it blocks only through wait-queue patterns. The
coverage of this subset over all modules and object classes of a kernel build,
and the per-subsystem cost of every service added to grow it, are the
headline measurements of problem 2.

### Component model: units, data and versions

Units:

- **Compilation unit: one function.** Each function is compiled and
  diagnosed as its own unit. A callee that exists natively is an import, bound to the
  callee's compiled export when that verifies, otherwise a counted native call
  (`D_L`); indirect and static calls go through typed dispatch over their
  whole-program candidate set. Progress accumulates per function, not per
  call tree.
- **Component, the unit of replacement and upgrade: one object type, the
  functions that own or write it, and the ops tables it registers.**
  Components are discovered automatically from field-level ownership (which
  functions write which struct fields, as in E2 and KSplit) and from
  registered ops tables, exported symbols, the syscall table and callback
  registrations. Interfaces are BTF function types, ops-table types and
  struct types; composition matches imports to exports by symbol and BTF type.
- **Publication unit: the component package**, admitted, published and rolled
  back atomically ([`component-model.md`](component-model.md)).
- **Link and load unit: the component, not the function.** Per-function
  compilation is for diagnostics, caching and incremental progress; loading
  one program per function would fragment the kernel into thousands of
  programs and copy callee bodies into every caller. A component is one BPF
  object with one program per entry; member functions are subprograms,
  global (verified once per program against their BTF signature) where that
  verifies on its own, otherwise static and verified in caller context, since a global
  function loses caller facts such as argument ranges. Each entry program
  contains one copy of every member it reaches, regardless of call-site count.
  A member shared by several entries is either copied per entry or given its
  own dynamically reached entry; choose by measured duplication and call cost.
  Calls across components
  are dynamically linked by symbol, BTF type and type versions through the L1
  component entry, the same handle-bound path native callers use, because
  stock `freplace` cannot target an extension or update a link atomically.
  Components load in dependency order (cycles: stubs first, bound after);
  replacing one rebinds its handle under L1 epochs with rollback, so importers
  are not reloaded. Calls into native code
  remain counted transitions until the callee is compiled.

Data placement: Linux objects stay in Linux memory in native layout and are
shared, never copied per call. Compiled code reaches them through BTF-typed
pointers. Component-private state lives in maps or an arena. An object that
crosses a component boundary is a typed pointer with owned or borrowed
semantics, mapped onto the verifier's reference tracking (acquire/release).

Versions are per type. A struct's version is the hash of its BTF layout
(field names, types and offsets); each component records the type versions
it reads and writes. Binding checks them: equal versions share memory in
place with zero copies; different versions are refused, or an upgrade runs a
BTF-generated migration `\mu` once at the quiesce point of the replacement
model, like a schema migration, never a per-call conversion.

Relation to the WebAssembly component model: interfaces (BTF in place of
WIT), resource handles with own/borrow semantics, versioned packages and
composition by interface carry over. Shared-nothing memory and per-call
lift/lower do not: kernel objects are deep, shared across CPUs and
synchronized by locks and RCU, and a native call costs a few nanoseconds, so
copying at every boundary would change both performance and concurrency
semantics. Safety comes from the verifier's static proof, not from memory
isolation.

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
- Linux objects stay in place in native layout; compiled code reaches them
  through BTF-typed pointers proved by the stock verifier. A layout change
  goes through a BTF-generated migration at the quiesce point; component-
  private state lives in maps or an arena.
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
main metric is the number of executed functions that run composed in place of
native with identical output, with compile and verifier counts as supporting
numbers; failures are clustered by pattern and fixed once in the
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
  eBPFOS instead proves typed accesses to in-place kernel data statically and
  keeps the arena for component-private state.
- **PROTEOS** (ASPLOS'13) and **Theseus** (OSDI'20) show live update with state
  transfer in OSes built for it; eBPFOS applies object-level live replacement
  inside a running monolithic Linux.

What is new is the combination: automatic decomposition of existing kernel
code into components plus live, rollback-safe replacement of individual
objects under unmodified applications, with Linux as the semantic oracle for
verifier-strict replacements.

Compiled components keep Linux's own synchronization on the same objects:
lock code compiled from C, with its atomic operations lifted or bound to
KOperations, interoperates with the native code that remains. Synchronization contracts are inferred only where they are needed —
the quiesce set for state transfer at cutover and the contract a clean
replacement must honour.

## Experiments that decide the design

Each runs in a real 4-vCPU KVM guest where execution matters.

- **E1 carrier feasibility.** The BusyBox executed-function set
  (`experiments/m2-busybox-set`) measures how many functions compile, pass the
  stock verifier and run composed, with failures clustered by cause; the
  share of verifier rejections that are lost type information versus code the
  verifier cannot prove decides how far static proof carries.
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
