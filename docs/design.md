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
| P3 | **Statically verified** | Kernel idioms the verifier cannot follow (locks, allocation and ownership, lists and container-of, per-CPU, RCU, user copies, tagged pointers, unbounded loops, field writes) | Each idiom is lowered to a form the stock verifier already understands, with a written soundness argument and pilots (`docs/idioms/`); no runtime checks as a path to admission; verifier rules and limits unchanged |
| P4 | **Semantically equal to the Linux it came from** | Lifted instruction semantics, idiom lowerings, the memory model (atomics, barriers, RCU ordering) | Every lowering preserves the source's observable behavior and ordering; differential tests compare against the same Linux built natively, run separately as an oracle |
| P5 | **Components: discovered, composed, safely replaceable at run time** | Shared types across components, live state, many versions, calls and waits in flight, references to old code, switching the components the switch itself uses | Components by field ownership and ops tables; linking by BTF type and type version; the switching rules in "Safety" (verified before switch, abstract state preserved, whole-call epochs, rebound entries, restartable waits, rollback) |
| P6 | **Performance close to native** (see Performance) | Cross-component calls, lost cross-component inlining, verification and load time at kernel scale, memory | Calls inside a component are direct BPF calls; calls across components are bound at publication to direct calls; inlining and linking happen inside components; verification is per component and cached by content |
| P7 | **Correct execution contexts** | SMP, preemption, interrupts, softirq, NMI, sleeping rules | Each entry is typed with its context; the verifier's existing context rules (sleepable versus not, IRQ and RCU state, lock state) apply; a component's allowed operations follow from its context type |
| P8 | **Hardware and bootstrap** | Boot, exception/interrupt/syscall entry, page tables, MMIO, DMA; verifying the verifier | Boot hands off to the eBPF kernel once; entries are KOperations plus compiled code; page-table and device accesses are typed fields and KOperations; the verifier and JIT are themselves compiled components after handoff |
| P9 | **Whole-kernel scale** | Thousands of functions, tens of thousands of types, build and verification cost | One whole-program LTO build; per-function compilation units, per-component verification, content-addressed caching; failures clustered and fixed once in the compiler |

## Architecture

```
hardware entry (boot, syscall, exception, interrupt)  ── KOperations
        │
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

- **Unit of compilation: one function.** Diagnosis and caching are per
  function.
- **Component: one functional unit of the kernel together with the data it
  owns and the interfaces it implements.** It is not a set of functions
  alone. A component has four parts: its functions; the field groups it owns
  (field-level, so one struct such as `task_struct` can be owned piecewise by
  several components); the interfaces it implements or exports (ops tables,
  exported symbols, syscall entries, hardware entries); and its
  configuration feature (the Kconfig option and build objects that enable
  it). Typical components: one filesystem's operations, one scheduler class,
  one driver, one protocol, the page allocator, the slab allocator, VFS
  core.
- **Partitioning is automatic and uses the kernel's own structure.** Start
  from what Linux already declares (ops-table implementations, exported
  symbols, syscalls, Kconfig features and their build objects), then cluster
  functions on a graph whose edges weigh measured call frequency and
  co-written fields. Rules: a field group is written by exactly one
  component; two candidates that co-write fields or call each other on a hot
  path merge; declared interfaces with infrequent calls are the preferred
  cut points. The result is checked by three numbers per workload:
  cross-component call rate, fields written by more than one component
  (target zero), and the size distribution.
- **Granularity is a hierarchy.** The function is the compilation and
  diagnosis unit; the component is the replacement, linking and versioning
  unit (typically tens to a few hundred functions, the size of one interface
  implementation); groups of components that share a type are upgraded
  together when that type's layout changes.
- **Unit of loading and linking: the component.** One BPF object per
  component, one program per entry, members as subprograms (global where
  they verify on their own, otherwise static in caller context). Calls across
  components bind at publication by symbol, BTF type and type version.
- **Data stays where it is, in one memory, typed by BTF.** Components access
  objects through typed pointers; nothing is copied per call. Writes follow
  field ownership: a component writes the fields its component owns.
- **Versions.** A type's version is the hash of its BTF layout. At any epoch,
  each type has exactly one live version, and every component that reads or
  writes that type's layout was compiled against it; linking refuses a
  mismatch. Changing a layout is one epoch: quiesce the components that touch
  the layout, migrate every live object of the type with the BTF-generated
  migration, publish the components compiled against the new layout
  together, and roll back on any failure. To keep that set small, components
  other than the owner touch an owned type only through the owner's exports
  or through a fixed, unchanging prefix of the layout; a layout change then
  involves the owner alone. For types with very large live populations the
  migration may run per object on first access within the epoch, using a
  per-object version tag owned by the type's component.

### Verification

The stock verifier checks every program. Admission comes only from static
proof: type information the compiler loses is carried or recovered from BTF,
and each kernel idiom has a lowering whose soundness is argued in
`docs/idioms/<idiom>.md` and shown on real functions. Pointers that enter a
component's entry are typed by the entry's context and BTF signature, and the
callers that supply them are verified components or hardware entries.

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
   stock verifier proves it per component.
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
   - nothing keeps a raw address of `M`'s code: ops tables, callbacks,
     timers and work items point to `M`'s published entries, which the
     switch rebinds, so they follow the new version;
   - a call that sleeps inside `M` (a wait) resumes at a defined restart
     point: waits are entry-level restart points, so a long wait does not pin
     the old version indefinitely;
   - type layouts change only together with every component compiled against
     them (one version per type per epoch);
   - any failure before the epoch commits restores `M` unchanged.

   Components the switch itself relies on (the runtime, the scheduler, the
   allocator, the verifier and JIT) switch through the same protocol at a
   quiescent point where the switching code does not depend on the component
   being replaced; their protocol is designed and tested like any other
   idiom.

What the verifier does not prove is functional correctness: that the
compiled kernel behaves like the Linux it came from. That rests on faithful
lowering (P4) and on differential tests against native Linux run separately.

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

## Measurement and testing

- **Headline:** for the target configuration (first: the minimal kernel that
  runs BusyBox), the share of kernel functions whose entire call closure is
  compiled and admitted with no external native dependency, and then whether
  that kernel boots and runs BusyBox as eBPF.
- **Closure tests:** a component and its full callee closure, compiled and
  admitted, exercised in KVM by an eBPF test driver against inputs built
  through the component's own exports, and compared with native Linux run
  separately on the same inputs (differential oracle).
- **Idiom pilots:** each idiom design is proven on real functions inside
  closure tests before it is applied across the kernel.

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
