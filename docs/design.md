# Design

This document describes only the end state. It contains no transitional
mechanism and proposes none: nothing whose purpose is to let native Linux C
and eBPF components coexist at run time (see "Not part of the design").
History and abandoned routes are in [`history/`](../archive/history/).

## End state

eBPFOS is an operating system kernel in which every piece of kernel code is an
eBPF program, produced automatically by compiling unmodified Linux source,
statically verified, JIT-compiled, organized into components, and replaceable
while the system runs. The only machine code that is not compiled eBPF is the
set of KOperations: single machine instructions whose semantics an eBPF proof
sequence states and the verifier checks, emitted by the JIT in their place.

## Required properties

Every design decision below must keep all of these at once. Each line names
the property, the hard part, and the decision that answers it.

| # | Property | Hard part | Decision |
|---|---|---|---|
| P1 | **All code is eBPF** (except KOperations) | Assembly, privileged instructions, hardware entry, context switch; the verifier and JIT themselves | Inline and file assembly is lifted per instruction (LLVM MC); instructions with no eBPF meaning are KOperations, one per opcode; entry, switch and the verifier/JIT are compiled like everything else |
| P2 | **Automatic** | Kernel C was not written for a verifier | Only generic compiler rules keyed by IR, BTF and kernel idioms; no per-function cases, no hand or AI rewriting, no generator scripts on the product path |
| P3 | **Statically verified** | Kernel idioms the verifier cannot follow (locks, allocation and ownership, lists and container-of, per-CPU, RCU, user copies, tagged pointers, unbounded loops, field writes) | Each idiom is lowered to a form the verifier checks (the stock verifier plus one generic, upstreamable rule for typed pointer stores; see Verification), with a written soundness argument and pilots (`docs/idioms/`); no runtime checks as a path to admission; verifier limits raised only where the whole image needs it |
| P4 | **Semantically equal to the Linux it came from** | Lifted instruction semantics, idiom lowerings, the memory model (atomics, barriers, RCU ordering) | Every lowering preserves the source's observable behavior and ordering; differential tests compare against the same Linux built natively, run separately as an oracle |
| P5 | **Components: discovered, composed, safely replaceable at run time** | Shared types across components, live state, many versions, calls and waits in flight, references to old code, switching the components the switch itself uses | Components by field ownership and ops tables; linking by BTF type and type version; the switching rules in "Safety" (verified before switch, abstract state preserved, whole-call epochs, rebound entries, restartable waits, rollback) |
| P6 | **Performance close to native** (see Performance) | Cross-component calls, lost cross-component inlining, verification and load time at kernel scale, memory | Calls inside a component are direct BPF calls; calls across components are bound at publication to direct calls; inlining and linking happen inside components; verification is per function and cached by content |
| P7 | **Correct execution contexts** | SMP, preemption, interrupts, softirq, NMI, sleeping rules | Each entry is typed with its context; the verifier's existing context rules (sleepable versus not, IRQ and RCU state, lock state) apply; a component's allowed operations follow from its context type |
| P8 | **Hardware and bootstrap** | Boot, exception/interrupt/syscall entry, page tables, MMIO, DMA; verifying the verifier | The image is built ahead of time from eBPF and boots running it; entries are KOperations plus compiled code; page-table and device accesses are typed fields and KOperations; the verifier and JIT are themselves compiled components |
| P9 | **Whole-kernel scale** | Thousands of functions, tens of thousands of types, build and verification cost | One whole-program LTO build; per-function compilation units, per-function verification, content-addressed caching; failures clustered and fixed once in the compiler |
| P10 | **Per-process kernels** | Objects shared between processes, interrupts and kernel threads, layouts of shared types, two implementations running interleaved on the same objects | Kernel views resolved late, by rule, at task entries, object operations and deferred work; three levels of difference, each with its correctness condition (see "Per-process kernels") |

## Architecture

```
hardware entry (boot, syscall, exception, interrupt)  ── KOperations
        │   binding points resolve the kernel view late, by rule
        ▼
eBPF components  ── compiled from Linux C, verified, JIT-compiled
   │   calls inside a component: direct BPF calls
   │   calls across components: bound at publication by BTF type + version
   ▼
component runtime (itself eBPF + KOperations): loading, linking, epochs,
migration, rollback, context typing
```

### Compilation

Input is the upstream Clang LTO build of the configured kernel, so layouts are
exactly those of the source. Each function is a compilation unit; units are
grouped into components and linked there. Assembly is lifted per instruction
through LLVM MC and section conventions (alternatives, exception tables,
jump labels, bug tables) are interpreted from the kernel's own headers.
Kernel idioms are lowered by C++ LLVM passes to their verifier-native forms.
All of this is compiler code (LLVM passes in C++, libbpf's C API for BTF).

### Components, data and versions

- **Safety units are the function and the type.** A function is the unit of
  compilation and verification; the unit of replacement is its component, the
  function with its private inline, `noinstr` and unpatchable members
  ([components.md](design/components.md)). A function's baseline write authority
  is the set of fields its own source writes, computed from the IR; option F
  widens it to the type level ([verifier-scope.md](design/verifier-scope.md)). A type is the unit of data
  versioning: the functions that read or write a type's layout are computed
  from the IR, not chosen.
- **Components are named groups of functions, not safety boundaries.** They
  are formed automatically: each patchable function with its private members
  is one minimal component, and a shared member selects every holder in one
  transaction ([components.md](design/components.md)). They
  name what is loaded, linked and replaced together (one filesystem, one
  scheduler class, one driver, one protocol). A poor grouping costs
  performance or convenience only; verification, write authority and
  switching rest on functions and types.
- **Loading and linking.** One BPF object per component, one program per
  entry, members as subprograms (global where they verify on their own,
  otherwise static in caller context). Calls across components bind at
  publication by symbol, BTF type and type version.
- **Linux's own mutable call bindings are bindings of the runtime.** Static
  calls (including the tracepoint call sites built on them) are direct calls
  whose target Linux changes at run time. They compile to the same bound
  direct calls as calls across components: the binding's prototype is the
  BTF type of its definition; its target set comes from the IR (the
  initializer and every update site, and for registration interfaces the
  registered functions recorded in the effect ledger); every target is a
  verified function of that prototype; an update is published like a switch
  (verified target, rebinding at a quiescent point, rollback). The 8-byte
  trampolines Linux emits for them are not compiled; their meaning is the
  binding.
- **Calls through function pointers are compiled, not trusted.** A call
  through field `f` of type `T` (an ops-table method, a stored callback) has
  as target set every function stored into `T.f`: initializers, stores
  found in the IR, and registrations recorded in the effect ledger. Every
  target is verified against the BTF prototype of `T.f`. The call compiles
  to BPF `callx`: the verifier types it by the BTF prototype of `T.f` at load
  time and the JIT emits the native indirect call, so the target set need not
  be closed ([compilation.md](design/compilation.md)).
- **Data stays where it is, in one memory, typed by BTF.** Code accesses
  objects through typed pointers; nothing is copied per call.
- **Versions.** A type's version is the hash of its BTF layout. At any epoch,
  each shared type has exactly one live version (a type whose objects are
  reachable only within one kernel view has one per view, see "Per-process
  kernels"), and every component that reads or writes that type's layout was
  compiled against it; linking refuses a mismatch. Changing a layout is one epoch: quiesce the functions that touch
  the layout, migrate every live object of the type with the BTF-generated
  migration, publish every function compiled against the new layout
  together, and roll back on any failure. For types with very large live
  populations the migration may run per object on first access within the
  epoch, using a per-object version tag.

### Verification

The stock verifier, extended by generic, upstreamable rules (typed pointer stores,
kfunc-style argument contracts for compiled global functions, and the later rules in
[design/changes.md](design/changes.md)), checks every
program.

**Current state (operator, 2026-11-04: "你应该先把我们的新增的都删掉, 先不允许增加. 设计文档里面说的留下了变成等待增加但是先不增加. 继续都删掉, 不要留着").** Every check added to stock Linux is being deleted, and none may be added for now, including the checks this document describes. Those stay here as pending, to be added later only on the operator's word: typed pointer stores and write authority, global function contracts, the trusted tier for native sequences, loop protocols, the differential effects contract, link-time type versions, entry context typing, and the admission conditions of safe switching. A separate verifier and any check may be developed only in the top-level `verifier/` folder, which the current pipeline does not use. Until they return, "verified" means only that the kernel's verifier accepted the function, and the safety properties below are goals, not current guarantees. That verifier is wider than stock in places: for example `check_component_field_authority` in kernel/bpf/verifier.c returns 0, and component BTF field writes return before `btf_struct_access`. The pending checks exist as standalone analysis in the top-level `verifier/` folder, connected to nothing in the pipeline (operator, 2026-11-09: "也要做, 但不要接入现在的 pipeline"). KOperation proofs for inline-assembly native sequences are approved and back in work (operator, 2026-11-13: "内联汇编,审核第四次提出: 去做, 另一个 assistant 去干活"); they let the verifier accept a native sequence through its KOperation semantics.

**2026-11-22 (operator: "你可以实现, 但不要急着接入 pipeline").** The obligations of a changed version that the model's guarantees take as premises and the stock verifier leaves open (the differential effects contract, the admission conditions of safe switching, a verified verdict where a scope asks for verified code) are implemented as one standalone checker that reports per obligation. It is called by no pipeline and refuses nothing; adding it to admission still waits for the operator's word.

**Current state (2026-12-31, `main`).** The historical 2026-11-04 and 2026-11-22 notes above remain verbatim for provenance. On current `main` (kernel pin `ebpfos/v7.1.8@342807e6f3d6`), verification separates two explicit publication policies: `BPF_POLICY_SAFE` enforces strict safety checks (rejecting 539/539 negative and forged-contract tests), while `BPF_POLICY_LIVEPATCH` supports trusted upstream live replacement and reaches 24,362 / 31,692 (76.9%, or 80.6% within verifier budgets) verified functions on `04-isolation` ([2026-12-26 census](../experiments/measure/rungs/04-isolation/2026-12-26/analysis.md)). As documented in [formal/Core/PaperClaims.lean](../formal/Core/PaperClaims.lean) (174 files, ~42K lines, 2,182 theorems and lemmas, zero `sorry` or custom axioms) and [formal/mapping.md](../formal/mapping.md), verified components do not themselves originate memory-safety violations, whereas calls crossing into `trusted` callees remain in the trusted tier.

 Admission comes only from static
proof: type information the compiler loses is carried or recovered from BTF,
and each kernel idiom has a lowering whose soundness is argued in
`docs/idioms/<idiom>.md` and shown on real functions. Pointers that enter a
component's entry are typed by the entry's context and BTF signature, and the
callers that supply them are verified components or hardware entries.

**Memory model** ([decision](../archive/history/idioms/memory-model.md), operator 2026-10-10).
Kernel code loads pointers from objects and writes through them. Pointers
loaded from BTF-typed objects therefore stay typed, and the one verifier
extension checks every pointer store: the stored value must be a pointer of
the field's BTF pointee type (or NULL where the field allows it), in the
field's address space, backed by a live reference, RCU scope or ownership
transfer wherever the verifier models one; and a function writes only the
fields in its write-authority set, which L1 checks. The rule only adds
checks, is generic and upstreamable, and changes no verifier budget. Object
lifetime beyond what the verifier models follows the Linux source's own
locking, RCU and reference-count discipline, which compilation preserves
(see "What is proven, and how"). Destination validity is checked too: each
pointer field carries a nullability fact inferred from every writer in the
image, NULL stores into non-null fields are rejected, and a pointer loaded
from a nullable field is a write destination only after a source NULL check.
Where a fact cannot be inferred, a type- or field-level safety-proof
annotation, kept in one separate file and checked at every store, may state
it; annotations add obligations, never assumptions.

**Global function contracts** (operator 2026-10-12). Calls between compiled
global functions may carry the verifier's kfunc argument-contract vocabulary
(pointer and byte-count pairs, nullability, trusted pointers, reference
acquire and release): every call is checked with the existing kfunc checking
code and the verified callee is checked assuming the contract. Compiled
functions are never registered as real kfuncs, since a kfunc body is not
verified. Bulk copies whose extent is another argument are single-instruction
KOperations with such a contract, so no body needs a relation between a
pointer extent and another register.

### Execution

Entries are typed by context (task, softirq, hard interrupt, NMI, boot) and
whether they may sleep. Loops are proven to terminate from source progress
contracts (option E, [verifier-scope.md](design/verifier-scope.md)); nothing is
inserted into a loop. Machine
operations (interrupt state, control registers, TLB, cache, timers, port and
MMIO access, atomics without an eBPF form) are KOperations.

### Bootstrap

The upstream verifier and JIT run at build time on every component of the
configured kernel. The JIT emits relocatable machine code, which is linked
into the image in place of the native function bodies, with each function's
tier recorded. The machine boots that image, so the eBPF-compiled code runs
from the first C function; in the end state only assembly entry code and KOperations stay
native, and in the staged plan so do functions the LLVM BPF backend or the JIT cannot
emit ([staged-plan.md](design/staged-plan.md)). After boot the same verifier and JIT, themselves compiled components,
admit new versions. There is no separate loader or handoff.

## Safety

Safety here means the kernel cannot crash, corrupt memory or hang because of
any component's code, nor because a component is switched while the system
runs. Four properties, all established before a component runs:

1. **Memory safety.** Every access stays within a known type and bounds; the
   verifier (stock plus the typed-store rule) proves it per function.
2. **Termination.** Every loop is proven to finish from source progress
   contracts (option E); nothing is inserted into a loop.
3. **Component boundaries.** A component writes only the fields its
   component owns; it calls other components only through their typed,
   declared exports.
4. **Safe switching of any component at run time.** Replacing component `M`
   by `M'` (implementing contract `C`, with concrete state `x`, abstraction
   `\alpha`, migration `\mu`) is admitted only if:
   - `M'` is verified and links against the current type versions before
     anything changes;
   - `\alpha_M(x) = \alpha_{M'}(\mu(x))` at the switch: the migration
     preserves the abstract state, and the migration itself is a verified,
     BTF-generated component;
   - every call runs entirely in the old or entirely in the new version:
     the switch rebinds entries and then waits until every CPU and task has
     passed a quiescent point outside `M` (as RCU and kernel livepatch do), so
     ordinary calls pay nothing for switchability; `M` is retired after that
     grace period;
   - every effect `M` has on the rest of the system is recorded with its
     inverse (an effect ledger, after Cordis's revertible effects): each
     registration `M` performs (ops tables, callbacks, timers, work items,
     notifiers, interrupt handlers, sysfs entries) is compiled from the
     kernel's paired register/unregister idiom into a recorded effect owned by
     the version that made it, pointing at `M`'s published entries; switching
     rebinds these effects to `M'`, and removing a version reverts all of
     them, so nothing keeps a raw address of retired code;
   - a call that sleeps inside `M` (a wait) resumes at a defined restart
     point: waits are entry-level restart points, so a long wait does not pin
     the old version indefinitely;
   - type layouts change only together with every component compiled against
     them (one version per shared type per epoch, one per view for
     view-private types);
   - any failure before the epoch commits restores `M` unchanged.

   Components the switch itself relies on (the runtime, the scheduler, the
   allocator, the verifier and JIT) switch through the same protocol at a
   quiescent point where the switching code does not depend on the component
   being replaced; their protocol is designed and tested like any other
   idiom.

What the verifier does not prove is functional correctness: that the
compiled kernel behaves like the Linux it came from. That rests on faithful
lowering (P4) and on differential tests against native Linux run separately.

### What is proven, and how

| Property | Established by |
|---|---|
| Memory safety and termination of every function | The verifier (stock plus the typed-store rule), assuming the contracts of the trusted primitives |
| Object lifetime | Checked where the verifier models it (references, RCU scopes, ownership transfer); otherwise it follows the Linux source's own discipline, which compilation preserves; not proven in general |
| Switching protocol: whole-call versions, no use of retired code or data, effect ledger rebinding and reversal, rollback, one type version per epoch | A formal model and proof built on the calculus of dynamic composition of Cordis (revertible effects, reactive coeffects), extended with concurrent in-flight calls and quiescence, versioned shared state with migration, and verifier-proven components |
| Migrations | One theorem over the migration generator: for every supported layout change (add, remove, reorder, rename, widen), the generated migration preserves every retained field's value and sets declared defaults |
| KOperations | Per-operation proof that the emitted instruction implements the semantics its proof sequence states |
| Compiled code behaves like its source | Faithful lowering, translation validation where the same source is recompiled, and differential tests against native Linux run separately |
| A different implementation is equivalent to the old one | Not claimed in general: interface contracts and differential tests, or a per-component refinement proof where needed |
| Per-process variants are correct together | Level 1: semantics-preserving compilation of the same source plus recorded specialization assumptions; level 2: ownership and reachability analysis showing the objects stay within the view; level 3: a proof in the same formal model that both implementations keep layout, lock protocol and invariants under interleaving |

## Performance

The target is performance close to the native kernel built from the same
source. Data is not copied and layouts are identical, so the remaining costs
and their answers are:

- **Code quality.** LLVM optimizes the IR at O2 before the BPF backend; the
  JIT maps BPF instructions one to one. BPF has fewer registers and no vector
  instructions; string and copy loops use single-instruction KOperations
  (for example `rep movsb`), and the cost is measured per function against
  the native build.
- **Calls.** Calls inside a component are direct BPF calls. Calls across
  components are bound at publication to direct calls (call sites patched to
  the callee's entry), with no lookup, counter or trampoline on the path.
- **Switching costs nothing per call.** Safe switching uses quiescent-state
  detection (see Safety), not per-call accounting.
- **Inlining.** LTO inlines freely inside a component; partitioning keeps hot
  call edges inside components, so the inlining lost at component boundaries
  is on infrequent paths.
- **Verifier-shaped code.** Nothing is inserted for the verifier: null checks
  and bounds come from the source or from verifier facts (BTF tags and
  contracts), and loops terminate by source progress contracts (option E;
  [staged-plan.md](design/staged-plan.md) excludes inserted guards and loop budgets).

Measured on the same workloads as the native kernel: per-function cycles,
syscall latency and throughput, and BusyBox and benchmark run time.

## Per-process kernels

Different processes can run different kernels inside one running system. A
**kernel view** is a set of component versions. Views are bound to no task, cgroup or object.
A binding rule, a verified eBPF program, chooses the view of each logical
operation from its context. The choice is resolved late: once per binding
point and rule epoch, at first use, and then cached in the view's kernel mapping (the default) or in
the pointer Linux already dispatches through ([linking.md](design/linking.md)). A rule change
advances its epoch. Each task or object switches at its next quiescent point,
while every other keeps its own.

Binding happens at two places, both already present in Linux:

- **Task entries.** System call, page fault and other entries from user mode
  dispatch through the view the binding rule selects for the operation: each view has its own entry
  table, as Linux already dispatches system calls through a table. Inside
  the kernel, calls between components are the direct calls bound when that
  view was published. Components that do not differ between views are the
  same programs in every view.
- **Objects.** Linux objects already carry their operations (`file->f_op`,
  `inode->i_op`, `sock->ops`, `vm_area_struct->vm_ops`). An object created
  in a view carries that view's operations, and every task that later
  reaches the object, through an inherited or passed descriptor, runs the
  object's own implementation.

Contexts without a task (hard and soft interrupts, kernel threads) take the
view their binding rule selects, and queued or registered work (timer, work
item, wait entry, notifier) inherits the decision of the operation that queued
it ([linking.md](design/linking.md)).

Views may differ at three levels, each with the condition that makes it
correct:

1. **Same source, different specialization.** A variant compiled from the
   same Linux source for one program: constants and sysctl values fixed, hot
   paths inlined, unreachable features removed. The compiler's
   transformations preserve semantics, so the variant runs concurrently with
   other views on shared objects. A specialization records the assumptions
   it depends on (for example a sysctl value); when one changes, the variant
   is retired or recompiled through the switching protocol.
2. **A different implementation for objects private to a view.** Pipes,
   event objects, descriptor tables or address-space policies of one program
   can use a different algorithm, a different Linux version or a different
   layout. The condition is that those objects are reachable only from tasks
   of that view and through the objects' own operations, which the ownership
   and reachability analysis of the type establishes. A task of another view
   that is handed such an object reaches it only through the object's
   operations, so its layout stays private.
3. **Shared global state.** Run queues, the page allocator, the page cache
   and other state every task uses. Two implementations here would run
   interleaved on the same objects, which is stronger than switching (where
   the old and new versions never run at the same time). Such components
   have one implementation for the whole system by default and are switched
   for everyone; a per-view difference is admitted only with a proof that
   both implementations keep the same layout, lock protocol and invariants
   under interleaving.

Write authority is the same in every view: the fields the function's source
writes, widened to the type level by option F ([verifier-scope.md](design/verifier-scope.md)).

**Cost.** Switching tasks switches the view's kernel mapping, the default
([linking.md](design/linking.md)); an entry costs one table lookup, as in Linux; memory grows
by the code of the components that differ.

**Use: application-specific kernels.** A program runs with kernel paths
specialized or replaced for it while other processes keep the standard ones
in the same kernel, and its view can be changed or removed while it runs;
the effect ledger removes a retired variant's registrations cleanly. Prior
systems switch per-application views of one native kernel's code
(FACE-CHANGE), run a separate library OS per process (Graphene), or build
one specialized image per application (Unikraft); eBPFOS runs different
verified implementations over shared objects in one Linux-compatible kernel
and changes them per process at run time.

## Measurement and testing

- **Target:** the minimal kernel that runs BusyBox, entirely as eBPF.
- **Whole-image batch (the working loop, P9):** the measurement command compiles
  and verifies every function of each configured image and reports it per
  stage, in one table over the whole image ([measurement.md](measurement.md)). Content-addressed compilation and stock verdicts
  reuse unchanged units and loaded closures; canonical input changes require
  a full rerun. Failures are clustered by cause and fixed once in the compiler,
  largest cluster first; a rule is accepted by the increase in
  admitted functions in the next incremental run plus one representative
  differential test. Work does not proceed closure by closure.
- **Order:** the core that almost every closure reaches (locking,
  scheduling, printk, allocation, tracepoints) first, then subsystems.
- **First milestone (after the core):** one complete subsystem that BusyBox depends on (the
  candidate with the smallest complete closure, for example pipes), with its
  whole call closure compiled and admitted, exercised by closure tests, and
  switched at run time between two compiled variants (the Linux code and a
  specialized variant) under load, with migration and rollback; and the two
  variants running at the same time in two kernel views, one process using
  the specialized variant for the objects it creates while other processes
  use the Linux code, with that one process's view changed at run time.
- **Headline:** the six numbers of [measurement.md](measurement.md), for each
  configuration rung.
- **Closure tests:** a component and its full callee closure, compiled and
  admitted, exercised in KVM by an eBPF test driver against inputs built
  through the component's own exports, and compared with native Linux run
  separately on the same inputs (differential oracle).
- **Idiom rules:** each idiom lowering is a generic compiler rule applied to
  the whole image at once; its evidence is the whole-image admission count
  and representative differential tests, not a sequence of hand-chosen
  pilots.

## Not part of the design

These existed earlier only to mix native Linux and eBPF at run time. They are
removed and must not be proposed again: imports bound to native kernel
functions and their generated registrations; counted native calls and the
D_L metric; entries, slots or argument helpers for native callers;
substitution of individual functions inside a running native kernel
(ftrace, fentry, freplace or struct_ops routes); taking over native objects
behind routes; per-call copy-in with staged writeback; runtime-checked
fallback to native; arena compatibility tiers; Python or regular-expression
generators; post-codegen rewriting of BPF objects.

Later dated decisions in [design/changes.md](design/changes.md) keep these routes removed. Two related things are part of the current staged plan, not of the end state, in a different form: callers call a native function directly across the native boundary ([compilation.md](design/compilation.md)), and compiled bodies are linked in place into a running kernel through the entry-replacement link ([linking.md](design/linking.md)), which is the runtime path of [measurement.md](measurement.md).

## Prior systems

KSplit (field-level ownership analysis), KFlex (verification plus a runtime
heap; eBPFOS proves typed accesses statically instead), PROTEOS and Theseus
(live update with state transfer in systems built for it). eBPFOS differs in
compiling an existing monolithic kernel, unchanged, into verified,
replaceable components.

## Design documents (2026-10-28)

The text above is the 2026-10-12 end-state design. Sentences that later approved
changes affect are edited in place, as recorded in [design/changes.md](design/changes.md).
For current staged decisions, start at [design/README.md](design/README.md).
Later dated entries in [design/changes.md](design/changes.md) control where
they differ from this baseline. Current work is in
[implementation.md](implementation.md), and measurements come from the one measurement command
([measurement.md](measurement.md); reports under `experiments/measure/`).
