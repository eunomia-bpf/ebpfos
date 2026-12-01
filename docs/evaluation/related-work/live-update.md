# Related work: live update and hot-swappable OS components

Sources checked on 2026-10-06–07. This comparison uses the end state in
[`../design.md`](../../design.md): automatic compilation of unmodified Linux into
statically verified eBPF; functions and types as safety units; components as
groups; replacement with state migration, whole-call epochs, restartable
waits, an effect ledger, and rollback; and application-specific kernel variants
at run time. These are **requirements, not results established by this review**.

Each entry distinguishes replacement granularity, layout migration, update
consistency, safety/proof scope, and measured cost. Numbers are the authors'
reported evaluations, not eBPFOS experiments, and are not directly comparable
across machines or workloads. “No proof reported” concerns the cited work's
update mechanism, not every subsequent publication about that system.

## Operating systems designed for replacement

### IBM K42 — hot-swapping objects

The early infrastructure is Appavoo et al., *An Infrastructure for Multiprocessor
Run-Time Adaptation* (WOSS, 2002). The detailed update evaluation below is
Baumann et al., *Providing Dynamic Update in an Operating System* (USENIX ATC,
2005). [WOSS source][k42-02]; [ATC paper][k42].

- **Unit/layout:** Replace a C++ object instance through its object translation
  table entry; factories enumerate instances and redirect future creation.
  Layout and implementation changes use programmer-written export/import
  converters negotiating a common state format. Unchanged structures can
  transfer ownership without deep copying. [K42, 2005][k42]
- **Consistency/safety/proof:** A mediator blocks new calls and drains existing
  calls before transfer and rebinding. Thread generations detect quiescence.
  Encapsulation and short-lived, nonblocking kernel threads make this possible;
  the paper supplies mechanisms and experiments, not a formal proof of arbitrary
  replacement-code or migration correctness. [K42, 2005][k42]
- **Cost/limits:** Factory bookkeeping increased object-creation cost by
  0.73–12% in the tested microbenchmarks. Object-call indirection is part of
  K42's architecture. This is an OS built around objects and explicit state
  conversion, not automatic conversion of a monolithic Linux kernel.
  [K42, 2005][k42]

### PROTEOS — transactional process replacement

Giuffrida, Kuijsten, and Tanenbaum, *Safe and Automatic Live Update for
Operating Systems* (ASPLOS, 2013). [Paper][proteos].

- **Unit/layout:** Replace one or multiple OS service processes above a minimal
  message-passing kernel. LLVM instrumentation records types and allocations;
  state transfer migrates objects and relocates base/interior pointers.
  Structural changes are automated; semantic changes and ambiguous pointer
  cases require callbacks. [PROTEOS, 2013][proteos]
- **Consistency/safety/proof:** Programmer-specified state/interface filters
  establish state quiescence. New processes perform sandboxed transfer and
  checks; a transaction commits or hot-rolls back on errors, crashes, or
  timeouts. These runtime protections do not statically prove replacement code
  or abstract-state preservation; no end-to-end formal verification is reported.
  [PROTEOS, 2013][proteos]
- **Cost/limits:** The evaluation of 50 real updates reports 6–130% overhead
  on allocator operations and 3.55 seconds to replace all OS components in its
  experiment. Updateability depends on the process/event-driven structure and
  filters; the kernel substrate is outside the process-replacement unit.
  [PROTEOS, 2013][proteos]

### Theseus — Rust cells and live evolution

Boos et al., *Theseus: an Experiment in Operating System Structure and State
Management* (OSDI, 2020). [Paper][theseus].

- **Unit/layout:** Replace sets of small runtime-linked cells, including
  scheduler/runqueue and communication components. Dependency metadata selects
  cells that must evolve together. Changed structures use Rust conversion
  traits and manually implemented transfer functions in the evaluation;
  automatic generation remained ongoing work. [Theseus, 2020][theseus]
- **Consistency/safety/proof:** Load into an isolated namespace, check
  dependencies, rewrite relocations and on-stack references, transfer state,
  and publish/remove cells. Ownership controls reclamation; some critical
  stages require atomicity or handling temporary state unavailability. Rust
  enforces language invariants, with necessary unsafe code; the paper does not
  formally verify the complete switching protocol. [Theseus, 2020][theseus]
- **Cost/limits:** Three examples took 19.5–65.6 ms in total; these are not
  all downtime. The communication example reports median downtime of 385 µs.
  The results concern a redesigned Rust OS and explicit transfers, not
  unchanged Linux source or termination proofs. [Theseus, 2020][theseus]

### RedLeaf — isolation domains and recoverable drivers

Narayanan et al., *RedLeaf: Isolation and Communication in a Safe Operating
System* (OSDI, 2020). [Paper][redleaf].

- **Unit/layout:** Dynamically load and terminate language-based domains.
  Private heaps are isolated; ownership-bearing references transfer objects
  through a shared heap without copying. Shadow drivers recover failed driver
  domains. General cross-version data-layout migration is not presented.
  [RedLeaf, 2020][redleaf]
- **Consistency/safety/proof:** Generated proxies track continuations, unwind
  failed calls, reject subsequent entries, and support reclaiming domain-owned
  resources. Safe Rust and interface restrictions enforce isolation; the
  microkernel, unsafe libraries, device interfaces, compiler, and compilation
  environment are trusted. This is fault containment, not a proof of arbitrary
  state-preserving live upgrade or termination. [RedLeaf, 2020][redleaf]
- **Cost/limits:** A block-driver experiment crashing the driver every second
  reduced write throughput from 423 to 356 MB/s, reported as 16%. This includes
  recovery cost. Replacement/recovery operates at explicit domain interfaces;
  it does not admit arbitrary native kernel functions through a static verifier.
  [RedLeaf, 2020][redleaf]

## Updating an existing Linux kernel

### Ksplice — object-code differences, function replacement

Arnold and Kaashoek, *Ksplice: Automatic Rebootless Kernel Updates* (EuroSys,
2009). [Paper][ksplice].

- **Unit/layout:** Compare original and patched object code, resolve references
  against the running kernel, and redirect changed functions. Automation covers
  patches without semantic data changes. Layout/state changes require custom
  update code; shadow structures can attach additional fields without moving
  the original objects. [Ksplice, 2009][ksplice]
- **Consistency/safety/proof:** Stop other execution and inspect stacks to
  exclude affected active functions before installing an update; retry or
  reject when safety conditions fail. This establishes an activation condition,
  not memory safety or functional correctness of the new native code. No formal
  end-to-end update proof is reported. [Ksplice, 2009][ksplice]
- **Cost/limits:** The paper reports about 0.7 ms of execution interruption
  for installation. In its historical security-patch set, 56 of 64 patches
  needed no new programmer code; the remaining eight needed custom code.
  This is evidence about that set, not arbitrary kernel evolution or general
  automatic type migration. [Ksplice, 2009][ksplice]

### kpatch — patch construction and Linux livepatch integration

Sources: the project's *README* and *Patch Author Guide* (project documentation,
accessed 2026), rather than a claimed research-paper evaluation.
[README][kpatch]; [author guide][kpatch-guide].
For the historical mechanism, see Lawrence and de Souza, *Kernel Livepatching:
An Introduction* (Linux Foundation mentorship webinar, 2024).
[Slides][livepatch-history].

- **Unit/layout:** Build old/new kernels, extract changed function sections,
  and construct a native livepatch module. kpatch patches functions, not data
  layouts; structure changes need reworking, often with callbacks or shadow
  variables. Changes to static data are not directly supported.
  [kpatch documentation, 2026][kpatch]
- **Consistency/safety/proof:** The original kpatch used `stop_machine()` and
  stack checks to switch tasks together, retrying if unsafe; current generated
  modules use upstream Linux livepatch's per-task model.
  [Historical mechanism, 2024, slides 16–17][livepatch-history]. The guide requires
  expert analysis of every patch and explicitly says build success is not
  evidence of safety. No static proof of a patch's semantics is supplied.
  [kpatch documentation, 2026][kpatch-guide]
- **Cost/limits:** Redirection and any added state handling contribute runtime
  cost; the README provides no universal overhead measurement. Unsupported
  targets include functions lacking an `fentry` hook, `__init` code, and vDSO
  functions. The current README declares maintenance mode/deprecation starting
  with Linux 6.19, pointing to upstream `klp-build`.
  [kpatch documentation, 2026][kpatch]

### Linux livepatch — consistency, shadow variables, and callbacks

Sources: *Livepatch*, *Reliable Stacktrace*, *Shadow Variables*, *(Un)patching
Callbacks*, and *System State Changes* (Linux kernel documentation, accessed 2026).
[Consistency][livepatch]; [shadows][shadows]; [callbacks][callbacks];
[system state][system-state]; [stacktrace requirements][reliable-stacktrace].

- **Unit/consistency:** Replace ftrace-eligible functions, grouped in a patch.
  The consistency model combines kGraft's per-task state and kernel-exit
  switching with kpatch's stack checking. Sleeping tasks can switch when no
  affected function is on their stack; user/kernel boundaries and idle-loop
  points provide other opportunities. Interrupt handlers inherit the interrupted
  task's patch state. Old and new tasks coexist during transition: this is not
  instantaneous global publication. A transition can remain incomplete
  indefinitely; reversal is supported. Forcing completion permanently disables
  patch-module removal. [Linux documentation, 2026][livepatch]
  Stack-based switching requires reliable unwinding that reports all relevant
  return targets or rejects the trace; best-effort diagnostic traces are
  insufficient. [Linux documentation, 2026][reliable-stacktrace]
- **Layout:** Shadow variables store extra data separately in a hash table
  indexed by parent address and an identifier. Original layout stays intact;
  a patch may allocate shadows lazily. Patch authors manage synchronization,
  initialization, and lifetime. This can implement a layout-changing fix through
  side storage, but is not automatic relayout of every existing object and
  reader/writer. It adds allocation, storage, and lookup cost; the documentation
  gives no general numerical overhead. [Linux documentation, 2026][shadows]
- **Safety/proof/limits:** Patch/unpatch callbacks support global-state repair
  and paired cleanup, with author-selected barriers, locks, or `stop_machine()`.
  System-state identifiers/versioning help manage cumulative patches' state
  changes; callbacks/shadows may make reverting to older code unsafe, so code
  redirection reversal alone does not establish state rollback.
  [System state, 2026][system-state]. These mechanisms do not prove semantic
  correctness or generate an exhaustive registration-effect ledger. Function
  tracing eligibility also excludes the livepatch/ftrace machinery itself.
  No formal complete-protocol proof is provided by these documents.
  [Callbacks][callbacks], [system state][system-state], [limitations][livepatch].

### Linux Live Update Orchestrator (LUO) and Kexec HandOver (KHO)

Sources: *Live Update Orchestrator*, *Kexec Handover Subsystem*, and *Kexec
Handover ABI* (Linux kernel documentation, accessed 2026).
[LUO][luo]; [KHO][kho]; [ABI][kho-abi].

- **Unit/layout:** Replace the whole kernel using kexec. KHO preserves specified
  memory regions and passes metadata in a flattened device tree; scratch
  regions protect preserved memory during new-kernel boot. LUO groups selected
  stateful file objects into named sessions. Participating handlers serialize
  and reconstruct resources. A versioned serialization ABI can decouple kernel
  layouts, but compatible formats and migrations remain subsystem responsibilities.
  [LUO][luo], [KHO][kho], [ABI][kho-abi].
- **Consistency/safety/proof:** Handlers preserve resources while workloads
  run, freeze them before transition, retrieve them in the new kernel, and
  finish cleanup. Freeze failure aborts handover and unfreezes resources.
  A new-kernel finish failure retains session resources for retry; unresolved
  resources are discarded at the next update. These are stage-specific recovery
  rules, not arbitrary post-handover rollback or a formal workload-preservation
  proof. [LUO documentation, 2026][luo]
- **Cost/limits:** Serialization, retained/scratch memory, freezing, and kernel
  boot are costs; these documents establish no universal downtime figure.
  Preservation requires explicit handlers and ABI compatibility. LUO is
  resource handover across a kernel transition, not independent function/type
  replacement inside the continuing kernel. [LUO][luo], [KHO][kho].

### DynAMOS — adaptive function cloning

Makris and Ryu, *Dynamic and Adaptive Updates of Non-Quiescent Subsystems in
Commodity Operating System Kernels* (EuroSys, 2007). [Paper][dynamos].

- **Unit/layout:** Redirect cloned native functions, selecting among editions
  and coordinating subsystem updates. Shadow structures add fields using
  address-keyed mappings; original layouts remain. Long-lived objects missing
  shadows require compatible access logic. [DynAMOS, 2007][dynamos]
- **Consistency/safety/proof:** Usage counters and stack/program-counter
  checks detect when removal is safe; multiple update phases synchronize paths.
  Long-running kernel threads can transfer state and exit through an updated
  sleep routine, then restart. Non-quiescent update therefore still needs
  suitable safe points. The paper assumes manually prepared updates are
  semantically correct and bug-free; it does not prove that assumption.
  [DynAMOS, 2007][dynamos]
- **Cost/limits:** The measured redirection handler averaged 20 ns; tested
  function overhead was mostly 1–8%, with larger penalties for short functions.
  These are function measurements, not whole-kernel overhead. Adaptive native
  replacement anticipates specialization, but provides neither verified eBPF
  admission nor general automatic layout migration. [DynAMOS, 2007][dynamos]

### LUCOS — virtualization-assisted update

Chen et al., *Live Updating Operating Systems Using Virtualization* (VEE,
2006). [Paper][lucos].

- **Unit/layout:** Update Linux functions and data on Xen. Old/new structure
  versions coexist; programmer-provided transfer functions can express
  multiple-to-multiple mappings. Write protection, write traps, and single-step
  handling synchronize versions after writes. [LUCOS, 2006][lucos]
- **Consistency/safety/proof:** Function-entry redirection permits new code
  while old activations finish; callbacks and tracking govern synchronization
  and retirement, avoiding initial global quiescence. The paper assumes tested,
  bug-free patches and warns that a patch crashing the kernel cannot be rolled
  back. No formal proof of replacement-code or transformation correctness is
  reported. [LUCOS, 2006][lucos]
- **Cost/limits:** The authors report less than 1% degradation against
  Xen-Linux in their evaluation, not against native Linux. Data synchronization
  incurs traps while versions coexist. Hypervisor dependence, custom transfers,
  and compatible coexistence of versions distinguish it from a single typed
  state epoch with static admission. [LUCOS, 2006][lucos]

## Dynamic software updating (DSU) for applications

### Ginseng — function/type updates with analysis

Neamtiu et al., *Practical Dynamic Software Updating for C* (PLDI, 2006), with
the formal foundation in Stoyle et al., *Mutatis Mutandis: Safe and Predictable
Dynamic Software Updating* (POPL, 2005). [Ginseng][ginseng]; [formal paper][proteus].

- **Unit/layout:** Update C functions, signatures, globals, and named types.
  Function indirection and type wrappers support lazy in-place transformation;
  reserved representation space constrains growth. Generated transformers can
  be edited, and semantic state changes need programmer logic.
  [Ginseng, 2006][ginseng]
- **Consistency/safety/proof:** Static updateability analysis and runtime
  constraints admit updates at suitable points; old activations may remain if
  they will not concretely access changed representations. The Proteus calculus
  proves typing preservation/progress and analysis soundness. This is update
  type safety in a formal language, not proof of arbitrary C memory safety,
  application semantics, or whole-call version isolation.
  [Ginseng, 2006][ginseng]; [POPL, 2005][proteus]
- **Cost/limits:** The PLDI server evaluation reports under 5 ms to apply
  patches and 0–32% throughput overhead. Indirection, wrappers, C idiom
  restrictions, and update-point preparation are material costs/limits; the
  reported evaluation concerns single-threaded servers. [Ginseng, 2006][ginseng]

### Kitsune — whole-program C replacement

Hayden et al., *Kitsune: Efficient, General-purpose Dynamic Software Updating
for C* (OOPSLA, 2012). [Paper][kitsune].

- **Unit/layout:** Replace the entire program. Threads unwind at explicit
  update points; the new program enters `main`, restores state, and routes
  control to corresponding points. `xfgen` generates graph-traversing
  transformers from specifications, permitting representation changes without
  permanent type wrappers. The 109-line loading driver itself is not updatable.
  [Kitsune, 2012, §2.1][kitsune]
- **Consistency/safety/proof:** Threads rendezvous before replacement;
  programmers choose states with little in-flight work and specify migration
  and control restoration. This avoids continued old application frames, but
  does not prove that chosen points or transformations preserve semantics.
  The paper reports no formal proof of complete update correctness.
  [Kitsune, 2012][kitsune]
- **Cost/limits:** Normal execution overhead measured for four applications
  ranged from −2.18% to 2.35%, described as noise; Tor was updated but not
  benchmarked for this overhead. Median total update times were under 40 ms
  except icecast, at about 0.9–1 s due to internal timing. These include
  rendezvous, not just migration. Source changes and migration specifications
  are required. Generated migrations assume no interior pointers and standard
  allocation; library state and control restoration need explicit handling.
  [Kitsune, 2012, §§3.2, 4.3][kitsune]

### UpStare — reconstructing active stacks

Makris and Bazzi, *Immediate Multi-Threaded Dynamic Software Updates Using
Stack Reconstruction* (USENIX ATC, 2009). [Paper][upstare].

- **Unit/layout:** Update C programs including active functions and
  stack-resident data. Instrumented execution saves/unwinds frames, transforms
  global/local state, and reconstructs stacks at mapped new-version
  continuations. A patch generator proposes mappings and transformers, which
  developers adjust. [UpStare, 2009][upstare]
- **Consistency/safety/proof:** Coordinate threads/processes so only new code
  executes after reconstruction. Blocking I/O wrappers let threads reach
  update points. Atomicity/bounded-delay claims depend on valid mappings and
  supported blocking operations. The paper separates update mechanism from
  semantic safety and explicitly lacks automatic safety analysis; it does not
  prove arbitrary mappings correct. [UpStare, 2009][upstare]
- **Cost/limits:** The best instrumented KissFFT configuration showed 38.2%
  runtime overhead against the best native configuration on a Pentium M.
  That diagnostic did not perform an update. Code expansion drives cost;
  automatic pointer transformation, shared-memory state updates, and in-transit
  data updates were implementation limitations. [UpStare, 2009][upstare]

### Rubah — Java updates on a stock JVM

Pina, Veiga, and Hicks, *Rubah: DSU for Java on a Stock JVM* (OOPSLA, 2014).
[Paper][rubah].

- **Unit/layout:** Replace Java application classes using bytecode rewriting,
  libraries, and version-specific loading. Objects transform eagerly in parallel
  or lazily through temporary proxies. Generated default conversions and custom
  transformers support substantial field/class changes. [Rubah, 2014][rubah]
- **Consistency/safety/proof:** Threads rendezvous at programmer-added update
  points and resume new code after control migration. The paper gives invariants
  and correctness reasoning for object conversion and alias/proxy handling;
  this is not an end-to-end proof of update semantics or JVM correctness.
  [Rubah, 2014][rubah]
- **Cost/limits:** Tested steady-state overhead was −1.0% to 2.5%, described
  as measurement noise. Lazy updates typically paused H2/Voldemort for 2–3 s
  and recovered 90% of steady-state performance within 30 s. Eager migration
  of large heaps could pause for tens of seconds to minutes. Applications still
  need update points, control migration, and custom semantic conversion.
  [Rubah, 2014][rubah]

## Recovery through restart

### Microreboot — fine-grained application recovery

Candea et al., *Microreboot—A Technique for Cheap Recovery* (OSDI, 2004).
[Paper][microreboot].

- **Unit/layout:** Restart EJB/WAR application components or dependent groups
  in JBoss. Important state lives in dedicated stores outside restarted
  components; transient state is discarded. This is recovery, not a general
  versioned layout-migration mechanism. [Microreboot, 2004][microreboot]
- **Consistency/safety/proof:** Isolation, external transactional/session
  state, resource cleanup, and retryable calls enable recovery. Non-idempotent
  interactions require rollback or compensation. The paper gives design
  conditions and fault-injection evidence, not a formal switching proof.
  [Microreboot, 2004][microreboot]
- **Cost/limits:** In the auction-system evaluation, recovery and lost work
  improved by an order of magnitude over full reboots. Fault-free throughput
  differed by under 2% across tested configurations, within error; remote
  session storage increased latency by 70–90%. Recovery depends on the
  crash-only structure and state-store correctness, and need not preserve
  an interrupted call's execution. [Microreboot, 2004][microreboot]

### Otherworld — reboot the kernel, resurrect applications

Depoutovitch and Stumm, *Otherworld—Giving Applications a Chance to Survive
OS Kernel Crashes* (EuroSys, 2010). [Paper][otherworld].

- **Unit/layout:** Microreboot the entire Linux kernel into a crash kernel
  while preserving application memory. Reconstruct address spaces, open files,
  and supported resources; applications may register recovery procedures.
  Kernel objects are recovered/rebuilt, not generally migrated between
  arbitrary versions of their layouts. [Otherworld, 2010][otherworld]
- **Consistency/safety/proof:** Attempt to resume applications where the crash
  interrupted them, or invoke recovery code. Success depends on surviving
  application state and recoverable metadata; corrupted state can defeat
  recovery. The work gives experiments, not a formal guarantee of resurrection
  after arbitrary faults. [Otherworld, 2010][otherworld]
- **Cost/limits:** Default normal execution adds no overhead; enhanced memory
  protection adds overhead, with the abstract reporting 4–12%. The experiments
  restored applications in over 97% of cases. This is an empirical recovery
  rate, not a proof. Automatic TCP/UDP sockets and pipe resurrection remained
  future work. [Otherworld, 2010][otherworld]

### Nooks — isolate and restart kernel extensions

Swift, Bershad, and Levy, *Improving the Reliability of Commodity Operating
Systems* (SOSP, 2003). [Paper][nooks].

- **Unit/layout:** Isolate native kernel extensions/drivers in lightweight
  protection domains, interpose on calls, and track kernel objects/resources
  for cleanup and restart. There is no general cross-version layout migration.
  [Nooks, 2003][nooks]
- **Consistency/safety/proof:** Page protection and wrappers catch many
  erroneous accesses; recovery unloads/reinitializes the extension. Nooks
  explicitly targets bugs rather than malicious code and is not complete
  memory-safety enforcement. The 99% recovery result concerns injected faults
  that crashed native Linux, not a verified safety guarantee. No formal proof
  of general restart correctness is reported. [Nooks, 2003][nooks]
- **Cost/limits:** Results vary substantially with boundary-crossing frequency:
  negligible MP3-playback cost, about 10% network throughput loss, about 25%
  longer VFAT compilation, and nearly 60% lower kHTTPD throughput. Restarting
  a driver alone can still disrupt applications and lose device/session state.
  [Nooks, 2003][nooks]

### Shadow drivers — preserve the interface during driver recovery

Swift et al., *Recovering Device Drivers* (OSDI, 2004). [Paper][shadow-drivers].

- **Unit/layout:** Restart a failed driver behind a class-specific shadow.
  Shadows record configuration and operations, stand in for the driver, and
  replay state to reinitialize its replacement. The tested classes are sound,
  network, and IDE storage. Arbitrary cross-version structure migration is
  not established. [Shadow drivers, 2004][shadow-drivers]
- **Consistency/safety/proof:** Nooks isolates faults; the shadow answers,
  queues, blocks, retries, or rejects requests during recovery, then resumes
  forwarding. This reconstructs class-specific device behavior rather than
  preserving every interrupted invocation. Correctness depends on failure
  detection and recovery logic; no formal proof is reported.
  [Shadow drivers, 2004][shadow-drivers]
- **Cost/limits:** Across nine applications, the full shadow-driver system
  averaged 99% of native performance and never fell below 97%, while CPU
  utilization could increase substantially. Incremental shadowing over Nooks
  was small. Device-class knowledge and detectable failures constrain recovery;
  this does not establish generic OS component replacement.
  [Shadow drivers, 2004][shadow-drivers]

## Composition and database state evolution

### Cordis — spatiotemporal composability

Shi, Zhang, and Cui, *A Programming Paradigm for Spatiotemporal Composability*
(arXiv:2608.25512v1, 2026; preprint, no conference venue asserted).
[Record][cordis-record]; [paper][cordis].

- **Unit/layout:** Compose and hot-replace context-mediated components.
  Revertible effects retain inverses; reactive coeffects activate/deactivate
  components as dependencies change. This manages registrations/lifecycles,
  not arbitrary native heap-layout migration. [Cordis, 2026][cordis]
- **Consistency/safety/proof:** The dynamic-composition calculus proves
  reversion and compositional properties up to observational equivalence,
  under its mediation/independence assumptions; confluence has additional
  hypotheses including total provision. Effects beyond the reversible system
  boundary, such as emitted network data, are not undone. These proofs do not
  establish SMP kernel quiescence, in-flight call safety, or BTF migration.
  [Cordis, 2026, §§3–4, 6.1][cordis]
- **Cost/limits:** The TypeScript implementation and Koishi case study provide
  adoption evidence; controlled overhead measurement remains future work.
  Applying the calculus to concurrent kernel replacement requires additional
  modeling and proof, as `design.md` itself specifies.
  [Cordis, 2026, §5.3][cordis]

### F1 — asynchronous schema change

Rae et al., *Online, Asynchronous Schema Change in F1* (PVLDB 6(11), 2013).
[Paper][f1].

- **Unit/layout:** Change relational schema elements such as columns,
  indexes, and constraints. Intermediate delete-only/write-only states and
  background reorganization bridge physical representations while servers
  adopt schemas asynchronously. This is stored-data evolution, not code
  replacement. [F1, 2013][f1]
- **Consistency/safety/proof:** Schema leases and write fencing bound
  concurrently usable versions; compatible intermediate schemas prevent
  corruption while transactions continue. The paper provides a formal model
  and correctness proof of its schema-change protocol, not arbitrary
  transformation semantics. Queries are not automatically rewritten.
  [F1, 2013][f1]
- **Cost/limits:** Changes without data reorganization typically took 10–20 min
  because of lease staging. Production measurements across 19 changes showed
  median query latency rising 3.5% and median write latency rising 67.3%.
  These observational comparisons are not isolated overhead measurements.
  Supported transitions must satisfy the protocol's compatibility rules.
  [F1, 2013, §§4–5][f1]

### BullFrog — one logical schema switch, lazy physical migration

Bhattacherjee et al., *BullFrog: Online Schema Evolution via Lazy Evaluation*
(SIGMOD, 2021). [Paper][bullfrog].

- **Unit/layout:** A PostgreSQL extension activates a new logical schema
  immediately, including incompatible changes, and migrates affected rows
  when transactions need them. Demonstrations include splits, aggregation,
  and joins. [BullFrog, 2021][bullfrog]
- **Consistency/safety/proof:** Concurrency control and migration tracking
  ensure exactly-once physical migration under concurrent access. The paper
  gives invariant reasoning, not machine-checked verification of arbitrary
  migration queries. New integrity constraints must be explicitly redeclared;
  conflicting existing rows require synchronous validation or may fail to
  migrate under pure lazy execution. Incompatible changes require front ends
  to switch together; queries to the inactive schema are rejected.
  [BullFrog, 2021][bullfrog]
- **Cost/limits:** Modified TPC-C experiments show little disturbance for some
  migrations but significant latency/throughput effects for heavier joins and
  high offered load. Background work, tracking, constraint maintenance, and
  first-access migration all cost resources. Its granularity is relational
  records/transactions, without raw kernel aliases, interrupt contexts, or
  concurrent code retirement. [BullFrog, 2021, §§2–4][bullfrog]

### Online table-copy tools — gh-ost as a concrete example

Sources: GitHub's *gh-ost README*, *Requirements and limitations*, and
*Command-line flags* (project documentation, accessed 2026).
[README][ghost]; [requirements][ghost-limits]; [flags][ghost-flags].

- **Unit/layout:** Create a shadow table with a changed MySQL schema, copy
  rows incrementally, apply ongoing changes from the binary log, then replace
  the original table. This changes table storage rather than running program
  types. [gh-ost documentation, 2026][ghost]
- **Consistency/safety/proof:** Catch-up and controlled cutover coordinate
  publication; test migrations on replicas can compare old and new tables.
  The project documentation provides operational safeguards, not a formal
  proof that any requested schema change preserves application meaning.
  Schema changes can discard rows violating new constraints; the documented
  `--panic-on-warnings` option aborts on associated SQL warnings.
  [gh-ost documentation, 2026][ghost], [flags][ghost-flags]
- **Cost/limits:** Copying requires additional table space and write/I/O work;
  throttling pauses both copying and event application. The README supplies no
  universal overhead figure. Completion waits for copying/catch-up and a
  successful cutover, unlike immediate logical publication with lazy physical
  conversion. Both tables need a shared unique key with no NULL values;
  foreign-key constraints are unsupported.
  [gh-ost documentation, 2026][ghost], [requirements][ghost-limits]

## Comparison with the eBPFOS requirements

Our inference from the cited scopes is that **none of these works demonstrates
the entire eBPFOS contract**. That does not mean layout changes, specialization,
reversal, or formal proofs are individually novel. Nor does it prove the
eBPFOS combination feasible. In particular, preserving retained fields is not
by itself a proof that a migration preserves abstract state; reversing a
registration cannot undo an externally observed I/O effect.

[k42-02]: https://www.eecg.utoronto.ca/~stumm/Appavoo-USENIXATC02.html
[k42]: https://static.usenix.org/events/usenix05/tech/general/full_papers/baumann/baumann_html/index.html
[proteos]: https://www.minix3.org/docs/conf/asplos-2013.pdf
[theseus]: https://www.theseus-os.com/kevinaboos/docs/theseus_boos_osdi2020.pdf
[redleaf]: https://users.cs.utah.edu/~aburtsev/doc/redleaf-osdi20.pdf
[ksplice]: https://pdos.csail.mit.edu/papers/ksplice%3Aeurosys.pdf
[kpatch]: https://github.com/dynup/kpatch/blob/master/README.md
[kpatch-guide]: https://github.com/dynup/kpatch/blob/master/doc/patch-author-guide.md
[livepatch-history]: https://events.linuxfoundation.org/wp-content/uploads/2024/05/Linux-Livepatch_-Introduction-Mentorship-Webinar-5-22-24.pdf
[livepatch]: https://docs.kernel.org/livepatch/livepatch.html
[reliable-stacktrace]: https://docs.kernel.org/livepatch/reliable-stacktrace.html
[shadows]: https://docs.kernel.org/livepatch/shadow-vars.html
[callbacks]: https://docs.kernel.org/livepatch/callbacks.html
[system-state]: https://docs.kernel.org/livepatch/system-state.html
[luo]: https://docs.kernel.org/core-api/liveupdate.html
[kho]: https://docs.kernel.org/core-api/kho/index.html
[kho-abi]: https://docs.kernel.org/core-api/kho/abi.html
[dynamos]: https://files.mkgnu.net/files/dynamos/doc/papers/dynamos_eurosys_07.pdf
[lucos]: https://agassiz.cs.umn.edu/Paper/chen.haibo.vee06.pdf
[ginseng]: https://www.cl.cam.ac.uk/~pes20/group_papers/ginseng.pdf
[proteus]: https://www.cs.umd.edu/~mwh/papers/proteus-popl.pdf
[kitsune]: https://www.cs.umd.edu/~mwh/papers/kitsune.pdf
[upstare]: https://www.usenix.org/legacy/event/usenix09/tech/full_papers/makris/makris.pdf
[rubah]: https://mhicks.me/papers/rubah-oopsla14.pdf
[microreboot]: https://www.usenix.org/legacy/publications/library/proceedings/osdi04/tech/full_papers/candea/candea_html/index.html
[otherworld]: https://www.eecg.toronto.edu/~stumm/Papers/Depoutovitch-EuroSys10.pdf
[nooks]: https://cgi.cse.unsw.edu.au/~cs9242/25/papers/Swift_BL_03.pdf
[shadow-drivers]: https://www.usenix.org/legacy/events/osdi04/tech/swift/swift_html/index.html
[cordis-record]: https://arxiv.org/abs/2608.25512v1
[cordis]: https://arxiv.org/pdf/2608.25512v1
[f1]: https://research.google.com/pubs/archive/41376.pdf
[bullfrog]: https://www.cs.umd.edu/~abadi/papers/bullfrog-sigmod.pdf
[ghost]: https://github.com/github/gh-ost/blob/master/README.md
[ghost-limits]: https://github.com/github/gh-ost/blob/master/doc/requirements-and-limitations.md
[ghost-flags]: https://github.com/github/gh-ost/blob/master/doc/command-line-flags.md

### what none of them can do

“None” means no cited system demonstrates the requirement **with the rest of
the design**, not that each isolated mechanism is absent from all prior work.

| eBPFOS requirement from `design.md` | Closest prior capability | Remaining gap in the cited work |
|---|---|---|
| Compile the entire unchanged Linux kernel automatically into verified, replaceable eBPF | Native patch extraction in [Ksplice][ksplice]/[kpatch][kpatch]; compiler-assisted [PROTEOS][proteos] updates | No whole-kernel Linux-to-eBPF compilation and stock-verifier admission. |
| Functions and types are safety units; groups do not define safety | Function patching in [Linux livepatch][livepatch]; named-type updates in [Ginseng][ginseng] | No inferred field-write authority and static admission for every Linux function and type. |
| One logical type version per epoch; coordinated reader/writer publication and eager or lazy object migration | Coordinated [Theseus][theseus] evolution; [F1][f1]/[BullFrog][bullfrog] schema protocols | No automatic BTF migration plus publication of the complete Linux reader/writer closure. |
| Every call stays within one version, including restartable waits | [K42][k42] quiescence; [UpStare][upstare] stack reconstruction; [livepatch][livepatch] task transitions | No generic lowering of Linux waits into restart points coupled to statically verified function/type replacement. |
| Rebind/revert every version-owned registration and exclude references to retired code | [Cordis][cordis] inverses/coeffects; [Nooks][nooks] resource tracking; [livepatch callbacks][callbacks] | No automatically extracted Linux effect ledger with a proof covering concurrent kernel calls and migration. |
| Replace switching dependencies under the same verified protocol | [Theseus][theseus] evolution-client replacement; [DynAMOS][dynamos] self-update; whole-kernel [LUO][luo] | No demonstrated replacement of the verifier/JIT/runtime as verified eBPF under that same protocol. |
| Publish application-specific kernel variants and cleanly remove them at exit | Per-resource [K42][k42] adaptation and adaptive [DynAMOS][dynamos] editions | No automatic specialization of unchanged Linux with verifier admission, type epochs, and exhaustive effect cleanup. |
| Prove the combined switching contract while retaining near-native execution | [Ginseng's formal foundation][proteus], [F1][f1], and [Cordis][cordis] prove narrower models | No proof and performance evidence for the complete Linux/eBPF contract, including migration, concurrent retirement, context rules, and rollback. |
