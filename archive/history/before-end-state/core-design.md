# Core subsystems in an all-eBPF kernel

Source baseline: parent gitlink `kernel` = `2400d1dfff70` (Linux 7.1.8
lineage). All `kernel/...:line` references below refer to that pinned commit,
not the concurrently changing submodule checkout. The maintainer's target is
[zero native C](user-instruction.md); the current, smaller acceptance bar is
[L1–L3 component takeover](design.md) with measured verifier and KVM results
([algorithm](algorithm.md), [implementation](implementation.md)). **Assumption**
marks a design step that source inspection or a run has not established.

## After verification: calls, links, and JIT images

The product's unit of verification is one BPF program per method entry plus
its reachable subprogram closure. A component package has 1..N independently
loaded programs, admitted and published together at one epoch
([component model](component-model.md)). This keeps a global compilation
inventory separate from a giant verifier load.

1. **Within one load:** ordinary C calls become `BPF_PSEUDO_CALL` to local
   subprograms. The verifier finds their boundaries and prevents control flow
   from falling into a neighboring subprogram (`kernel/kernel/bpf/verifier.c:3654`,
   `:3697`); it checks a call's target and argument types at
   `kernel/kernel/bpf/verifier.c:10090`. BTF global functions are verified
   independently *inside that load* for arguments matching their prototype;
   the caller still gets an ABI/type and context check (`:10103`, `:10107`,
   `:19452`). A verified arbitrary C function alone is therefore neither a
   cross-load callable symbol nor a complete component.
2. **After that load verifies:** `jit_subprogs` splits the loaded program into
   subprogram JIT units, compiles them, resolves pseudo-call targets to those
   units' native addresses, then makes a final JIT pass
   (`kernel/kernel/bpf/fixups.c:1162`, `:1297`, `:1307`, `:1341`). The x86 JIT
   emits a native call (`kernel/arch/x86/net/bpf_jit_comp.c:2533`) using the
   resolved address (`kernel/kernel/bpf/core.c:1306`). This is native linking
   **within a verifier-approved load**, with multiple JIT allocations; it is
   not a cross-program eBPF symbol linker.
3. **Across loads:** a program-array tail call selects another already loaded
   program through a map and transfers control without a normal return.
   x86 emits indirect or patchable direct tail dispatch
   (`kernel/arch/x86/net/bpf_jit_comp.c:759`, `:847`, `:904`), with tail-call
   reachability tracked by the verifier (`kernel/kernel/bpf/verifier.c:3674`).
   It is not a general C call: the caller cannot resume and normal arguments,
   shared stack, and ownership do not cross automatically. The current code
   also blocks an EXT program as a tail callee and prevents a freplace/tail
   cycle (`kernel/kernel/bpf/arraymap.c:963`, `:981`).
4. **Freplace/EXT:** a separately verified `BPF_PROG_TYPE_EXT` replaces an
   eligible BPF target function through a BTF-targeted trampoline/link.
   Attachment checks type, exclusivity, and target constraints
   (`kernel/kernel/bpf/syscall.c:3656`, `:3673`, `:3825`;
   `kernel/kernel/bpf/trampoline.c:749`, `:767`). It is targeted replacement,
   not a generic independently linked callable library. A generated L1
   dispatcher or candidate `struct_ops` route can invoke the package's
   programs from typed entries; it must also preserve stable handles, epoch
   publication, drain, and rollback. The [route comparison](algorithm.md)
   records `struct_ops` as unproven for this full oracle.

**Whole-image answer:** the pinned upstream x86 JIT has no operation that
accepts N separately verified `bpf_prog`s and relinks their native images
into one aggregate image. `jit_subprogs` only sees one verifier environment
(`kernel/kernel/bpf/fixups.c:1162`) and each subprogram gets its own JIT pass
and address (`:1299`, `:1343`). **Assumption:** a future upstream generic
linker could place verified units together if it preserved each verdict's
exact code, ABI, call edges, lifetime, CPU features, maps, context and
authority. Neither this safety argument nor such a linker has been built or
run here. The practical current path is package-wide admission with typed
dispatch, not an asserted single image.

**KOperation's minimal JIT delta:** the current substrate already adds a
descriptor with verifier-visible BPF proof instructions and a matching x86
emitter. The descriptor for xadd64 instantiates two BPF instructions and
binds a semantic hash to native bytes (`kernel/kernel/ebpfos/koperation.c:136`,
`:142`, `:151`, `:168`). The verifier expands and checks the proof under its
normal analysis, then restores the sidecar/call for the JIT
(`kernel/kernel/bpf/verifier.c:3304`, `:3424`, `:3470`, `:3531`). The existing
x86 call case invokes the descriptor emitter
(`kernel/arch/x86/net/bpf_jit_comp.c:2533`); a `bpf_kop` holds proof, effect,
capability and native-emission hooks (`kernel/include/linux/bpf.h:1069`).
Generalizing this *one generic instruction-family hook* for other machine
effects is the required JIT work, along with a sound proof-to-emission
binding for each effect. It must not create a second eBPFOS JIT, verifier,
interpreter, or runtime cache. The [xadd64 KVM run](../archive/experiments/p-planner/kop-xadd64/summary.md)
verified one 64-bit atomic proof and executed one bound `lock xaddq` sequence
for 4,000 concurrent calls; it says nothing about privileged roots, barriers,
context switches, or a whole-program linker. P's [status](../archive/experiments/p-planner/STATUS.md)
records additional atomic-family probes and zero whole-tree verifier entries.

## Core compilation under canonical eBPF plus KOperation

For all five domains, ordinary Linux C is a source input to the shared LLVM
componentizer, not hand-rewritten BPF. Private mutable component state needs
admitted arena/map roots and foreign objects need typed handles. Arena compat
provides **isolation, not verification** of in-arena types or Linux semantics.
KOperations are per-effect machine operations *owned by* a canonical eBPF
component, never separate components. The contexts below are required
contracts, not evidence that today's verifier admits complete paths.

### Memory management and page tables

Allocator policy, VMA traversal, fault classification, rmap and reclamation
are C candidates: `kernel/mm/page_alloc.c:7786`,
`kernel/mm/memory.c:5337`, `:6465`, `:6699`. The source's PTE/PMD stores and
fault path show that page-table maintenance is ordinary control flow plus
machine effects (`kernel/mm/memory.c:3945`, `:5581`;
`kernel/arch/x86/mm/fault.c:1483`). **Assumption:** page tables, physical-page
ownership and `mm_struct` state can be reified into admitted roots with typed
frame/PTE handles; arena virtual pages themselves are not DMA-able or suitable
as page-table frames ([design](design.md)). KOperations would cover CR3,
`invlpg`/TLB flush, privileged flags and architecture-specific ordered PTE
updates; cross-CPU invalidation needs a generic effect service and ordering
contract (`kernel/arch/x86/mm/tlb.c:783`, `:1428`). Process faults can sleep
after the raw exception entry; reclaim can block. Nested faults, atomic
allocation and TLB IPI paths cannot sleep. Current blocker: the BPF runtime
has no demonstrated typed physical-page/page-table ownership or safe CR3/TLB
handoff; P's broad arch-port screen stops at page-table headers and its x86
IR route still reaches zero verifier programs ([P status](../archive/experiments/p-planner/STATUS.md)).

### Scheduler and context switching

Runqueue policy, accounting, wakeup and task selection are C candidates in
`kernel/kernel/sched/core.c:5158`, `:5203`, `:7193`; the C
`context_switch` orders active-MM transfer, `switch_mm_irqs_off`, register
switch and finish (`:5332`, `:5374`, `:5395`). **Assumption:** runqueues and
tasks become owned/handle-addressed state, with per-CPU current-task and
stack roots reified without changing application identity. KOperations must
cover register/stack switching (`kernel/arch/x86/include/asm/switch_to.h:49`),
CR3 transition, IRQ/preemption flags and required atomics/barriers; terminal
switch semantics need a verifier-visible continuation proof. Scheduler core
runs with runqueue lock and interrupts disabled, and wakeups can arrive from
IRQ/softirq; no sleeping import is legal on that path. Current blocker:
ordinary BPF programs return to their caller and the pinned runtime has no
proven path for replacing `__switch_to_asm`, per-CPU stack roots, or scheduler
entry ownership. A native scheduling fallback remains donor dependence.

### Interrupts and exceptions

Vector dispatch, device-handler logic, fault policy and softirq work are C
candidates (`kernel/arch/x86/kernel/irq.c:322`,
`kernel/arch/x86/mm/fault.c:1524`). Entry/exit has architecture register
frames, RCU/context tracking, and hardware acknowledgement; the IDT macros
show distinct raw and regular contexts (`kernel/arch/x86/include/asm/idtentry.h:41`,
`:128`, `:195`). **Assumption:** generated manifest roots own the IDT,
per-CPU vector maps, IRQ descriptors and stacks after handoff. KOperations
would perform IDT/APIC register changes, trap entry/return, flag handling
and exact machine-frame transitions; the C handlers still need canonical
BPF implementations. Hard IRQ, softirq and NMI entries are non-sleepable;
page faults can enter a later sleepable portion only after the raw entry
contract permits it (`kernel/arch/x86/mm/fault.c:1514`). Current blocker:
there is no generated, verified IDT/APIC/IRQ-stack takeover or NMI-safe
generic effect catalog. A [restricted callback KVM run](../experiments/modules/restricted/STATUS.md)
executes selected block completion code in softirq and hardirq contexts; it
does not own interrupt roots.

### Timekeeping

Clocksource conversion, wall-time update, hrtimer queueing and expiry are C
candidates (`kernel/kernel/time/timekeeping.c:447`, `:2544`;
`kernel/kernel/time/hrtimer.c:2083`). **Assumption:** timekeeper, per-CPU
timer bases and clockevent callbacks migrate as one coherent state contract,
including monotonic continuity. KOperations cover `rdtsc`/ordered hardware
reads (`kernel/arch/x86/kernel/tsc.c:1134`) and timer/APIC programming;
timer MMIO or port effects need typed hardware handles. Reads may occur in
NMI; hrtimer expiry runs in hardirq and can raise softirq (`kernel/kernel/time/hrtimer.c:2107`);
administrative clock changes may sleep. Current blocker: no verified BPF
clocksource read plus clockevent programming pair, no clock monotonicity
handoff proof, and no owner of the hardware timer root. The block hrtimer
callback run above demonstrates callback context only.

### Early boot

The donor's assembly `startup_64` and early GDT/IDT path enter C
`start_kernel` (`kernel/arch/x86/kernel/head_64.S:38`, `:74`;
`kernel/init/main.c:972`); `start_kernel` initializes architecture, MM,
per-CPU areas, interrupts and scheduler before ordinary BPF loading can
operate (`:984`, `:994`, `:1003`). Under the recorded model, Linux remains
the bootloader; eBPF does **not** have to run before its verifier/JIT, allocator
and root executor exist. **Assumption:** boot state needed after handoff can
be migrated into admitted roots, and only a minimal reset/AP/startup executor
retires at the cut. Boot assembly and privileged root setup need KOperations
if any equivalent role runs after handoff. Early boot is single-CPU/no
sleep-capable BPF runtime initially, then SMP/IRQ-enabled setup. Current
blocker: no verified successor boot/root graph or evidence that every CPU's
PC/SP and machine root can leave donor text/data.

## Bootstrap and cutover order

1. Donor Linux boots on the target x86_64 KVM/virtio machine and provides its
   upstream BPF verifier/JIT, memory allocator, hardware drivers and root
   executor. Inventory live functions, entries, state and machine effects;
   classification alone is not execution evidence ([maintainer requirements](user-instruction.md)).
2. Compile unchanged Linux C to canonical BPF by the common LLVM passes;
   resolve imports by transitive C compilation, existing typed exports,
   KOperations, then counted transitional donor wrappers. Verify **every
   reachable program** with the upstream verifier, JIT it with the upstream
   x86 JIT, and freeze/admit exact artifacts before handoff
   ([design](design.md), [component model](component-model.md)).
3. Reify state and atomically publish compatible component packages, proving
   object, entry and hardware-root ownership and drain/rollback. Keep donor
   callable only for still-declared transition edges. Switching a routing
   hook without moving state and outcomes is not takeover. **Assumption:** a
   generated root cutover can switch PC/SP, IDT, syscall MSR, CR3/TLB,
   APIC/IRQ and IOMMU/device roots while all CPUs and in-flight calls remain
   safe; no run here has shown this.
4. After handoff, a *generated generic compiler portal* may send new source
   to an isolated donor compiler service for upstream verification/JIT.
   Re-admit before publication and report this phase as **donor-assisted,
   zero-donor=false**. The service owns no syscall, MM, scheduler, IRQ or
   device behavior ([recorded requirement](user-instruction.md)).
5. Compile the Linux verifier and x86 JIT source into canonical eBPF
   components through the same route, with KOperations for genuine machine
   effects. **Assumption:** self-hosted compilation can safely validate and
   publish a fresh component while retaining an independently trusted
   verifier/JIT bootstrap artifact. This recursion, including the runtime
   and resource services it needs, is unproved. Only after it and all roots
   are live may the donor compiler and remaining Linux text/data be
   unmapped, poisoned and reclaimed. A KOperation native emission is an
   execution cache of its owning BPF component, not a native fallback.

## Ranked open problems and deciding experiments

1. **Import/type closure before verifier:** U binds P's unresolved imports
   from same-build C, typed component exports and L1 effects; rerun P's 139
   candidates through actual KVM load and differential tests. Baseline:
   [U](../archive/experiments/u-imports/STATUS.md) has 235/259 candidate C definitions
   but no broad admission; [P](../archive/experiments/p-planner/STATUS.md) has zero
   verifier programs in its whole-tree KOperation screen.
2. **Core machine effects and context safety:** P tests one generated proof/
   emitter pair per required effect class (barrier, CR3/TLB, trap/return,
   switch, clock/device) in real KVM, including negative verifier and context
   tests. Current positive evidence covers xadd64 and related atomics only.
3. **Core state and root takeover:** G/E2 plus L1 record and switch owned MM,
   scheduler, timer and interrupt roots, then fault/rollback in a running
   four-vCPU guest; require zero post-cut donor entries and no donor PC/SP or
   hardware root. [G](../experiments/g-migrate/STATUS.md) has live eventfd/
   pipe export/import and abort, not core ownership.
4. **Cross-load composition:** compare generated L1 typed dispatch, tail
   calls, `struct_ops` and EXT on the same package and rollback oracle;
   separately prototype any proposed upstream aggregate JIT linker and
   verify its exact verdict/address/lifetime invariants. No aggregate image
   can be claimed from existing `jit_subprogs`.
5. **Verifier/JIT bootstrap closure:** compile their actual Linux source via
   the common BPF path, verify/JIT them before handoff, admit a new package
   through the generated portal, then remove donor compiler and poison donor
   mappings in KVM. This decides the zero-donor claim; current takeovers
   ([implementation](implementation.md)) do not reach it.
