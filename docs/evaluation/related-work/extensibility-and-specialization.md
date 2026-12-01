# Safe kernel extensibility, verification, compartmentalization and specialization

Researched with live web search on 2026-10-06 and 2026-10-07. This comparison
uses primary papers and project sources; venues and years identify the cited
versions.
Linux mechanisms are described against Linux 6.12 (2024), rather than an
unspecified moving mainline. Performance figures are the authors' results
for their stated workloads, not measurements performed by this project.

The reference is the **end state** in [`../design.md`](../../design.md): automatic
compilation of unmodified Linux into statically verified eBPF; functions and
types as safety units; components as groups; replacement of any function or
type with quiescence, state migration, effect rebinding and rollback; and
application-specific variants inside a running shared kernel. These are
requirements, not achievements established by this review. Limits below mean
limits of the cited design or evaluation, not proofs that an approach cannot
be extended.

## Language-based and fault-isolated extensibility

### SPIN

**Capability, safety and granularity.** SPIN dynamically links Modula-3
extensions into the kernel. Type safety, compiler-enforced interfaces and
logical protection domains control access; event handlers provide fine-grained
extension points. Its kernel and extension language were designed together;
this is not automatic verification of existing Linux C.
[Bershad et al., *Extensibility, Safety and Performance in the SPIN Operating System*, SOSP 1995](https://cseweb.ucsd.edu/~savage/papers/Sosp95.pdf).

**Performance and limits.** Table 2 reports a protected in-kernel null call
of 0.13 µs on the evaluated DEC Alpha system, versus a 4 µs SPIN system call.
This demonstrates cheap protected communication, not whole-kernel equivalence
or universal replacement. Authority depends on exported interfaces and trusted
language/runtime machinery; the paper does not supply automatic live type
migration or a kernel-wide reversible effect ledger.
[SPIN paper, §§3–5, SOSP 1995](https://cseweb.ucsd.edu/~savage/papers/Sosp95.pdf).

### VINO

**Capability, safety and granularity.** VINO admits native grafts at
object/function extension points using software fault isolation and lightweight
transactions. Permanent kernel-state changes use accessor functions paired
with undo functions; calls are recorded on a per-transaction undo stack.
Two-phase locking and resource limits support abort/recovery from misbehaving
grafts. Safety depends on runtime confinement, mediation and recovery, rather
than static proof of every kernel function.
[Seltzer et al., *Dealing With Disaster: Surviving Misbehaved Kernel Extensions*, OSDI 1996](https://www.seltzer.com/assets/publications/Dealing-with-Disaster-Surviving-Misbehaving-Kernel-Extensions.htm).

**Performance and limits.** On a 120 MHz Pentium, the protected read-ahead
graft takes 107 µs, including 3 µs of SFI overhead (Table 3); SFI adds 187 µs
to the encryption graft (Table 6). These are historical graft measurements,
not whole-kernel results. Trusted accessor/undo implementations and supported
graft points constrain coverage. Transaction abort does not establish
arbitrary concurrent function/type replacement with persistent effect rebinding.
[VINO paper, §§3–4, OSDI 1996](https://www.seltzer.com/assets/publications/Dealing-with-Disaster-Surviving-Misbehaving-Kernel-Extensions.htm).

### Exokernel

**Capability, safety and granularity.** Exokernel separates resource protection
from management: a small kernel securely exports physical resources to
untrusted library OSes. Secure bindings, visible revocation and an abort
protocol protect ownership. Applications can choose their own abstractions and
policies; the protection units are resources and bindings, not verified Linux
functions or versioned C types.
[Engler, Kaashoek and O'Toole, *Exokernel: An Operating System Architecture for Application-Level Resource Management*, SOSP 1995](https://pdos.csail.mit.edu/6.828/2008/readings/engler95exokernel.pdf).

**Performance and limits.** Moving authorization to binding time makes
repeated resource use cheap. ExOS virtual-memory and IPC primitives are
reported 5–40× faster than Ultrix's on the evaluated historical hardware;
these are primitive costs, not current Linux application results. This
architecture requires new library OS implementations above a resource interface.
It does not statically
verify their entire code or automatically transform a monolithic Linux kernel
into replaceable verified functions.
[Exokernel paper, §§3–6, SOSP 1995](https://pdos.csail.mit.edu/6.828/2008/readings/engler95exokernel.pdf).

### Singularity

**Capability, safety and granularity.** Software-isolated processes (SIPs)
use language safety, static verification and runtime checks. Contract-based
channels transfer ownership through an exchange heap. SIPs do not share
writable objects; the isolation unit is the process/object space. Unsafe
implementation code remains trusted.
[Hunt and Larus, *Singularity: Rethinking the Software Stack*, ACM SIGOPS Operating Systems Review 2007](https://pdos.csail.mit.edu/6.828/2008/readings/hunt07singularity.pdf).

**Performance and limits.** SIPs can share an address space, avoiding page
table creation and TLB flushing for software-only isolation; ownership transfer
supports cheap communication. Crucially, a running SIP is sealed: it cannot
dynamically load or generate code into itself. Extensions run in new SIPs.
This is a purpose-built managed system, not arbitrary in-place Linux
function/type replacement.
[Singularity paper, §2, OSR 2007](https://pdos.csail.mit.edu/6.828/2008/readings/hunt07singularity.pdf).

## eBPF and verification

### Linux eBPF verifier

**Capability, safety and granularity.** The verifier tracks register/stack
types, scalar ranges, pointer bounds and references, and checks calls against
program-type-specific contracts. Admission covers BPF programs and their
subprograms under those contracts; it does not verify the native kernel
implementations of permitted helpers. Access authority is defined by the BPF
interface, not automatically inferred from each Linux function's source writes.
[Linux verifier documentation, Linux 6.12, 2024](https://docs.kernel.org/6.12/bpf/verifier.html).

**Performance and limits.** Verification is a load-time cost; state pruning
reduces repeated exploration, and JIT execution avoids interpretation. This
does not prove functional correctness or the verifier's own correctness.
Analysis budgets and permitted interfaces constrain accepted programs.
Documented verifier bugs motivate independent validation; the cited state
embedding work detects approximation bugs through testing rather than proving
the complete verifier sound.
[Linux BPF design Q&A, Linux 6.12, 2024](https://docs.kernel.org/6.12/bpf/bpf_design_QA.html);
[Sun and Su, *Validating the eBPF Verifier via State Embedding*, OSDI 2024](https://www.usenix.org/conference/osdi24/presentation/sun-hao).

### kfuncs

**Capability, safety and granularity.** kfuncs expose selected kernel
functions to BPF through BTF signatures and verifier annotations. Flags encode
properties such as acquisition/release of references, nullable returns and
trusted arguments. The unit is an explicitly registered callable interface;
the native function body remains trusted.
[Linux kfunc documentation, Linux 6.12, 2024](https://docs.kernel.org/6.12/bpf/kfuncs.html).

**Performance and limits.** They provide direct access to kernel services
without implementing those services in bytecode. Costs depend on the called
function; this documentation is not a benchmark. kfuncs are not a stable UAPI
and require deliberate exposure and contracts. They do not automatically admit
arbitrary Linux functions, prove their bodies, or migrate shared kernel types.
[Linux kfunc documentation, Linux 6.12, 2024](https://docs.kernel.org/6.12/bpf/kfuncs.html).

### struct_ops

**Capability, safety and granularity.** `struct_ops` installs BPF programs
as callbacks in kernel-supported operations structures, with BTF checking,
subsystem-specific validation and registration. The units are a supported
operations table and its callback programs. The substrate constructs executable
trampolines and manages registered objects and references.
[Linux `bpf_struct_ops.c`, Linux 6.12 source, 2024](https://github.com/torvalds/linux/blob/v6.12/kernel/bpf/bpf_struct_ops.c).

**Performance and limits.** Native callers reach compiled callbacks through
the generated trampoline; the source establishes the mechanism, not a general
overhead figure. Each supported subsystem supplies its integration. Registration
and link lifetime management do not amount to automatic replacement of every
kernel function or coordinated migration of arbitrary live data layouts.
[Linux `bpf_struct_ops.c`, Linux 6.12 source, 2024](https://github.com/torvalds/linux/blob/v6.12/kernel/bpf/bpf_struct_ops.c).

### sched_ext

**Capability, safety and granularity.** `sched_ext` implements scheduling
policies with `struct sched_ext_ops` BPF callbacks and scheduler kfuncs. A BPF
scheduler can be loaded and unloaded while Linux runs. Verification is combined
with runtime monitoring: errors, stalled runnable tasks or termination trigger
fallback to the fair scheduler. The replaceable unit is scheduling policy
behind this interface.
[Linux *Extensible Scheduler Class*, Linux 6.12 documentation, 2024](https://docs.kernel.org/6.12/scheduler/sched-ext.html).

**Performance and limits.** Dispatch queues and callbacks support workload
specific policies, but policy and workload determine performance; the cited
documentation provides no universal speedup. The native scheduler core and
fallback remain essential. This is substantive runtime policy replacement,
without a demonstration of static verification of the whole scheduler or
replacement of arbitrary kernel functions/types.
[sched_ext documentation, Linux 6.12, 2024](https://docs.kernel.org/6.12/scheduler/sched-ext.html).

### BPF arena

**Capability, safety and granularity.** An arena is sparse memory shared
between BPF and userspace. Address truncation/base translation and guard regions
confine BPF accesses to an arena region of at most 4 GiB; allocation is at page
granularity. This provides **isolation, not static verification of each arena
object's bounds, lifetime or type**.
[Linux `arena.c`, Linux 6.12 source, 2024](https://github.com/torvalds/linux/blob/v6.12/kernel/bpf/arena.c);
[KFlex discussion of arena SFI, SOSP 2024, §7](https://rs3lab.github.io/assets/papers/2024/dwivedi:kflex.pdf).

**Performance and limits.** The source's x86 access sequence uses a
32-bit address conversion plus a base-relative memory instruction. Shared pages
avoid copying between the two mappings; allocation and faults still cost work.
Region confinement permits corruption within that region and supplies no
automatic field ownership, type-version migration or effect ledger.
[Linux `arena.c`, Linux 6.12 source, 2024](https://github.com/torvalds/linux/blob/v6.12/kernel/bpf/arena.c).

### PREVAIL

**Capability, safety and granularity.** PREVAIL analyzes eBPF through
abstract interpretation, including a relational Zone domain. It verifies
programs, including loop examples beyond the contemporary Linux verifier's
capabilities. Its soundness argument is about the analysis model; it is not a
mechanized proof of the complete evolving Linux verifier implementation.
[Gershuni et al., *Simple and Precise Static Analysis of Untrusted Linux Kernel Extensions*, PLDI 2019](https://doi.org/10.1145/3314221.3314590).

**Performance and limits.** On hundreds of programs, the paper reports no
more false alarms than the contemporary Linux verifier and better asymptotic
complexity. These are analysis results, not faster execution of admitted code.
Acceptance by an alternative analyzer does not imply stock Linux admission or
automatic verification of Linux C. Current PREVAIL exposes termination checking
as a separate option, so a verdict must identify its configuration.
[PREVAIL paper, PLDI 2019](https://doi.org/10.1145/3314221.3314590);
[PREVAIL project source, accessed 2026](https://github.com/vbpf/prevail).

### Verified verifier implementations: CertrBPF

**Capability, safety and granularity.** CertrBPF derives a verified C
verifier and defensive rBPF interpreter from Coq models, using CompCert
semantics. Its linear verifier checks structural invariants such as register
indices, jump targets and an ending exit. Runtime checks in the interpreter
enforce memory isolation and execution limits; this is not static proof of all
memory accesses before native execution.
[Yuan et al., *End-to-End Mechanized Proof of an eBPF Virtual Machine for Micro-controllers*, CAV 2022](https://link.springer.com/chapter/10.1007/978-3-031-13188-2_15).

**Performance and limits.** The RIOT MCU experiments report reduced
execution time and memory footprint relative to the prior rBPF interpreter.
The unit is a femto-container program in a restricted MCU runtime. A verified
defensive interpreter is meaningful implementation verification, but does not
prove Linux's full verifier/JIT, remove runtime checking, or transform Linux's
whole kernel into verified replaceable code.
[CertrBPF paper, §§8–9, CAV 2022](https://link.springer.com/chapter/10.1007/978-3-031-13188-2_15).

### Verified hybrid VM: HAVM

**Capability, safety and granularity.** HAVM extends CertrBPF with a
mechanically verified rBPF JIT for numerical ALU operations, using Coq
refinement and CompCert semantics down to a C implementation. Memory operations
retain defensive interpretation and runtime checking. The unit is an ALU
instruction sequence within a hybrid RIOT VM, not a statically admitted
arbitrary Linux function.
[Yuan, Besson and Talpin, *End-to-End Mechanized Proof of a JIT-Accelerated eBPF Virtual Machine for IoT*, CAV 2024](https://link.springer.com/chapter/10.1007/978-3-031-65627-9_16).

**Performance and limits.** The authors report MCU benchmark improvements
over CertrBPF and vanilla rBPF, including memory-heavy cases (§7). The
implementation accelerates only the ALU subset into ARM code; sensitive memory transactions remain
interpreted. It requires substantial manual proof work and does not verify
Linux's stock verifier/JIT or compile the whole kernel. Its mechanized hybrid
runtime proof is distinct from eliminating runtime checks through static admission.
[HAVM paper, §§7–8, CAV 2024](https://link.springer.com/chapter/10.1007/978-3-031-65627-9_16).

### JIT correctness: Jitterbug

**Capability, safety and granularity.** Jitterbug specifies stepwise
equivalence between a BPF instruction and emitted native instructions, then
uses symbolic evaluation and SMT to check modeled JIT implementations.
It produced an RV32 BPF JIT and found 16 previously unknown bugs in five
other Linux JITs. The verification unit is opcode translation, with explicit
machine semantics and JIT-context assumptions; this complements program admission.
[Nelson et al., *Specification and verification in the field: Applying formal methods to BPF just-in-time compilers in the Linux kernel*, OSDI 2020](https://www.usenix.org/conference/osdi20/presentation/nelson).

**Performance and limits.** Per-opcode verification takes 4–7,542 seconds
across six evaluated architectures (Figure 11); this is offline assurance cost.
Existing JITs are manually transcribed into Rosette, and DSL-to-C extraction
is unverified. The evaluated ports omit tail calls and some other features.
Machine models, assumptions and the solver remain trusted. This is neither a
whole Linux compiler proof nor a general function/type switching protocol.
[Jitterbug paper, §§4, 6–7, OSDI 2020](https://www.usenix.org/system/files/osdi20-nelson.pdf).

### Verification of verifier analyses: Agni

**Capability, safety and granularity.** Agni extracts verification
conditions from Linux verifier C and checks soundness of arithmetic/range
operators with SMT; it also synthesizes programs exposing unsoundness. The
verified units are abstract transfer/reduction operators, not entire programs
or the full verifier pipeline.
[Vishwanathan et al., *Verifying the Verifier: eBPF Range Analysis Verification*, CAV 2023](https://link.springer.com/chapter/10.1007/978-3-031-37709-9_12).

**Performance and limits.** About 90% of operators were checked with the
generic specification within about 100 minutes; difficult cases exceeded
2,000 minutes. This is offline assurance cost. The work excludes other verifier
analyses and excludes full-width multiplication because of SMT timeouts;
multiplication checks at 8 bits are not a 64-bit proof. Translation passes,
LLVM and the solver remain trusted.
[Agni paper, §§6–7, CAV 2023](https://link.springer.com/chapter/10.1007/978-3-031-37709-9_12).

### Proof-carrying verification: VEP

**Capability, safety and granularity.** VEP verifies annotated eBPF-C,
compiles it to annotated bytecode, and checks proofs with VEP-eBPF. This
separates source-level verification from lightweight bytecode proof checking.
The unit is an annotated extension program; safety depends on the proof
checker and its contracts, rather than admission by Linux's existing verifier.
[Wu et al., *VEP: A Two-stage Verification Toolchain for Full eBPF Programmability*, NSDI 2025](https://www.usenix.org/conference/nsdi25/presentation/wu-xiwei).

**Performance and limits.** The evaluation reports faster VEP-eBPF checking
than PREVAIL and 2–3 MB memory usage; Linux's verifier averages 0.94 ms on the
same benchmarks (§6.1). These measure verification, not execution throughput.
Annotation-guided verification and a separate checker do not establish
automatic compilation of all unmodified Linux, stock admission, or live
function/type migration. A proof accepted for a program is distinct from a
mechanized correctness proof of the checker implementation.
[VEP paper, NSDI 2025](https://www.usenix.org/system/files/nsdi25-wu-xiwei.pdf).

### Refinement-type verification: VeRefine

**Capability, safety and granularity.** VeRefine infers flow-sensitive
refinement types for eBPF bytecode. Its type-system soundness argument covers
region bounds and information-flow safety, including preventing pointer address
leakage. Certificates are intended for simpler checking in a trusted environment;
the implemented prototype performs inference and limited checking, with no
standalone certificate checker (§7).
[Hamza et al., *A Flow-Sensitive Refinement Type System for Verifying eBPF Programs*, OOPSLA 2025](https://jorgenavas.github.io/papers/types-ebpf-oopsla-2025.pdf).

**Performance and limits.** On the common 401 benchmarks, mean analysis
time is 0.06 s versus PREVAIL's 0.51 s; VeRefine produces ten false positives
against that baseline. The authors explicitly describe a simpler, restricted
analysis. These are bytecode-analysis results, not evidence of a mechanically
verified deployed checker, complete Linux verification, or safe live replacement.
[VeRefine paper, §7.1, OOPSLA 2025](https://jorgenavas.github.io/papers/types-ebpf-oopsla-2025.pdf).

### Proof-guided verifier refinement: BCF

**Capability, safety and granularity.** BCF augments Linux's verifier with
on-demand abstraction refinement: userspace SMT reasoning supplies proofs,
and an in-kernel checker validates them before refining abstract state. The
unit is a refinement condition within extension analysis. The existing verifier
and added checker remain trusted; this is an augmented verifier, rather than
unchanged stock admission or a mechanized proof of the entire verifier.
[Sun and Su, *Prove It to the Kernel: Precise Extension Analysis via Proof-Guided Abstraction Refinement*, SOSP 2025](https://haosun.info/assets/pdf/BCF.pdf).

**Performance and limits.** BCF admits 403 of 512 program objects curated
as safe but previously rejected. Mean proof size is 541 bytes and proof-check
time 48.5 µs, while total program analysis averages 9.0 s. Precision gains
are load-time results; rejection still occurs from imprecision, missing
instrumentation and verifier budgets. The evaluation does not demonstrate
whole-kernel compilation or live function/type switching.
[BCF paper, §6, SOSP 2025](https://haosun.info/assets/pdf/BCF.pdf).

### KFlex

**Capability, safety and granularity.** KFlex separates protection of
kernel-owned resources from extension-private resources: static verification
checks the kernel interface, while runtime mechanisms protect extension heaps
and bound execution. It supports extension-defined data structures and
offloading services. The unit is a kernel extension and its private memory,
not a statically verified legacy kernel function/type.
[Dwivedi et al., *Fast, Flexible, and Practical Kernel Extensions*, SOSP 2024](https://rs3lab.github.io/assets/papers/2024/dwivedi:kflex.pdf).

**Performance and limits.** Its Redis offload sustains 1.61–2.14× KeyDB
throughput for the three evaluated request mixes (§5.1). That compares an
offloaded service against userspace, not an unchanged kernel compiled two ways.
Runtime heap protection and termination enforcement are part of its safety
basis. It does not establish static object safety throughout Linux or automatic
live replacement of kernel data layouts.
[KFlex paper, §§3–5, SOSP 2024](https://rs3lab.github.io/assets/papers/2024/dwivedi:kflex.pdf).

### BPF ISA evolution and native-operation extensions

**Standard ISA.** RFC 9669 specifies BPF instructions, including signed
division/remainder and sign-extension operations, and registries for adding
instructions/conformance groups. Granularity is an instruction and its specified
semantics. Standardization enables interoperable implementations; it supplies
neither a proof of a particular verifier/JIT nor benchmarks or whole-kernel
compilation.
[Thaler, *BPF Instruction Set Architecture*, IETF RFC 9669, 2024](https://www.rfc-editor.org/rfc/rfc9669.html).

**Kops/EInsn.** Kops describes operations with a vanilla-BPF proof sequence
checked by the existing verifier and a native instruction emission. EInsn has
seven operations with Lean 4 equivalence proofs; the preprint reports up to
24% microbenchmark and 12% application speedups on x86-64/ARM64. Native emission
adds trusted code unless its implementation is justified. These instruction
substitutions do not prove a kernel-wide compiler, type migration or switching
protocol. The paper also explores whole-program native replacement with a
larger TCB; that is outside eBPFOS's single-instruction KOperation requirement.
[Zheng et al., *Kops: Safely Extending the eBPF Compilation Pipeline with Native Operations*, arXiv preprint, 2026; no conference venue asserted](https://arxiv.org/abs/2606.24213).

## Compartmentalizing existing kernels

### LXDs

**Capability, safety and granularity.** Lightweight Execution Domains
isolate existing drivers through protection domains, asynchronous invocation,
private copies of shared structures and generated interface glue. Driver/domain
boundaries contain faults; they do not prove that the driver itself is memory
safe or functionally correct.
[Narayanan et al., *LXDs: Towards Isolation of Kernel Subsystems*, USENIX ATC 2019](https://www.usenix.org/system/files/atc19-narayanan.pdf).

**Performance and limits.** The paper measures cross-core call/reply at
448–533 cycles on its same-die setup and uses batching/pipelining to amortize
communication. Its stated limitations include dedicated cores for isolated
driver threads and manually developed IDL. Tightly integrated core subsystems
are outside the evaluated scope; per-call synchronization and hardware
isolation differ from shared-memory static function/type verification.
[LXDs paper, §§1–5, USENIX ATC 2019](https://www.usenix.org/system/files/atc19-narayanan.pdf).

### LVDs

**Capability, safety and granularity.** Lightweight Virtualized Domains
combine a small VT-x hypervisor with VMFUNC/EPT switching and protected entry
and interrupt handling. They deprivilege native kernel code and constrain its
memory/privileged-instruction access. The unit is an isolated kernel domain,
evaluated on drivers, with hardware/runtime enforcement.
[Narayanan et al., *Lightweight Kernel Isolation with Virtualization and VM Functions*, VEE 2020](https://www.cs.ucr.edu/~trentj/papers/vee20.pdf).

**Performance and limits.** Table 1 reports 396 cycles for VMFUNC-based
call/reply; Table 3 measures 1,060 cycles for interrupt delivery inside an
isolated domain versus 607 in vanilla Linux. These are particular hardware
measurements. Hypervisor exits, domain crossings and synchronization remain;
LVDs neither statically prove native driver memory safety nor supply arbitrary
live function/type migration.
[LVDs paper, §5, VEE 2020](https://www.cs.ucr.edu/~trentj/papers/vee20.pdf).

### KSplit

**Capability, safety and granularity.** KSplit analyzes kernel/driver
source to discover shared fields and synchronization requirements, then
generates isolation interfaces. It applies analysis to 354 drivers and validates
isolation for 10. Ixgbe still needs 53 lines of manual interface changes and
19 lines changed in driver code. Safety depends on the isolation substrate
and correctly mediated interfaces, not proof of every driver's internal memory behavior.
[Huang et al., *KSplit: Automating Device Driver Isolation*, OSDI 2022](https://www.usenix.org/conference/osdi22/presentation/huang-yongzhe).

**Performance and limits.** Its isolated-ixgbe Memcached experiment reports
a 5.4–18.7% performance gap from native with 1–4 single-threaded server
processes. With 10, both saturate the 10 Gb/s link, but isolation uses more
CPU (§7, Figure 5).
Field-sensitive synchronization reduces transfer work; domain crossings remain
costs. Ambiguous pointers require manual intervention.
Its field analysis is a relevant precedent for discovering sharing, but driver
compartment construction does not establish per-function write authority,
automatic type-version migration or a universal switching ledger.
[KSplit paper, OSDI 2022](https://www.usenix.org/system/files/osdi22-huang-yongzhe.pdf).

### HAKC

**Capability, safety and granularity.** HAKC combines ARM pointer
authentication and memory tagging with compiler instrumentation and annotated
compartment policies. Compartments/cliques constrain code and data access;
runtime authentication enforces permissions. This is compartmentalization of
native code, not static memory-safety or termination verification.
[McKee et al., *Preventing Kernel Hacks with HAKCs*, NDSS 2022](https://www.ndss-symposium.org/wp-content/uploads/2022-26-paper.pdf).

**Performance and limits.** The paper's headline overhead range is
1.6–24%, with no significant change in its browsing experiment. **Performance
was estimated using instruction analogs on a Raspberry Pi 4, not measured with
real PAC/MTE enforcement**; functionality used emulation (§6.A). Policies,
instrumentation and the ARM mechanism remain requirements, and the evaluation
covers IPv6/nftables modules. No automatic arbitrary-type migration or
kernel-wide static safety theorem is demonstrated.
[HAKC paper, §§6–7, NDSS 2022](https://www.ndss-symposium.org/wp-content/uploads/2022-26-paper.pdf).

### Rust for Linux

**Capability, safety and granularity.** Rust support permits new kernel
code to use ownership, lifetimes and safe abstractions over kernel APIs.
Functions/types are language checking units. Soundness relies on correct
`unsafe` implementations and C interfaces; the guidelines require explicit
safety contracts and justification of unsafe operations.
[Linux Rust general information and coding guidelines, Linux 6.12, 2024](https://docs.kernel.org/6.12/rust/general-information.html);
[Rust coding guidelines, Linux 6.12, 2024](https://docs.kernel.org/6.12/rust/coding-guidelines.html).

**Performance and limits.** Rust compiles to native code; these documents
do not establish a universal performance improvement over C. Rust support is
incremental implementation support, not automatic translation of existing
Linux C. Language safety does not prove termination, correctness of all unsafe
code, or live migration/rebinding for any function or type.
[Rust for Linux documentation, Linux 6.12, 2024](https://docs.kernel.org/6.12/rust/general-information.html);
[Rust safety contracts, Linux 6.12, 2024](https://docs.kernel.org/6.12/rust/coding-guidelines.html).

## Specialization and runtime code generation

### Synthesis kernel

**Capability, safety and granularity.** Synthesis creates specialized
machine code at runtime, for example a read routine bound to an open file.
Its object-oriented interface and trusted kernel synthesizer combine operations
and eliminate generic dispatch. Protected pages and controlled jump-table
entries protect synthesized code. The specialization unit is an operation/object
instance; generated native code has no eBPF-style static admission proof.
[Pu, Massalin and Ioannidis, *The Synthesis Kernel*, Computing Systems 1(1), 1988](https://www.usenix.org/publications/compsystems/1988/win_pu.pdf).

**Performance and limits.** The prototype reports a specialized read
around 15 µs, compared with hundreds of microseconds for the compared HP-UX and
Masscomp RTU calls on similar historical hardware. These results demonstrate
runtime specialization, not current Linux performance. The kernel was built
for synthesis; the work does not automatically compile unmodified Linux or
prove concurrent replacement with shared-type migration and effect reversal.
[Synthesis paper, Computing Systems 1988](https://www.usenix.org/publications/compsystems/1988/win_pu.pdf).

### Tempo and partial evaluation of OS code

**Capability, safety and granularity.** Tempo specializes C using
binding-time, alias and side-effect analyses; it supports extracted modules and
template-based runtime specialization. Compile-time preparation reduces runtime
code-generation cost. Specialization depends on declared contexts and valid
invariants; it is not a memory-safety verifier.
[Consel et al., *Tempo: Specializing Systems Applications and Beyond*, ACM Computing Surveys 30(3es), 1998](https://imagine.enpc.fr/~marletr/LaBRI/papers/SOPE98-Consel-et-al-2.pdf).

**Performance and limits.** The production-OS toolkit reports improved
signal delivery, allocation and RPC. Its guards monitor specialization
assumptions, and Replugger replaces generic functions with specialized ones.
Thus runtime function specialization predates eBPFOS.
[Cowan et al., *A Toolkit for Specializing Production Operating System Code*, OGI technical report CSE-97-004, 1997](https://web.cecs.pdx.edu/~black/publications/97-004.pdf).

Tempo's Sun RPC specialization reports up to 1.5× speedup for the evaluated
test programs and up to 3.75× for marshaling microbenchmarks. These are
selected RPC paths, not whole-OS speedups.
[Muller et al., *Fast, Optimized Sun RPC Using Automatic Program Specialization*, ICDCS 1998](https://faculty.cc.gatech.edu/~calton/publications/dcs-98.pdf).

Specialization requires identifying invariants and integration points;
preserving an invariant through guards is different from static verification
and a general protocol for concurrent
layout changes, sleeping calls and reversible registrations.
[Cowan et al., *A Toolkit for Specializing Production Operating System Code*, OGI technical report CSE-97-004, 1997](https://web.cecs.pdx.edu/~black/publications/97-004.pdf).

### MirageOS unikernels

**Capability, safety and granularity.** Mirage compiles an OCaml
application and selected protocol/OS libraries into a single-purpose kernel
image. Type safety protects language-level code; the hypervisor provides
external isolation, and the paper explores immutable images. Specialization
is at build/image granularity, with the deployed image sealed against changes.
[Madhavapeddy et al., *Unikernels: Library Operating Systems for the Cloud*, ASPLOS 2013](https://anil.recoil.org/papers/2013-asplos-mirage).

**Performance and limits.** The prototype reports an order-of-magnitude
code-size reduction without significant performance penalty in its evaluation.
The unit is an appliance rather than a shared Linux kernel, and applications
use its library/language environment. It neither proves all runtime/foreign
code statically nor demonstrates in-place migration and replacement of any
function/type in an existing Linux system.
[Mirage paper, ASPLOS 2013](https://anil.recoil.org/papers/2013-asplos-mirage).

### Unikraft

**Capability, safety and granularity.** Unikraft composes selectable
micro-libraries for allocators, scheduling, networking and other primitives
into specialized application images. Granularity is a library/API and the
resulting image. Modularity and VM isolation support customization and external
containment; they do not statically establish internal C memory safety.
[Kuenzer et al., *Unikraft: Fast, Specialized Unikernels the Easy Way*, EuroSys 2021](https://arxiv.org/abs/2104.12721).

**Performance and limits.** The nginx/SQLite/Redis evaluation reports
1.7–2.7× performance over Linux guests, images around 1 MB, and under 10 MB RAM.
Reported total boot times are 3–40 ms; the approximately 1 ms figure excludes
VMM startup. These are chosen application configurations. Selecting/porting
libraries and building a new image differs from automatic compilation and
live function/type replacement in one shared Linux-compatible kernel.
[Unikraft paper, EuroSys 2021](https://orbi.uliege.be/bitstream/2268/259437/1/unikraft_eurosys2021.pdf).

### Drawbridge

**Capability, safety and granularity.** Drawbridge refactors a Windows 7
OS personality into a per-application library OS above a small host ABI. Host
isolation and the security monitor protect instances. Its unit is an
application/libOS instance, with serialization and migration across hosts;
neither application nor libOS code is universally statically verified.
[Porter et al., *Rethinking the Library OS from the Top Down*, ASPLOS 2011](https://www.microsoft.com/en-us/research/wp-content/uploads/2016/02/asplos2011-drawbridge.pdf).

**Performance and limits.** The prototype reports typical additional
working set of 16 MB and disk footprint of 64 MB, below a bundled full VM.
Independent OS personalities enable compatibility and evolution, but require
refactoring above the ABI. Whole-instance mobility is different from replacing
an arbitrary function/type while concurrent callers and shared kernel objects
remain live.
[Drawbridge paper, ASPLOS 2011](https://www.microsoft.com/en-us/research/publication/rethinking-the-library-os-from-the-top-down/).

### Graphene / Gramine

**Capability, safety and granularity.** Graphene runs unmodified
Linux applications through cooperating library OS instances; byte-stream RPC
implements shared POSIX state such as fork, signals and IPC. Host interfaces
enforce isolation between application groups. Gramine continues the project,
including SGX-based protection from an untrusted host. Granularity is an
application/process/libOS, not a kernel function/type.
[Tsai et al., *Cooperation and Security Isolation of Library OSes for Multi-Process Applications*, EuroSys 2014](https://oscarlab.github.io/papers/tsai14graphene.pdf);
[Graphene project rename/source, accessed 2026](https://github.com/gramineproject/graphene);
[Gramine SGX documentation, v1.8, 2024](https://gramine.readthedocs.io/en/v1.8/sgx-intro.html).

**Performance and limits.** With reference monitoring enabled, Graphene's
compilation benchmarks incur 5–30% execution-time overhead (Table 5).
Its `fork+exit` microbenchmark takes 490 µs versus native Linux's 67 µs
(Table 6); distributed state, serialization and monitoring introduce costs.
[Graphene paper, §6, EuroSys 2014](https://oscarlab.github.io/papers/tsai14graphene.pdf).

Gramine documents enclave-transition and IPC costs, and incomplete syscall support.
Compatibility with unmodified application binaries does not mean automatically
compiling the unmodified Linux kernel. Enclave isolation protects an instance
without proving its internal memory safety or arbitrary live kernel updates.
[Gramine performance documentation, v1.8, 2024](https://gramine.readthedocs.io/en/v1.8/performance.html);
[Gramine feature/compatibility documentation, v1.8, 2024](https://gramine.readthedocs.io/en/v1.8/devel/features.html).

### KASR

**Capability, safety and granularity.** KASR profiles kernel execution
and uses a trusted hypervisor to remove executable permissions from unused
code and activate code according to execution phase. It needs no kernel source.
The enforcement unit is a code page/phase, with runtime execution restriction;
retained code is not proven safe.
[Zhang et al., *KASR: A Reliable and Practical Approach to Attack Surface Reduction of Commodity OS Kernels*, RAID 2018](https://arxiv.org/abs/1802.07062).

**Performance and limits.** For its Xen 4.8.2/Linux 4.4.0-87 prototype,
the authors report 64% attack-surface reduction and under 1% overhead on
SPECINT, httperf and bonnie++. Those results depend on training and the
evaluated workloads. Restricting reachable code does not specialize retained
function semantics, prove memory safety, or migrate live types during updates.
[KASR paper, RAID 2018](https://arxiv.org/abs/1802.07062).

### FACE-CHANGE

**Capability, safety and granularity.** FACE-CHANGE constructs profiled,
application-specific minimized kernel views and switches the presented code
view dynamically using virtualization. It supports different applications on
the same running guest. Safety is restriction of code reachability, not a
static proof of the executable code; granularity is the application kernel view.
[Gu et al., *FACE-CHANGE: Application-Driven Dynamic Kernel View Switching in a Virtual Machine*, DSN 2014](https://www.cs.purdue.edu/homes/dxu/pubs/DSN14.pdf).

**Performance and limits.** UnixBench reports 5–7% system overhead;
context switching is the prominent cost. View profiles are prepared in advance
and unexpected execution must be handled. This is already dynamic,
application-specific kernel exposure, but switching views of existing code
does not implement new verified function bodies or migration between live
data-type versions.
[FACE-CHANGE paper, §7, DSN 2014](https://www.cs.purdue.edu/homes/dxu/pubs/DSN14.pdf).

### Kernel configuration tailoring

**Capability, safety and granularity.** Automated tailoring observes a
workload/hardware setup and derives a reduced Linux configuration using
compile-time variability. Its unit is a Kconfig feature and the code selected
by that configuration. Removing unused functionality reduces attack surface;
configuration constraints do not prove the remaining code's memory safety.
[Kurmus et al., *Attack Surface Metrics and Automated Compile-Time OS Kernel Tailoring*, NDSS 2013](https://www.ndss-symposium.org/ndss2013/ndss-2013-programme/attack-surface-metrics-and-automated-compile-time-os-kernel-tailoring/).

**Performance and limits.** HTTPERF reply rates for LAMP and BONNIE++ NFS
throughput remain comparable to the Ubuntu 12.04 distribution kernel
(Linux 3.2.0-26; §IV, Figures 7–8). The reported roughly 50–85% attack-surface
reductions are security metrics, not speedups or safety theorems.
Tailoring produces another build, with coverage limited
by the observed requirements and feature dependencies. It does not replace
arbitrary live functions/types or specialize code per application without
rebuilding the configured kernel.
[Kernel tailoring paper, §IV, NDSS 2013](https://www.ibr.cs.tu-bs.de/users/kurmus/papers/kurmus-ndss13.pdf).

### Demikernel

**Capability, safety and granularity.** Demikernel provides a datapath
library OS and uniform asynchronous API across heterogeneous kernel-bypass
devices, including DPDK and RDMA. It supplies userspace OS services for
microsecond-scale applications. Its unit is an application datapath/libOS;
the application and libOS share a process/thread and mutually trust each other.
Rust supplies memory safety for safe libOS code; unsafe C/C++ bindings remain
trusted. The control-path kernel or bypass device provides external
isolation; this is not complete static verification.
[Zhang et al., *The Demikernel Datapath OS Architecture for Microsecond-scale Datacenter Systems*, SOSP 2021](https://www.irenezhang.net/papers/demikernel-sosp21.pdf);
[Demikernel project source, accessed 2026](https://github.com/microsoft/demikernel).

**Performance and limits.** For 64-byte echo messages, the authors report
mean processing overhead of 250 ns per I/O for RDMA Catmint and 125 ns per
UDP packet / 200 ns per TCP packet for DPDK Catnip (§7.3).
These are libOS processing costs, excluding
network/device latency. Ported applications run across supported bypass
devices. This requires compatible devices and an API port and retains a
host environment. It is neither a whole Linux replacement
nor an automatic compiler or general live function/type update protocol.
[Demikernel paper, §§3.2, 5, 7.3, SOSP 2021](https://www.irenezhang.net/papers/demikernel-sosp21.pdf).

### Userspace eBPF runtimes: bpftime

**Capability, safety and granularity.** The published bpftime design
extends compiled applications using binary-rewritten entries. Its Extension
Interface Model specifies memory, function and computation capabilities;
eBPF-style verification enforces interface constraints and MPK-based isolation
protects the host. Units are extensions and declared application resources,
with manager-defined specifications.
[Zheng et al., *Extending Applications Safely and Efficiently*, OSDI 2025](https://www.usenix.org/conference/osdi25/presentation/zheng-yusheng).

**Performance and limits.** Its Nginx security/tracing extension experiment
reports 2% overhead relative to native Nginx; eliminating kernel uprobe
transitions helps observability workloads. The earlier 2023 preprint's reported
10× uprobe improvement is a different result/version. These systems extend
userspace applications, with runtime isolation and explicit contracts; they
do not turn the kernel itself into verified eBPF or supply general shared-type
migration and reversible kernel effects.
[bpftime paper, §6, OSDI 2025](https://www.usenix.org/system/files/osdi25-zheng-yusheng.pdf);
[Zheng et al., *bpftime: Userspace eBPF Runtime for Uprobe, Syscall and Kernel-User Interactions*, arXiv preprint, 2023](https://arxiv.org/abs/2311.07923).

## What none of them can do

The table states what **no individual surveyed system demonstrates as the
complete combination required by [`design.md`](../../design.md)**. It does not
claim that dynamic extensibility, function specialization, application-specific
kernel views or verified implementations are new individually. Citations
identify the closest demonstrated pieces and their scopes.

| eBPFOS requirement | Closest demonstrated pieces | Missing combination in the surveyed work |
|---|---|---|
| Automatically compile unmodified Linux, including entry, allocator, scheduler and verifier/JIT, entirely to verified eBPF except single-instruction KOperations (P1–P4, P8–P9) | [KSplit, OSDI 2022](https://www.usenix.org/conference/osdi22/presentation/huang-yongzhe) analyzes legacy C; [Jitterbug, OSDI 2020](https://www.usenix.org/system/files/osdi20-nelson.pdf) checks BPF-to-native translation models; [Kops, preprint 2026](https://arxiv.org/abs/2606.24213) relates selected native operations to BPF sequences. | Whole-kernel compilation, stock admission and preserved Linux semantics together; these scoped results do not establish this combination. |
| Functions and types as universal safety units, with source-derived field write authority; component grouping affects convenience/performance rather than safety | [SPIN, SOSP 1995](https://cseweb.ucsd.edu/~savage/papers/Sosp95.pdf) protects language interfaces; [KSplit, OSDI 2022](https://www.usenix.org/conference/osdi22/presentation/huang-yongzhe) discovers shared fields; [Rust for Linux, 2024](https://docs.kernel.org/6.12/rust/coding-guidelines.html) checks new safe code. | Automatic static authority for every original Linux function/type, independent of manually chosen isolation domains or rewritten source. |
| Static safety before execution throughout the kernel, with unchanged stock-verifier rules/budgets (P3, P7) | [PREVAIL, PLDI 2019](https://doi.org/10.1145/3314221.3314590) verifies BPF programs; [Agni, CAV 2023](https://link.springer.com/chapter/10.1007/978-3-031-37709-9_12) checks selected verifier analyses; [CertrBPF, CAV 2022](https://link.springer.com/chapter/10.1007/978-3-031-13188-2_15) verifies a defensive VM; [BCF, SOSP 2025](https://haosun.info/assets/pdf/BCF.pdf) checks refinement proofs. | Stock admission of all automatically compiled kernel code and its contexts. Alternative analysis, verifier augmentation and verified runtime checking establish narrower properties. |
| Replace any function while preserving whole-call versions, restarting sleeping calls, quiescing callers and rolling back (P5) | [SPIN, SOSP 1995](https://cseweb.ucsd.edu/~savage/papers/Sosp95.pdf) loads handlers; [Tempo/toolkit, report 1997](https://web.cecs.pdx.edu/~black/publications/97-004.pdf) replugs specialized functions; [sched_ext, Linux 2024](https://docs.kernel.org/6.12/scheduler/sched-ext.html) switches scheduling policy. | One automatic protocol covering arbitrary original kernel functions, in-flight execution/waits and replacement of the switching machinery itself. |
| Replace any type layout in a coordinated epoch, migrate live objects preserving abstract state, update all layout users and roll back (P5) | [Singularity, OSR 2007](https://pdos.csail.mit.edu/6.828/2008/readings/hunt07singularity.pdf) separates object spaces; [Drawbridge, ASPLOS 2011](https://www.microsoft.com/en-us/research/wp-content/uploads/2016/02/asplos2011-drawbridge.pdf) migrates instances. | Automatic live shared-kernel type migration with a single version per epoch and coordinated publication of every affected function. |
| Compile registrations and their inverses into an effect ledger that rebinds callbacks/timers/work/handlers and leaves no retired code references | [VINO, OSDI 1996](https://www.seltzer.com/assets/publications/Dealing-with-Disaster-Surviving-Misbehaving-Kernel-Extensions.htm) records paired accessor/undo calls; [struct_ops, Linux 2024](https://github.com/torvalds/linux/blob/v6.12/kernel/bpf/bpf_struct_ops.c) manages supported registrations. | Automatic, kernel-wide ownership and reversal of persistent effects integrated with function/type epochs; transaction-scoped undo does not establish version-lifetime tracking and rebinding after commit. |
| Publish and retire verified per-application implementation variants inside one live shared Linux-compatible kernel | [Synthesis, Computing Systems 1988](https://www.usenix.org/publications/compsystems/1988/win_pu.pdf) synthesizes operations; [FACE-CHANGE, DSN 2014](https://www.cs.purdue.edu/homes/dxu/pubs/DSN14.pdf) switches per-application code views; [Unikraft, EuroSys 2021](https://arxiv.org/abs/2104.12721) builds specialized images. | Specialization together with automatic whole-kernel static verification, arbitrary function/type switching and complete effect cleanup, rather than generated trusted code, restricted views or new images. |
| Establish near-native performance for that complete kernel and switching protocol (P6) | [LVDs, VEE 2020](https://www.cs.ucr.edu/~trentj/papers/vee20.pdf), [KFlex, SOSP 2024](https://rs3lab.github.io/assets/papers/2024/dwivedi:kflex.pdf) and [bpftime, OSDI 2025](https://www.usenix.org/system/files/osdi25-zheng-yusheng.pdf) quantify scoped costs/benefits. | Same-source native-versus-eBPF whole-kernel measurements with all required guarantees active; published domain/extension/application results cannot establish this target. |
