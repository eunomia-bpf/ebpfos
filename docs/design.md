# Design

This document describes only the end state. It contains no transitional
mechanism and proposes none: nothing whose purpose is to let native Linux C
and eBPF components coexist at run time (see "Not part of the design").
History and abandoned routes are in [`history/`](history/).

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
| P3 | **Statically verified** | Kernel idioms the verifier cannot follow (locks, allocation and ownership, lists and container-of, per-CPU, RCU, user copies, tagged pointers, unbounded loops, field writes) | Each idiom is lowered to a form the verifier checks (the stock verifier plus one generic, upstreamable rule for typed pointer stores; see Verification), with a written soundness argument and pilots (`docs/idioms/`); no runtime checks as a path to admission; verifier limits unchanged |
| P4 | **Semantically equal to the Linux it came from** | Lifted instruction semantics, idiom lowerings, the memory model (atomics, barriers, RCU ordering) | Every lowering preserves the source's observable behavior and ordering; differential tests compare against the same Linux built natively, run separately as an oracle |
| P5 | **Components: discovered, composed, safely replaceable at run time** | Shared types across components, live state, many versions, calls and waits in flight, references to old code, switching the components the switch itself uses | Components by field ownership and ops tables; linking by BTF type and type version; the switching rules in "Safety" (verified before switch, abstract state preserved, whole-call epochs, rebound entries, restartable waits, rollback) |
| P6 | **Performance close to native** (see Performance) | Cross-component calls, lost cross-component inlining, verification and load time at kernel scale, memory | Calls inside a component are direct BPF calls; calls across components are bound at publication to direct calls; inlining and linking happen inside components; verification is per component and cached by content |
| P7 | **Correct execution contexts** | SMP, preemption, interrupts, softirq, NMI, sleeping rules | Each entry is typed with its context; the verifier's existing context rules (sleepable versus not, IRQ and RCU state, lock state) apply; a component's allowed operations follow from its context type |
| P8 | **Hardware and bootstrap** | Boot, exception/interrupt/syscall entry, page tables, MMIO, DMA; verifying the verifier | Boot hands off to the eBPF kernel once; entries are KOperations plus compiled code; page-table and device accesses are typed fields and KOperations; the verifier and JIT are themselves compiled components after handoff |
| P9 | **Whole-kernel scale** | Thousands of functions, tens of thousands of types, build and verification cost | One whole-program LTO build; per-function compilation units, per-component verification, content-addressed caching; failures clustered and fixed once in the compiler |
| P10 | **Per-process kernels** | Objects shared between processes, interrupts and kernel threads, layouts of shared types, two implementations running interleaved on the same objects | Kernel views bound at task entries and at object operations; three levels of difference, each with its correctness condition (see "Per-process kernels") |

## Architecture

```
hardware entry (boot, syscall, exception, interrupt)  ── KOperations
        │   task entries dispatch through the current task's kernel view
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

- **Safety units are the function and the type.** A function (together with
  the functions that inlined it) is the unit of compilation, verification and
  replacement, as kernel livepatch replaces functions. A function's write
  authority is exactly the set of fields its own source writes, computed from
  the IR; nothing else may be written by it. A type is the unit of data
  versioning: the functions that read or write a type's layout are computed
  from the IR, not chosen.
- **Components are named groups of functions, not safety boundaries.** They
  are formed from what Linux declares (ops-table implementations, exported
  symbols, syscalls, Kconfig features and their build objects) and refined by
  measured call frequency, so that hot call edges stay inside a group. They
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
  to a dispatch over that set, which is a bound direct call when the set has
  one member; publishing a component that stores a new function into `T.f`
  republishes the dispatch together with it. Pointers whose stored values
  cannot be traced to a field are resolved by the same analysis on the
  value flow, and a call whose target set is not closed is not admitted.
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

The stock verifier, extended by two generic rules (typed pointer stores, and
kfunc-style argument contracts for compiled global functions), checks every
program. Admission comes only from static
proof: type information the compiler loses is carried or recovered from BTF,
and each kernel idiom has a lowering whose soundness is argued in
`docs/idioms/<idiom>.md` and shown on real functions. Pointers that enter a
component's entry are typed by the entry's context and BTF signature, and the
callers that supply them are verified components or hardware entries.

**Memory model** ([decision](idioms/memory-model.md), operator 2026-10-10).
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
whether they may sleep. Loops without a provable bound run as bounded steps
that the runtime re-enters on the same CPU until they finish. Machine
operations (interrupt state, control registers, TLB, cache, timers, port and
MMIO access, atomics without an eBPF form) are KOperations.

### Bootstrap

A loader brings up the machine, the upstream verifier and JIT admit and
compile every component of the configured kernel, and control passes once to
the eBPF kernel. After handoff, the verifier and JIT that admit new components
are themselves compiled components. Nothing of the loader keeps running.

## Safety

Safety here means the kernel cannot crash, corrupt memory or hang because of
any component's code, nor because a component is switched while the system
runs. Four properties, all established before a component runs:

1. **Memory safety.** Every access stays within a known type and bounds; the
   verifier (stock plus the typed-store rule) proves it per function.
2. **Termination.** Every loop is proven to finish; loops without a provable
   bound run as bounded steps the runtime re-enters.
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
- **Verifier-shaped code.** Null checks and index bounds the verifier needs
  are emitted only where the source does not already establish them;
  resumable steps re-enter only after many iterations.

Measured on the same workloads as the native kernel: per-function cycles,
syscall latency and throughput, and BusyBox and benchmark run time.

## Per-process kernels

Different processes can run different kernels inside one running system. A
**kernel view** is a set of component versions. Every task carries the view
it runs in (a field owned by the runtime component); `fork` inherits it,
`exec` may select one for the program being executed, and the runtime can
change one task's view at a quiescent point of that task while every other
task keeps its own.

Binding happens at two places, both already present in Linux:

- **Task entries.** System call, page fault and other entries from user mode
  dispatch through the current task's view: each view has its own entry
  table, as Linux already dispatches system calls through a table. Inside
  the kernel, calls between components are the direct calls bound when that
  view was published. Components that do not differ between views are the
  same programs in every view.
- **Objects.** Linux objects already carry their operations (`file->f_op`,
  `inode->i_op`, `sock->ops`, `vm_area_struct->vm_ops`). An object created
  in a view carries that view's operations, and every task that later
  reaches the object, through an inherited or passed descriptor, runs the
  object's own implementation.

Contexts without a task view (hard and soft interrupts, kernel threads) run
the default view, except that a registered callback (timer, work item, wait
entry, notifier) runs the version that registered it, as recorded in the
effect ledger.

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

Write authority is unchanged: every function writes exactly the fields its
source writes, in every view.

**Cost.** Switching tasks changes one view pointer, with no page-table switch
and no TLB flush; an entry costs one table lookup, as in Linux; memory grows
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
- **Whole-image batch (the working loop, P9):** every function of the image
  is compiled and verified on its own by the stock verifier against the BTF
  prototypes of its callees, in one table over the whole image, updated after
  every compiler change. Content-addressed compilation and stock verdicts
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
- **Headline, two levels:** the share of the image's functions admitted on
  their own (the gradient), and the share whose entire call closure is
  compiled and admitted with no external native dependency (closure-complete,
  the conjunction over the closure); then whether that kernel boots and runs
  BusyBox as eBPF.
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

## Prior systems

KSplit (field-level ownership analysis), KFlex (verification plus a runtime
heap; eBPFOS proves typed accesses statically instead), PROTEOS and Theseus
(live update with state transfer in systems built for it). eBPFOS differs in
compiling an existing monolithic kernel, unchanged, into verified,
replaceable components.

## Current staged plan (supplement, 2026-10-25)

The sections above are the design and its end state, unchanged. This supplement records the current staged plan, which is how the work proceeds toward that end state. Later changes are added here, and the original text is not rewritten. The operator's statements are in [user-instruction.md](user-instruction.md).

### Rules

- **No added run-time checks.** Nothing runs on the call path that the original Linux function did not run. Every check happens at link time: the verifier, BTF and ABI types, execution context, the differential contract and co-running compatibility.
- **Zero per-call cost from linking.** A linked function is entered by a direct jump at its own entry. The kernel's existing callers are unchanged.
- **Automatic.** Only generic compiler and linker rules. No per-function cases, no hand or AI rewriting.
- **One framework** for every function, version and binding.

### Delivery order

1. **Dyn link of the running Linux kernel (now).** Every function becomes a relinkable symbol. Any version switches in place, globally, per process or per object, at zero per-call cost, with rollback. Until a function's verified eBPF version exists, its version may be native code built from source. A native version is a counted, staged exception, not part of the end state.
2. **Verified eBPF versions grow toward the end state.** This happens from two directions:
   - unmodified functions compiled and verified (the whole-image census);
   - changed functions (agent edits, real fixes) verified and checked against their original by the differential contract.
3. **End state.** Every function runs as verified eBPF. Native exceptions are zero.

### Architecture

```
unchanged Linux callers
   │  call f   (unchanged instructions)
   ▼
entry of f: 5-byte NOP ── patched at switch time ──► jmp to f's active generation
   │                                                  ├─ native original (generation 0)
   │                                                  ├─ verified eBPF version (JIT)
   │                                                  └─ native version from changed source (staged)
per-task syscall table ──► the task's selected syscall versions
object creation (open, ...) ──► per-object operations table, resolved once
interrupts, softirqs, kernel threads ──► the global binding
```

- **Journals** (`kernel/kernel/ebpfos/function_entries.c`). A journal owns a set of entry slots and their generations. A switch is all or nothing:
  - cold preparation and checks;
  - one batched text update through the stock x86 text patcher or direct ftrace;
  - one visibility point;
  - rollback to the previous generation if any step fails.

  Old code is retired only after a stack check shows that no frame can still be inside it.
- **Link units.** A function that exists only inlined in the image is switched together with the callers it was inlined into. Units are computed from LLVM source declarations and the final ELF inline ranges.
- **Per-process and per-object bindings.**
  - `kernel/kernel/ebpfos/views.c`: a task selects its syscall versions at its own syscall boundary, and fork inherits the selection.
  - `kernel/kernel/ebpfos/views.c`: an object resolves its operations once at creation. Asynchronous work on the object follows the object's version.
  - Interrupts and kernel threads keep the global binding.
  - A per-process version contains only the changed functions; every other call goes through the global entry, so a global fix reaches every process.
- **Native boundary.** A compiled function calls functions outside itself directly at their existing kernel symbol or stock kfunc. The call is prototype-checked at link time and never re-provided by a compiled copy.
- **KOperations** (`koperation.c` and the per-opcode files). They lower assembly and privileged instructions for the eBPF tier.

### Link-time checks

| Check | Applies to | Where |
|---|---|---|
| BTF prototype and ABI of every binding | all versions | `function_entries.c` (`entry_export`), `tools/rt.py` |
| Execution context (sleepable, IRQ, RCU) | all versions | journal preparation |
| Stock verifier, with field invariants proved at every write site | eBPF versions | kernel verifier |
| Differential contract: effects that depend on the change stay within the original's effects | changed versions | `tools/componentizer/effects`, `runtime/link/compatibility.py` |
| Co-running compatibility of shared state | per-process and per-object versions | `runtime/link/source_checks.py`, `tools/rt.py object-link` |
| Link-unit completeness | inlined functions | `runtime/link/link_units.py` |

A version that fails a check is not linked. Nothing is inserted into a version to make it pass.

### Scale: current numbers (whole image, 20,965 functions)

| Dimension | Value | Source |
|---|---|---|
| Compiled to eBPF | 16,540 | census 2026-10-24 |
| Running in place as verified eBPF | 1,465 (3,707 on 10-19; regression under repair) | census, regression matrix |
| Relinkable with a native version | pending (F1) | V |
| Bindable per process or per object | pending (F2) | RT |
| Real fixes reaching the verifier | 57/100 | change study |
| Changed pairs decided by the differential contract | 20/103 checkable, 6 allowed | change study |

### Code map

| Area | Location | Owner | State |
|---|---|---|---|
| Journals, generations, retirement | `kernel/kernel/ebpfos/function_entries.c` | RT, V | current |
| Per-process and per-object views | `kernel/kernel/ebpfos/views.c` | RT | current; merge into one views module |
| Handle runtime (executor roots, bundles, epochs) | `executor_root.c`, `component_graph.c`, `core.c` | RT | superseded by journals; retire what current paths do not use |
| Program admission (map leases, sealing) | `admission.c` | RT | shared by views and KOperations; keep |
| KOperations | `koperation.c`, `fault_*`, `percpu_*`, `locked_*`, `buffer_*`, `rdmsr.c`, `wrmsr.c`, `sfence.c`, `user_access_window.c`, `irq_restore_if.c`, `invalid_opcode.c`, `pointer_tag.c` | P | current |
| Native boundary | `checked_dispatch.c`, `native_set.c`, `native_inline.c` | P | current |
| Compiler | `tools/componentizer`, `tools/componentizer/tests` | P; `effects/` U | current |
| Linker CLI and host runtime | `tools/rt.py`, `runtime/{link,process,native,measure,tests}`, `runtime/link/host` | RT, V | group into `runtime/link`, `runtime/process`, `runtime/native` and `runtime/measure` |
| Census and evaluation | `tools/eval/whole_image`, `tools/eval/binding_domains.py`, `tools/eval/change_study*.py`, `tools/eval/whole_image/*.py` | WK | move into `tools/eval` |
| Guests | `tools/kvm_guest.py` | WK | merge into one |

Every code move runs the frozen in-place lists (the 3,707 and 1,465 names) and loses nothing.

### Verifier guarantee scope

The operator approved all six options below on 2026-10-25, with no inserted checks. Each function records which of them it relies on. The headline reports every tier separately, and the fully proven count stays as defined.

- **A. Reads through kernel-typed pointers.** These use the stock fault-handled BTF pointer loads, which add nothing on the normal path; a faulting read yields zero. A read is no longer proven to hit a live object.
- **B. The source's own invariants.** A pointer that the Linux source dereferences without a check is non-NULL and trusted in the version too, through stock argument annotations inferred from the source. Memory safety then holds under those invariants.
- **C. Indirect calls whose target set does not close.** These go to native code through the open boundary, typed by the field's prototype. The targets are not enumerated.
- **D. Per-CPU and execution context.** These follow the source's own discipline. Accesses stay typed through the per-CPU KOperations, but the current CPU and the preemption state are not proven.
- **E. Loops bounded by a kernel protocol** (lock retry, sequence-counter retry, list walk). These are accepted without a termination proof by one generic, upstreamable verifier rule; such a loop terminates whenever the native one does.
- **F. Write authority.** This widens from the fields the function's own source writes to the fields of the types it writes.

### Components (2026-10-27)

This section builds on "Components, data and versions" above. The function stays the unit of compilation and verification. The component is the unit a user replaces.

- **What a component is.** A named set of functions, formed automatically from what Linux declares:
  - the implementation of an operations table, meaning every static instance of an `*_operations`, `*_ops` or `sched_class` structure together with the functions stored in it;
  - a syscall group;
  - the object files of one Kconfig feature or driver;
  - a subsystem directory.

  Hot call edges are kept inside a component. A component also lists the types whose fields its functions own.
- **Component version.** For each member function, one of three versions: the original native one, a verified eBPF one, or a staged native one built from changed source. Each owned type carries its layout version.
- **Operations.**
  - list components;
  - load a version (compile and verify, or a native build);
  - link it, which is one transaction over every member entry and its operations-table bindings;
  - bind it globally, per process (a cgroup) or per object (at creation);
  - update it atomically;
  - unlink it;
  - change a layout through the migration epoch for its owned types.
- **Aligned with eBPF.** A component version is one BPF object with one program per member, opened through a libbpf skeleton.
  - Linking creates one multi-target bpf_link, like `kprobe_multi`, that wraps the journal. Its update is `BPF_LINK_UPDATE`, it detaches like any link, and it can be pinned in bpffs.
  - Per-process selection is a cgroup attachment.
  - Per-object binding is an operations-table object typed automatically from the Linux structure's BTF, in the style of struct_ops but with no hand-written interface.
  - bpftool lists components, versions and bindings.
  - Native versions use the same interface, are marked as staged exceptions and need privilege.
- **Checks at link time.**
  - Each member gets the existing checks.
  - The component as a whole must have its closure complete or bound to native code.
  - Co-running versions must be compatible on the types they share.
  - Owned layouts must match, unless a migration epoch runs.

### No construct blocks compilation (2026-10-27, corrected the same day)

A function the compiler cannot fully lower stays native as a whole and stays in place. Its callers still compile, and they call it across the native boundary like any other native callee. Each such function is counted in the declared native set. This avoids adding a call per site, which would violate P6 (performance close to native). The rule covers:
- **Assembly with no existing KOperation:** CLI, STI, PUSH, POP and similar. Translating these into KOperations is deferred (operator, 2026-10-12).
- **`%gs` per-CPU assembly:** the existing per-CPU KOperations are used where they apply. They are single instructions emitted inline by the JIT. Where they do not apply, the function stays native.
- **Indirect calls whose target set is not closed:** these follow option C. The call goes to native code typed by the field prototype, and the call that was already there is the only call.

### Shared data

Shared data is unchanged from the design ("Components, data and versions", "Per-process kernels"):
- Data stays where it is, in one memory, typed by BTF. Every version reads and writes the same objects.
- A type's version is the hash of its BTF layout, and each shared type has one live version. Linking refuses a version compiled against another layout.
- A version's write authority is the set of fields its own source writes.
- Globals and per-CPU data are accessed in place, through typed globals and the per-CPU KOperations. They are never copied.

In the staged plan:
- Layout changes are required, through the design's epoch-with-migration path:
  1. quiesce the functions that touch the layout;
  2. migrate every live object with the BTF-generated migration;
  3. publish every function compiled against the new layout together;
  4. roll back on any failure.

  For large populations, migration runs per object on first access, using a version tag. The path is not implemented yet. Until it is, a layout change is refused at link time.
- For a changed version, the differential contract requires that every effect that depends on the change stays within the original's effects.
- Versions that run at the same time, per process or per object, must agree on the locks, RCU, reference counts and field invariants of the objects they share. The co-running compatibility check refuses a binding that does not.

### Scale

Scale is a design constraint (P9).
- Linking and bindings cost constant work per function and per call site. F1 and F2 measure them over the whole image.
- The verified tier does not reach the whole image yet (1,465 to 3,707 of 20,965). Each remaining failure class needs a generic compiler lowering or a generic, upstreamable verifier rule, judged by its whole-image gain. This is the main open design problem.

### Tools layout

| Area | Location | Target |
|---|---|---|
| Compiler | `tools/componentizer`, `tools/componentizer/tests` | tests move under `tools/componentizer/tests`; root passes move into subdirectories by stage (BTF, ABI, link) |
| Census, change study, evaluation | `tools/eval/whole_image`, `tools/eval/binding_domains.py`, `tools/eval/change_study*.py`, `tools/eval/evaluate_changes.py`, `tools/eval/native_change_study.py`, `tools/eval/stable_compatibility.py`, `tools/eval/whole_image/*.py` | `tools/eval` |
| Linker command and host runtime | `tools/rt.py`, `runtime/{link,process,native,measure,tests}` | `runtime/{link,process,native,measure,tests}` |
| Guests | `tools/kvm_guest.py` | one guest module |
| User interface | scripts and experiment directories | one library and one command (link, unlink, select for a process or object, status) over the existing kernel interface (journal descriptors, per-task and per-object views); experiments call the library, and no new kernel mechanism is needed for this |

### Design changes

This file is baseline v1: the original text plus this supplement, as of 2026-10-25. Changes are added here as dated entries that record the operator's words. Implementation follows only what is written in this file.

- **2026-10-25:** the current staged plan (this section). The end state is unchanged, and no run-time checks are added.
- **2026-10-25:** fixing function by function is forbidden. The verified tier scales only through a whole-image failure table ranked by class, one generic compiler rule or one generic, upstreamable verifier rule per class, and acceptance by whole-image gain (rule in AGENTS.md).
- **2026-10-25:** the layout-change epoch with migration ("Components, data and versions") must be implemented as part of dyn link, after the organization pass.
- **2026-10-25** (operator: "放宽都可以放宽, 其他设计不要动"): the verifier guarantee scope narrows by options A–F (Verifier guarantee scope), with no inserted checks. Each function records its tier. Nothing else in the design changes.
- **2026-10-27** (operator: "组件这个现在就要设计好, 并且确保实施"; "这几个禁止 block? 干嘛 block?"): components are designed and aligned with eBPF links, cgroups and bpftool (Components). No construct blocks compilation; unlowerable sites cross the native boundary (No construct blocks compilation).
- **2026-10-27, correction** (operator: "应该说整个函数留在那里被调用? 我们的设计约束有没有性能接近原生? 不应该每一个 asm 一个 kfunc?"): a function with unlowerable assembly stays native as a whole and is called across the native boundary. There are no per-site kfunc stubs (P6, performance close to native).

- **2026-10-25 (organization):** operator: "One guest module." The shared guest implementation is now `tools/kvm_guest.py`; the earlier code-map paths record the pre-organization layout. [Organization record](repo-layout.md#current-organization-2026-10-25).

- **2026-10-25 (organization):** operator: "runtime/ grouped into link, process, native, measure and tests." Those groups are now the runtime source layout; [runtime navigation](../runtime/README.md) gives current paths. The earlier code map records the pre-organization layout.

- **2026-10-25 (organization paths):** operator: "Update the paths in the code map and tools layout of the design supplement to the organized state (paths only)." The supplement now names the organized evaluation, guest, runtime and views paths; the design and delivery order are unchanged.

- **2026-10-25 (organization paths):** operator: "tools/componentizer tests into tests/, only after P has stopped (P/STOP exists)." The compiler-root controls now live in `tools/componentizer/tests`; stage-specific controls retain their paths.

### Not in the design

- Run-time checks inserted into versions: the checked compile mode, index guards and loop budgets (retired 2026-10-25).
- Per-address-space private kernel text views.
- Per-process private copies of whole callee graphs.
- A per-call invocation path (executor root, handle table) for replaced functions.
- Switching a whole module at once under stop-machine.
