# Related-work positioning, 2026-10-28

RELWORK systematic search for the systems and formal papers. This is a literature
assessment of the **requested combination**, not evidence that eBPFOS implements
or proves it. The frozen design and its dated amendments remain authoritative.
The older reviews in this directory contain useful leads, but some stock-verifier
restrictions and progress numbers in them are historical.

The [work-level CSV](literature-2026-10-28.csv) records titles, authors, venues,
years, primary links, guarantees, mechanisms, limits, reading coverage, and a
comparison along every requested axis. The [formal section draft](../../formal/paper/related-work.md)
is a handoff to FORMAL, not a submitted paper.

## Method and reading labels

Search date: 2026-10-28; English-language web discovery, author publication pages,
conference proceedings, arXiv, kernel documentation and reference following.
The six requested areas and every named seed were included. Search results and
secondary pages locate sources; substantive comparisons use primary papers,
author-uploaded manuscripts or project documentation. Duplicate versions are
identified: POLUS's journal extension and KShot's journal extension have separate
rows; a workshop Rubah manuscript is not substituted for its OOPSLA paper.

This is a systematic, documented search, **not an exhaustive database census or
a completed full-text review of every result**. A retrieved PDF is not a read
paper. `partial; NOT read in full` means the identified primary sections were
read; `abstract/record only` is screening evidence and cannot support a detailed
absence claim. Full-paper reading and checking a published proof artifact are
different activities. Missing or inaccessible bodies remain explicit, even when
an abstract or indexed primary excerpt is available. No paper's reported
experiment was rerun, and this workstream ran no kernel experiment.

Final reading coverage: 99 entries, comprising 89 partial primary readings,
eight abstract/record screenings, one full paper (FM 2011 unloading), and one
full cited documentation page (Linux Livepatch overview). Thus 97 entries are
explicitly **not read in full**. The undated journal listing is a lead, and
separate conference/journal rows do not imply independent systems. Search
saturation does not close these reading or artifact-audit gaps.

Inclusion: a work contributes a mechanism, correctness condition, proof method or
close system relevant to live replacement, scoped versions, static admission,
state transfer or agent-driven evolution. Exclusion: unrelated meanings of
“kernel,” duplicate search listings, tutorials used in place of papers, and
unsubstantiated social-media claims. Rows use `not established` where the reading
does not establish a property; that is not a proof that the work lacks it.

The comparison asks about six requirements together: automatic components from
unchanged source; global/process/cgroup/object binding; concurrent direct access
to shared state; no added runtime mediation; link-time checks of the change
against its original contract; and a mechanized replacement-consistency result.
“Automatic” means different things in different papers: extracting a native
patch, generating a converter, and proving an unmodified function are distinct.
“No runtime mediation” excludes added access guards, version adapters and
per-call safety accounting; update-time coordination and source-native object
dispatch must be described separately.

## Closest prior work and novelty risks

| Prior work, with primary citation | What must be credited | Remaining comparison for eBPFOS |
|---|---|---|
| Neamtiu et al., [*Contextual Effects for Version-Consistent Dynamic Software Updating and Safe Concurrent Programming*, POPL 2008](https://www.cs.ucr.edu/~neamtiu/pubs/popl08neamtiu.pdf) | Transactions appearing to execute at one code version; contextual effect analysis. | Persistent scoped component configurations and concurrent direct-memory execution, rather than inventing operation-level version consistency. |
| Neamtiu and Hicks, [*Safe and Timely Dynamic Updates for Multi-threaded Programs*, PLDI 2009](https://www.cs.ucr.edu/~neamtiu/pubs/pldi09neamtiu.pdf) | Concurrent DSU, effect-based safe points and relaxed synchronization. | A static admission and retirement theorem with the requested scope/object rules. Do not describe DSU as universally single-threaded. |
| Hayden et al., [*Specifying and Verifying the Correctness of Dynamic Software Updates*, VSTTE 2012](https://www.cs.umd.edu/~mwh/papers/hayden12dsucorrect.html) | Verify an update by merging old/new code and state transfer under client specifications. | Concurrent scoped executions and generic sufficient admission conditions. Checking a change against the original is not independently new. |
| Chen et al., [*POLUS: A POwerful Live Updating System*, ICSE 2007](https://ipads.se.sjtu.edu.cn/_media/publications/chen-polus.pdf) | Old/new code and data coexist; bidirectional synchronization. | Eliminate added state-access mediation through justified static conditions. |
| Makris and Ryu, [*Dynamic and Adaptive Updates of Non-Quiescent Subsystems in Commodity Operating System Kernels*, EuroSys 2007](https://doi.org/10.1145/1272996.1273031) | Context-selected function editions, subsystem adaptation and updating the updater. | Automatic verified compilation and concurrency proof; the evaluated prototype's lack of SMP support matters. PDF host failed DNS; reading used indexed primary passages and the author record. |
| Baumann et al., [*Providing Dynamic Update in an Operating System*, USENIX ATC 2005](https://static.usenix.org/events/usenix05/tech/general/full_papers/baumann/baumann_html/index.html) | Object implementation selection, quiescence and state transfer in K42. | Deriving boundaries and obligations from legacy source rather than designing the OS around updateable objects. |
| Rommel et al., [*From Global to Local Quiescence: Wait-Free Code Patching of Multi-Threaded Processes*, OSDI 2020](https://www.usenix.org/system/files/osdi20-rommel.pdf) | Thread-specific code generations share writable physical pages; atomics remain usable. | Static compatibility proofs, object-bound implementations and supported state/layout evolution. WfPatch is a userspace updater implemented with a kernel service. |
| Kuo et al., [*MultiK: A Framework for Orchestrating Multiple Specialized Kernels*, arXiv preprint, 2019](https://arxiv.org/abs/1903.06889) | Per-application kernel text with explicitly shared kernel data. | General verified implementation evolution rather than pruning one implementation. A per-process shared-data kernel is not itself new. |
| Zhang et al., [*Fast and Scalable VMM Live Upgrade in Large Cloud Infrastructure*, ASPLOS 2019](https://www.cs.fsu.edu/~zwang/files/asplos19.pdf) | Orthus cohosts KVM versions and grafts VMs with device handover. | Generic component extraction/admission and a replacement proof. Orthus is not the unrelated multimodal model of that name. |
| [*Efficient Scheduler Live Update for Linux Kernel with Modularization*, ASPLOS 2023](https://doi.org/10.1145/3582016.3582054), and [Plugsched source](https://github.com/aliyun/plugsched) | Source-based scheduler extraction, state rebuild and native live replacement. | Statically verified compiled bodies and justified compatibility. Paper body not read; claims here are bounded by the primary abstract and README. |
| Shi, Zhang and Cui, [*A Programming Paradigm for Spatiotemporal Composability*, arXiv:2608.25512v1, 2026](https://arxiv.org/pdf/2608.25512v1) | Recovery, ordering, resolution coherence and isolation realms. | Preemptible threads with unmediated memory, operation boundaries and code lifetime, plus checked sufficient conditions. Adding scope names alone is insufficient. |

The extension comparison must include [Necula and Lee, *Safe Kernel Extensions
Without Run-Time Checking*, OSDI 1996](https://www.usenix.org/conference/osdi-96/safe-kernel-extensions-without-run-time-checking).
Static admission without execution-time safety checks is established. Conversely,
[Dwivedi et al., *Fast, Flexible, and Practical Kernel Extensions*, SOSP 2024](https://rs3lab.github.io/assets/papers/2024/dwivedi:kflex.pdf)
uses verifier-assisted runtime enforcement. Neither comparison licenses a claim
that all earlier kernel safety depends on runtime checks.

The second round adds a particularly important formal predecessor: Jacobs,
Smans and Piessens, [*Verification of Unloadable Modules*, FM 2011](https://people.cs.kuleuven.be/~bart.jacobs/fm2011.pdf).
Separation permissions protect function pointers and module globals when code
can disappear. The paper reports Coq soundness for its sequential core, and
separately verifies a multithreaded kernel-like server with VeriFast. The
15-page paper was read in full; its proof artifacts were not rerun. Do not
claim the first mechanized safe unloading, or present the concurrent example
as the scope of the core Coq theorem. Its permissions and module contracts do
not by themselves provide a scoped state-transfer and operation-trace theorem.

Other proof precedents further narrow the claim. [Buisson and Dagnat,
*ReCaml: Execution State as the Cornerstone of Reconfigurations*, ICFP 2010](https://hal.science/hal-00797558/document)
reports Coq type safety for continuation-based updates, with imperative shared
data and multithreading left for future work. [Cai, Shao and Vaynberg,
*Certified Self-Modifying Code*, PLDI 2007](https://flint.cs.yale.edu/flint/publications/smc.pdf)
certifies code treated as mutable memory with a Coq foundation. [Charlton,
Horsfall and Reus, *Formal Reasoning about Runtime Code Update*, HotSWUp / ICDE
Workshops 2011](https://users.sussex.ac.uk/~bernhard/PapersFolder/hotswup11.pdf)
uses nested Hoare triples to reason about behavioral specifications of stored
code. Reading of these works is partial, as recorded in the CSV; the latter
comparison uses indexed primary passages after the author host timed out.

Architecture-level reconfiguration is also mechanized. [Boyer, Gruber and
Pous, *Robust Reconfigurations of Component Assemblies*, ICSE 2013](https://lig-membres.imag.fr/boyer/html/Documents/research/publications-web/13-ICSE-ROBUST-RECONF.pdf)
proves consistency and failure-aware recovery of assemblies; [Buisson et al.,
*Safe reconfiguration of Coqcots and Pycots components*, JSS 122, 2016](https://hal.science/hal-01235602/document)
extracts proved scripts while leaving component behavior and actual swap
implementations outside that proof. Neither should be dismissed as mere type
safety. For general concurrent refinement, [Frumin, Krebbers and Birkedal,
*ReLoC: A Mechanised Relational Logic for Fine-Grained Concurrency*, LICS
2018](https://iris-project.org/pdfs/2018-lics-reloc-final.pdf) already supplies a
Coq/Iris foundation. A specialized replacement theorem must earn its value
through its concrete model, sufficient conditions and usable admission rules.

Three systems sharpen the extraction and mediation comparison. [Pu et al.,
*Optimistic Incremental Specialization: Streamlining a Commercial Operating
System*, SOSP 1995](https://www.cs.toronto.edu/~demke/2227/S.14/Papers/p314-pu.pdf)
already specializes per process/file, with guards and an entry/exit protocol.
The kernel is multiprocessor; restrictions concern one thread per process and
one thread in a specialized path. [Miano et al., *Domain Specific Run Time
Optimization for Software Data Planes*, ASPLOS 2022](https://sebymiano.github.io/publication/2022-morpheus/2022-morpheus_final.pdf)
already recompiles eBPF/DPDK programs using runtime information. [Miller et al.,
*Enoki: High Velocity Linux Kernel Scheduler Development*, EuroSys 2024](https://danyangzhuo.com/papers/EuroSys24-Enoki.pdf)
already supports safe-Rust scheduler replacement with explicit state handoff,
per-call read locking and a quiescent transition. These are partial readings;
none supports a claim that live specialization or safe scheduler updating
begins with eBPFOS.

The 2026 comparisons include [Zhang et al., *Virtualizing eBPF with Late-Binding*,
OSDI 2026](https://www.usenix.org/system/files/osdi26-zhang-jing.pdf), which uses
tenant attribution, dispatch and state overlays, and [Chen et al., *Xkernel:
Principled Performance Tunability of Operating System Kernels*, OSDI
2026](https://www.usenix.org/system/files/osdi26-chen-zhongjie.pdf), which tracks
safe transition spans for performance constants. Tenant-specific kernel views
and effect-aware concurrent switching are already close baselines; the
static-only admission and general replacement obligations remain distinct.

Round 3 adds two further limits on broad novelty claims. [Swift et al., *Live
Update for Device Drivers*, Wisconsin Technical Report 1634, 2008](https://research.cs.wisc.edu/techreports/2008/TR1634.pdf)
already updates supported unmodified Linux drivers using class-specific shadow
drivers, interface monitoring and state replay. [Watson et al., *Retcon: Live
Updates for Embedded Event-Driven Applications*, IPSN 2024](https://people.eecs.berkeley.edu/~prabal/pubs/papers/watson24retcon.pdf)
derives update conditions from unchanged event-driven applications. Retcon
generates runtime predicates and excludes multicore/multithreaded cases in its
discussion; neither work establishes the requested static-only concurrent
kernel combination. Both bodies were read in part.

The effect and workflow proof comparisons also matter. [Pratikakis et al.,
*Formalizing Soundness of Contextual Effects*, TPHOLs 2008](https://www.cs.ucr.edu/~neamtiu/pubs/tphols08pratikakis.pdf)
mechanizes contextual-effect soundness in Coq. This is a foundation used by
the earlier line of DSU reasoning, not evidence that every transactional
version-consistency result was mechanized there. [Sokolowski, Weisenburger and
Salvaneschi, *Change Is the Only Constant: Dynamic Updates for Workflows*,
ICSE 2022](https://programming-group.com/assets/pdf/papers/2022_Change-Is-the-Only-Constant-Dynamic-Updates-for-Workflows.pdf)
uses semantic-change classification to relax safe update timing for asynchronous
workflows. Its condition excludes currently active components, and identifying
semantics-preserving changes is conservatively approximated. Neither effect
analysis nor using equivalence to admit more updates is new in isolation.

Two current static-checking baselines are [Sun and Su, *Prove It to the Kernel:
Precise Extension Analysis via Proof-Guided Abstraction Refinement*, SOSP 2025](https://haosun.info/assets/pdf/BCF.pdf)
and [Wu et al., *VEP: A Two-stage Verification Toolchain for Full eBPF Programmability*,
NSDI 2025](https://www.usenix.org/system/files/nsdi25-wu-xiwei.pdf).
BCF refines analysis facts; VEP can check specified functional properties.
Neither fact alone establishes a live old/new-state relation. eBPFOS must report
its actual verifier rules and raised budgets, rather than reuse the older
reviews' “unchanged stock verifier” distinction.

The fifth round adds [Kuo et al., *Verified Programs Can Party: Optimizing Kernel
Extensions via Post-Verification Merging*, EuroSys 2022](https://people.cs.vt.edu/djwillia/papers/eurosys22-kfuse.pdf).
KFuse merges already verified BPF chains, preserves their handles, and gives
an induction argument for safety after its restricted transformations. The
fused program can exceed limits intended to bound verification cost. It does
not justify arbitrary cross-version shared-state changes, but prevents a broad
first-verified-composition claim. [Toman and Grossman, *Legato: An At-Most-Once
Analysis with Applications to Dynamic Configuration Updates*, ECOOP 2018](https://drops.dagstuhl.de/storage/00lipics/lipics-vol109-ecoop2018/LIPIcs.ECOOP.2018.24/LIPIcs.ECOOP.2018.24.pdf)
already statically checks that a computed value depends on one resource version.
That per-value condition is distinct from a joint fixed configuration for an
entire operation. Both readings are partial.

Another close baseline is [Heinloth, Wägemann and Schröder-Preikschat,
*Luci: Loader-based Dynamic Software Updates for Off-the-shelf Shared Objects*,
USENIX ATC 2023](https://www.usenix.org/system/files/atc23-heinloth.pdf).
LUCI uses existing position-independent-code indirection for unchanged binaries;
old and new versions can run concurrently on compatible shared data. Its
structural checks cannot reject every semantic incompatibility: §6 gives a
changed-lock-convention example. Escaped function pointers can also retain old
code. Thus “unchanged input, shared concurrent state and no added steady DSU
overhead” alone is already too broad a novelty claim. Reading covered the
introduction and these limitation sections, not the whole paper.

[Murarka and Bellur, *Correctness of Request Executions in Online Updates of
Concurrent Object Oriented Programs*, APSEC 2008](https://doi.org/10.1109/APSEC.2008.33)
is an additional request-correctness predecessor. The author-uploaded June 2008
report describes dependency analysis and coordinated update calls, and claims
termination under its model. Only indexed primary portions were read; the
publisher body was unavailable. Do not claim first request-correct concurrent
updating or infer a full audit of that result from this screening.

The eighth round substantially improves the recent-work coverage:

| Primary work | Guarantee/mechanism and the novelty risk | Reading limit |
|---|---|---|
| Dasu et al., [*Heimdall: Formally Verified Automated Migration of Legacy eBPF Programs to Rust*, arXiv v2, 2026](https://arxiv.org/html/2605.25411v2) | Agent-generated C-to-Rust eBPF translations checked against the originals using symbolic execution and Z3. First agent-produced eBPF with original/candidate checking is untenable. §7 records a 50,000-path cap, helper models, reservation-size limits and a coarse atomic-opcode-count check; this is not a concurrent-history equivalence theorem. | Partial: methodology and limitations; no artifact rerun. |
| Priya et al., [*BeePL: Correct-by-compilation kernel extensions*, arXiv v1, 2025](https://arxiv.org/html/2507.09883v1) | Verified type system and CompCert-based BPF compilation. Verified compilation of extensions is established; unchanged Linux extraction and live-state compatibility remain different obligations. Helpers are trusted and detailed scope/liveness analyses are future work. | Partial; preprint version metadata retained. |
| Zheng et al., [*Kops: Safely Extending the eBPF Compilation Pipeline with Native Operations*, arXiv v1, 2026](https://arxiv.org/html/2606.24213v1) | Lower native operations to verifier-checked proof sequences, then emit native instructions. Generic region checks occur at load time; native/proof-sequence equivalence is a separate obligation, with Lean proofs for selected EInsn idioms. The native-operation interface itself is prior work. | Partial: pipeline, trust boundary and idiom proof scope. |
| Hamza et al., [*A Flow-Sensitive Refinement Type System for Verifying eBPF Programs*, OOPSLA 2025](https://jorgenavas.github.io/papers/types-ebpf-oopsla-2025.pdf) | VeRefine infers certificates and reduces trusted checking; refinement types establish program safety rather than arbitrary old/new live behavior. | Partial: introduction and soundness scope. |
| Yuan et al., [*Formalizing the Linux eBPF Core ISA: A Mechanized Operational Semantics and Its Real-World Applications*, OOPSLA 2026](https://2026.splashcon.org/details/oopsla-2026/75/Formalizing-the-Linux-eBPF-Core-ISA-A-Mechanized-Operational-Semantics-and-Its-Real-) | Rocq semantics for sequential instructions and bit-domain soundness are prior. They do not automatically discharge the Linux weak-memory or live-replacement implementation relation. | Abstract/record plus artifact README only; paper body not read. |
| Kaashoek and Zeldovich, [*Extending concurrent separation logic to the hardware level to verify the xv6 OS kernel on RISC-V with AI agents*, arXiv v3, 2026](https://arxiv.org/abs/2609.04043) | Reports agent-assisted concurrent kernel verification through MachCSL/Iris and machine semantics. Do not claim first agent-assisted mechanized OS correctness. | Abstract/record only; reported proof scope and artifacts not audited. |

The kernel-view comparison also includes [Chick et al., *Shadow Kernels: A
General Mechanism For Kernel Specialization*, APSys 2015](https://www.cl.cam.ac.uk/~lc525/files/shadow-kernels-apsys15.pdf):
multiple text sections share booted-kernel data and are selected per process or
syscall. [Abubakar et al., *SHARD: Fine-Grained Kernel Specialization with
Context-Aware Hardening*, USENIX Security 2021](https://www.usenix.org/system/files/sec21-abubakar.pdf)
adds fine-grained view enforcement and context-dependent hardening. Shared
memory kernel specialization is not limited to debloating in MultiK.

Finally, [Zhang, Ogata and Futatsugi, *Formalization and Verification of Behavioral
Correctness of Dynamic Software Updates*, ENTCS 294 / VSSE 2013](https://dspace02.jaist.ac.jp/dspace/bitstream/10119/12218/1/19812.pdf)
uses algebraic specifications and proof/checking tools for behavioral update
properties. [Baresi et al., *Efficient Dynamic Updates of Distributed Components
Through Version Consistency*, IEEE TSE 43(4), 2017](https://re.public.polimi.it/retrieve/e0c31c11-2763-4599-e053-1705fe0aef77/11311-1031379_Baresi.pdf)
models coherent transaction versions with dependency coordination and graph
model checking. These are additional precedents for behavioral and joint
component consistency. Reading is partial, not a complete proof audit. The
algebraic paper's PDF was later recovered and its update models and
CafeOBJ/Maude method inspected; the distributed paper remained an indexed
primary reading after direct body access failed.

The ninth round also adds [Giuffrida, Iorgulescu and Tanenbaum, *Mutable
Checkpoint-Restart: Automating Live Update for Generic Server Programs*,
Middleware 2014](https://download.vusec.net/papers/middleware-2014.pdf), and its
journal extension [Giuffrida et al., *Automating Live Update for Generic Server
Programs*, IEEE TSE 43(3), 2017](https://ieeexplore.ieee.org/document/7497481/).
MCR reuses startup paths and hybrid tracing to reconstruct threads and state
after a coordinated quiescent checkpoint. This strengthens automatic state
transfer coverage beyond purpose-built OS services. The conference introduction
and workflow were read in part; only the journal abstract was read. Neither
reading establishes the requested concurrent scoped replacement proof.

## Corrections needed when positioning the formal result

The final paragraph of `design/consistency.md` is a list of leads, not a reliable
characterization of the whole literature. Its “one active version” shorthand
does not cover POLUS, STUMP, livepatch's transition or WfPatch. The frozen design
is not edited by this review.

Cordis v1 §4.4 already explains fixed realms by pairing keys with realm names;
it also discusses asynchronous execution. Say that its base rules apply atomic
context maps, rather than that it has no interleaving or no spatial scopes.
Its Definition 44 includes operation outcomes, and its recovery theorem compares
reified tables up to the declared equivalence. These are substantial premises
to preserve, not missing features to claim. [Shi et al., *A Programming Paradigm
for Spatiotemporal Composability*, arXiv preprint, 2026, §§3.4, 4.3–4.4, 6.1](https://arxiv.org/pdf/2608.25512v1).

For FORMAL, the useful target is a theorem about fine-grained shared-memory
executions with independently bound configurations and safe code retirement.
It must not follow merely because the reference behavior was assumed as a step
premise. At the second-round inspection, the [Lean README](../../formal/README.md)
reports completed core finite/infinite soundness, write confinement, bijective
layout relocation, conditional recovery, ordering and scoped-resolution proofs
(FORMAL commits `b0c0888533` and `2d18321adf`). This supersedes the first-round
snapshot in which these were open. This workstream inspected the stated theorem
scope; it did not rerun Lean. The model is sequentially consistent, with fixed
object bindings for their modeled lifetime. Layout transport covers a bijection
at a quiescent epoch, rather than arbitrary field addition/deletion or a Linux
migrator. Recovery depends on valid inverses and independence. Implementation
refinement, weak memory and general progress remain separate obligations.

FORMAL has since checked per-scope trace refinement and private-memory
non-interference, local two-version representation obligations, incremental
admission, finite/infinite composition, same-table staged switch histories,
conditional retained rollback availability, and mixed-trust results. Their
names and scope are in the [formal development](../../formal/README.md).
The eBPFOS scalar-leaf instance now adds a checked instruction/source bridge
from LLVM/ELF data, explicit termination and a scoped-entry simulation. Its
native kernel/JIT, extraction and cold lifecycle contracts remain explicit;
it does not establish a bridge for arbitrary kernel bodies. The additional
plugin and storage/message instances retain their native implementation
boundaries.
The object extension now checks creation, ownership-reference transfer,
descriptor survival, statically matched method/layout identities and final
draining, coupled to the dependency registry. Factory return restores only its
touched entries; required object entries born after capture remain runnable
without old checkpoint values (Replacement.Objects.factory_return).
The in-process instance supplies a concrete two-layout return witness and
scoped contracts. The distributed instance additionally proves exact
node/version/response trace refinement for finite and infinite request
histories (Replacement.Rolling.Versioned.versioned_trace_equivalence and
infinite_versioned_consistency). These additions do not prove native
allocation, C field initialization, general compilation or Linux weak memory.
The joined evolution development now removes the earlier separation between
code-family admission, object lifetime and staged switches.
Replacement.Evolution.composition and infinite_composition use one running
binding store and preserve typed ownership, currently admitted representations,
fixed-operation histories and atomic switch histories with explicit object
lifecycle interference. New providers establish their invariant on current
data; unproposed code needs no initial invariant. Captured checkpoint ownership
also derives an actual prepared return after these mixed histories
(Replacement.Evolution.return_after_evolution). The plugin supplies a concrete
live-call admission/read/retention prefix; the scalar family supplies its
admission obligations from actual LLVM/ELF proof data. Native extraction,
boundary, ownership and compiler/JIT contracts remain explicit.
Binding isolation is not heap isolation; exactness of an eligible inverse does
not establish eventual eligibility. Controller bounds count scheduled work
after boundaries, not arbitrary scheduler or source waits. The development's
independence-not-transitive counterexample rules out inferring all-version
coexistence from adjacent-version checks. A new admission supplies its invariant
on current data and obligations against each version it will run beside;
old proofs are reused. Neither arbitrary future invariants nor a transitivity
principle is assumed.

The following are our proof obligations, not claims about defects in the cited
papers:

1. Specify observations: returns, memory reads, binding identities, completed
   effects, and treatment of silent update steps. Trace inclusion and trace
   equivalence are different. Keep operation configurations fixed without
   silently serializing ordinary operations.
2. Explain scope precedence. A transferred object retains its implementation;
   a task's new view does not change the object's layout. Multi-object calls,
   callbacks and default interrupt contexts need a consistent resolution rule.
3. Require independence of observations and enabledness, not just equal final
   bytes. Two increments can commute as state transformations while returning
   different old values. Locks, aliases and intermediate invariants matter.
4. Make state transfer a simulation/refinement obligation preserving abstract
   state and allowed future steps. Matching field offsets or retaining field
   values does not establish that relation.
5. Separate binding rollback from undoing already visible data/I/O. Preserve
   accepted work during draining and abort. Reverting code after commit is a
   new state-preserving update, not restoration of an old snapshot.
6. Include every retained code reference: suspended frames, callback producers,
   object operations and escaped pointers. Safety does not imply eventual
   quiescence. State fairness/progress assumptions separately.
7. State the memory model. The current Lean development models sequentially
   consistent interleavings, which does not itself establish Linux weak-memory,
   LLVM transformation, eBPF verifier or JIT correctness.

These obligations distinguish the intended consistency condition from
[Herlihy and Wing, *Linearizability: A Correctness Condition for Concurrent
Objects*, TOPLAS 1990](https://www.cs.cmu.edu/~wing/publications/HerlihyWing90.pdf):
one configuration per operation does not make its memory effects atomic.
They also build on established interference reasoning in
[Jones, *Tentative Steps Toward a Development Method for Interfering Programs*,
TOPLAS 1983](https://ilyasergey.net/CS6213/_static/05-owicki/rg.pdf).

## Claims that are safe to use

**Literature finding:** “In the reviewed primary sources, we did not identify a
single work establishing the entire combination of automatic unchanged-source
components, persistent scoped versions over shared concurrent memory, no added
runtime mediation, static change-compatibility checks, and mechanized
replacement consistency.” This is a bounded finding with the CSV's reading
limits, not a universal first claim or evidence of feasibility.

**Systems aim:** “We investigate whether one compilation and linking discipline
can combine these properties for legacy Linux.” Extraction, per-process kernels,
state migration, static extension safety and hot update each have strong prior
art, identified above. Say which parts actually work and count remaining native
exceptions; literature positioning cannot upgrade staged results.

**Formal aim:** “We study scoped live replacement with explicit operation
boundaries, direct shared-memory steps and code lifetime, and seek sufficient
static conditions for configuration-consistent traces.” Describe the proved
model with its exact assumptions and separate it from implementation results.
Do not claim the first mechanized DSU, safe unloading, concurrent refinement or
failure-aware reconfiguration proof. Credit POPL 2008 for version-consistent
transactions and VSTTE 2012 for old/new update validation. The stronger result
to substantiate is the joint treatment of scoped bindings, direct interleaved
memory steps, operation configurations, code lifetime and conditional recovery.

**Agent work:** Agent-authored evolution is motivation, not a soundness argument.
[Zhang et al., *OSFoundry: Building and Evolving Operating Systems with
Specification-Guided Agents*, arXiv preprint, 2026](https://arxiv.org/abs/2609.25018)
and [Kharlamova et al., *LLM-Driven Kernel Evolution: Automating Driver Updates
in Linux*, arXiv preprint, 2025](https://arxiv.org/abs/2511.18924)
already automate OS evolution and driver maintenance. Their empirical validation
does not establish the proposed live-replacement property. The formal result
should be independent of whether a human, compiler or agent supplies a version.

Also credit [Liu et al., *Sharpen the Spec, Cut the Code: A Case for Generative
File System with SYSSPEC*, FAST 2026](https://www.usenix.org/system/files/fast26-liu-qingyuan.pdf).
It generates and evolves concurrent SpecFS through structured specifications
and specification patches. Section 4.1 explicitly substitutes LLM adherence for
a theorem prover; its results include regression validation. This is strong
prior art for agent-driven OS-component evolution, without establishing a
mechanized live-switch theorem. The author's [publication list](https://codingyuanliu.github.io/homepage/)
also names *Generative File Systems: Specification-Driven Synthesis and Evolution
via LLMs* in Transactions on Storage. That journal body and publication year
were not established: its separate catalog row is a lead, not an additional
guarantee inferred from the FAST paper.

## A bigger contribution: a contract for the running system

The stronger contribution supported by this work is a joint contract for a
running system with shared resources, several scoped versions and live returns.
Local old/new checks are the proof method, rather than the object of the theory.
The mechanism is meaningful only when these parts fit together: a declared
observation model; fixed operation configurations; private-memory separation;
mutual representation preservation and compatible effects; state-preserving
return with retained code and live object layouts; and explicit contracts for
unverified surroundings.
The [paper](../../formal/paper/main.tex) states this contract through checked
Lean declarations, including its sequentially consistent memory model.

This framing must credit transactional version consistency, contextual effects,
rely--guarantee, separation-based unloading, concurrent refinement and Cordis's
realm/recovery foundation. It is not a claim to invent any of those parts.
The general resource result also permits storage and messages: the rolling
instance preserves the old reader's contract and request version through
node-local changes, with exact version-labelled live/reference traces, without
implying consensus or partition-tolerant liveness.
The in-process instance is distinct and retains direct shared-memory access.
The combined theorem permits the admitted family to grow during the same
object and switch history, rather than proving each mechanism for disconnected
state. Its atomic reference permits object-only lifecycle publication;
process/global factory changes still use commit. Retained return derives saved
code residency from cold ownership while preserving the current population.
The joined controller development also bounds scheduled work of one episode
and constructs fresh invocation, private preparation, inverse publication and
response with required entries runnable throughout. A complete private abort
needs no publication boundary. These are model-transition bounds, not native
instruction, syscall, network delivery or wall-clock bounds; source waits and
scheduler stutters remain excluded. The plugin supplies a checked forward
factory episode, post-capture object birth and complete return preserving both
layouts. The scalar instance specializes complete return with its body
certificates; neither closes the stated native/compiler interfaces.
The mixed-trust extension now distinguishes the writer's directed preservation
proof from a two-body effect comparison. Local proof evidence is composed
through admission and promotion in the same evolving history. Promotion drops
only newly discharged assumptions; an effect pair with a native peer still
needs its contract. Retained return restores saved bindings while keeping
current proof tiers, the admitted family and current data. This makes the
proof dependencies explicit within the joint contract; it does not replace
rely--guarantee or infer native behavior from another body's verifier result.
The scalar/native body instance proves the checked scalar obligations from
the existing LLVM/ELF exports. The plugin witness keeps its promoted old method
through upgrade, a new-layout birth and complete return. Neither supplies a
compiler or allocator bridge for native peers, and the distributed instance
retains its separate storage/message contracts and delivery assumptions.
The retained-field transfer extension now uses one physical heap in that same
evolving history. It derives actual model heap effects before proving direct
relocation, preserves finite/infinite joined guarantees, and constructs physical
realizations of accepted continuations after transfer. Complete return restores
the captured representation and saved bindings using current retained data,
while objects and proof tiers survive. The native shared-memory illustration
exercises current-value conversion back to old offsets after readers drain.
These results have the stated scalar-cell/global-quiescence scope; they neither
originate state transfer nor prove arbitrary pointer rewriting, allocator/alias
correspondence or generated migration code. The comparison must keep the
existing transfer and concurrent-refinement foundations visible, including K42.
The controller development also separates bounded scheduled work from response
liveness. Under explicit weak fairness it proves an actual success-or-abort
response in the same evolving stream; bounded productive-turn gaps give a
total-model-transition bound. A ghost observation permits later identifier
reuse without forgetting the first episode. An admissible starving run shows
why static safety alone cannot ensure response. The native blocking-operation
illustration exercises private abort before the operation is released, but
proves no Linux/POSIX scheduling bound. Productive-step refinement and source
termination remain separate from the forward safety bridge. Fairness and finite
descent are foundations used here, not priority claims or inferred distributed
delivery guarantees; no new literature search was performed.
The response observation is now derived from ordinary machine/event streams.
`Response.actual_partition`, `observe_equivalence` and `observation_unique`
prove classification, exact lifting/erasure and uniqueness rather than assume
a hand-annotated execution. `trace_fair_running_system` retains the joined
infinite guarantees; `invocation_fair_response` and
`invocation_bounded_response` restart observation after each actual invocation.
Reused identifiers are distinguished by trace positions, and each suffix
retains its own productive scheduling premise. The shared-memory
`Plugin.Progress.reused_invocation_responds` completes the second episode
strictly after its invocation, so an earlier response cannot satisfy it.
This removes a proof-interface restriction, not native termination or network
assumptions. It adds no runtime flag, discriminator or priority claim, and uses
the supplied RELWORK readings without a further literature search.
The conditional implementation endpoint additionally covers finite private
steps that leave the abstract request unchanged. `HiddenProgress` proves
weighted descent; `EvolutionTrust.PrivateProgress` states the implementation's
bounded private work, stability and productive decrease. `fair_endpoint` and
`bounded_endpoint` transport response under implementation scheduling without
assuming abstract productive scheduling. Mixed-trust safety and accumulated
checked evidence survive on the same stream. The plugin controller model
discharges this interface and promotes a method during a pending request;
its safety predicate is a model invariant, not extracted native C memory safety.
The scalar/native eBPFOS specialization still requires native execution and
progress certificates. This is a stronger conditional interface, not a claim
to originate weighted descent or refinement, and it proves no network delivery
or Linux timing bound. All supplied RELWORK reading limits remain unchanged.
The in-flight-message extension makes a second lifetime explicit: an old
producer may stop while its format remains in queued state. `Channels` proves
local admission and exact finite decoder/logical-value trace equivalence,
with infinite reference refinement. `delivery_after_history` lets a held old
reader consume current messages without restoring an old queue. The checked
neighbor counterexample passes pairs 1/2 and 2/3 and every active producer,
but reader 3 misinterprets a stopped producer's old message. Thus the local
criterion ranges over retained formats as well as live code. `Rolling.Queued`
joins this contract with request-version consistency and acknowledged storage;
return preserves the current messages and stored keys. The new native shared-
record/TCP example queues data before consumer deployment in both directions
and reproduces the incompatible decoder arithmetic, but supplies no general
native queue/serializer or network progress proof. This extends the checked
resource contract using compatibility and lifetime foundations; it is not a
priority claim about message-format retention. All eleven supplied rounds and
their partial-reading limits remain unchanged, with no further search.
The finite-width extension now proves little-endian four-byte load/store and
retained-key interpretation for every 32-bit key/private word, with nonwrapping
original argument addresses. The shared effects exporter accepts a restricted
whole LLVM field-reader definition and emits its complete ELF instruction
fields. `FieldReader.source_refinement` handles environment writes between
load and return by retaining the value actually loaded; `FieldRecords`
connects generated code to the byte decoder contract. A checked private-field
reader is still not a public-key decoder, distinguishing correct translation
and memory safety from logical compatibility. Real verified/JIT calls in KVM
match native compilation of the same original C bodies, including retained
reads during private-word updates. These finite experiments do not prove the
JIT or native C semantics; arbitrary producers/serializers, frontend/extraction,
caller ownership and whole-system foreign observations remain interfaces.
This closes a restricted byte/reader gap, not general compiler correctness or
the full automatic arbitrary-change checker. It adds no runtime access guard,
priority claim or search round; RELWORK's supplied reading limits are intact.
The original-store extension now derives byte-resource own/peer certificates
and retained-invariant composition from separated four-byte write footprints.
Commutation preserves both command observations and complete final bytes;
different same-field writes fail the condition. `FieldWriter` proves complete
store/void-return traces and original all-byte write authority, keeping later
foreign writes current at return. The existing whole LLVM/ELF exporter now
certifies original store functions as well as readers. `FieldStores.construct_record`
constructs the explicit record through two complete primitive executions,
and `private_store` joins actual code with retained-read preservation. Native
and verified/JIT examples interleave original private-field stores with retained
readers and compare both updated fields against native source bodies. These
are restricted execution/representation results, not an arbitrary enclosing
encoder, queue publication, frontend, ownership or JIT proof. Retained-value
composition also does not admit conflicting writers as fully independent.
This uses the supplied interference and validation foundations without adding
a priority claim or search; all eleven rounds and partial-reading limits stay
unchanged.
The core running machine now has a proved byte-word realization.
`WordMemory.direct_memory` derives source-cell updates and results from actual
four-byte effects, with an essential static source-width premise.
`WordRunning.byte_trace_equivalence` and `infinite_byte_consistency` construct
fixed-configuration executions on the same byte states and full observations;
no shadow logical heap or effect serialization is introduced. The scope and
local-pair/mixed-trust results lift their original evidence, and actual cold
return preserves every current byte while restoring touched bindings. Exported
field primitives construct the corresponding byte-system actions; the tenant
instance protects every private byte, and the rolling payload interpretation
preserves exact queued-word decoding. This narrows the representation bridge,
not general native execution or compiler correctness. Core byte-word realization
is distinct from the joined logical object/layout results: arbitrary packed
or overlapping objects, allocation/lifetime, native operation footprints,
weak memory, frontend/extraction and JIT correspondence retain their explicit
interfaces. No runtime guard, priority claim or search round is added; the
supplied interference/refinement foundations and reading limits are unchanged.
The joined object/request/admission/trust machine now also runs on one byte
heap through stopped representation epochs. Exact word/byte packing derives
its whole transition and original observations. `EvolvingBytes.realize_history`
and `migration_future` preserve enabled logical continuations after transfer;
`complete_return` constructs the full retained-format/binding episode with
required entries runnable, current objects/references and proof tiers intact,
and current retained words preserved. The count includes a model epoch, not
a constant-time native migration. The promoted two-layout host has a concrete
byte witness, and actual old/new-offset field certificates support original
read/write execution after transfer. A native/JIT finite-payload experiment
checks changed current fields on return to retained old code. Cold C copies,
native allocation/population traversal, pointers, per-format compiled artifacts,
a general migration compiler, weak memory, extraction and JIT correspondence
remain interfaces. This narrows representation work using existing transfer,
refinement and interference foundations; it adds no priority claim, search or
reading-coverage claim. All eleven supplied rounds retain their reading limits.
The finite-copy refinement now implements one explicit stopped traversal
case: `FiniteTransfer.written/byte_frame/commute` establish exact fields,
frames and disjoint-plan order independence; `terminates` counts actual
modeled stores, and `epoch` derives the joined transfer from static plan and
correct uncovered-storage facts. Forward/return population plans cover every
record for arbitrary finite counts, with three/two word stores per record.
`future/available_future` preserve enabled continuations and required code;
`round_trip/return_ignores_added` distinguish exact unchanged return from
current-data return independent of added fields. The concrete host arena
discharges its address inverse, finite support, defaults and target facts;
the eBPFOS instance derives one exact plan store from original certified code.
The distributed interpretation concerns local payload conversion and retains
its separate storage/message obligations. Native cold-loop population runs
are finite illustrations, not proofs of C-loop extraction or allocation.
This narrows the algorithm boundary using existing transfer and separation
foundations; native population discovery, pointer graphs, general compiler
extraction, weak memory and JIT correspondence remain interfaces. There is no
new search, priority claim or expanded reading coverage; all eleven rounds
and their partial-reading limits remain unchanged.
The same-heap extension removes the finite executor's physical source
snapshot. `InPlace.refines/snapshot` derive exact saved-value specification
agreement from a static earlier-write/later-read condition, while checked
wrong-order witnesses show retained value loss without it. Arbitrary finite
record growth and compaction have proved ordering, all-field effects, ambient
byte frames, bounds and store counts. Compaction alone leaves spare capacity
current; the stronger return explicitly clears it and states the initial
zero-tail condition for exact byte return. Added-field independence requires
retained inputs and the ambient frame to agree. Concrete host growth/return
epochs discharge the plan and actual current-storage obligations, while the
eBPFOS fragment derives a current-heap step from original certified stores.
The rolling instance remains local batch conversion beside separate remote
resource contracts. Native same-array tests are illustrations, not universal
C-loop, allocation or pointer proofs. This uses existing transfer, refinement
and separation foundations without a priority claim for overlap-safe copying.
Native population discovery, pointer graphs, compiler/JIT extraction and weak
memory remain interfaces; all eleven search rounds and partial-reading limits
stay unchanged.
Its typed lifetime model connects method selection to a surviving object's
layout, while ordinary reference ownership permits transfer and final draining.
Returning the factory preserves objects created since capture. This is part of
the joint running-system contract, not a claim to originate permission-based
unloading or object-bound updating. Those foundations must still be credited.

Three boundaries prevent overclaiming. First, the local obligations are
semantic proofs or explicit trust assumptions. Their existence does not show
an automatic checker for arbitrary changed kernel code. Second, the guarantee
is trace preservation in the model; neither a verifier load nor bounded
symbolic/differential comparison supplies a universal compiler/source bridge.
Third, progress and return require scheduled controller work, reachable
boundaries, released dependency leases and retained old code. Reclaimed code
and irreversible I/O cannot silently be undone.

The scalar eBPFOS fragment now exports actual LLVM/ELF proof data, checks body
refinement and local contracts, and demonstrates scoped versions and retained
return in the kernel under KVM. A separate generated operations-table run tests
object retention through factory return, duplicated references, controller
handle release and final draining. The native host additionally exercises
different live layouts; these executions do not substitute for the allocator,
source/JIT or ownership-extraction contracts.
The scalar fragment uses the existing native-callable global
subprogram ABI; verifier load alone is not its source proof. Extending this to
arbitrary kernel changes and discharging the remaining native/extraction/JIT
interfaces remains implementation work, not an external blocker or a consequence
of the literature search. The current paper can claim the checked theory and
that restricted instance, with precisely stated remaining gaps. It cannot claim the completed Linux
system or a universal priority result. RELWORK's eleven rounds and stated
partial-reading limits are preserved below; no new search was performed here.

## Search rounds

Round 1: broad discovery and seed screening; 54 rows. Representative query
families were “dynamic software updating Ginseng Kitsune Rubah Proteus UpStare
POLUS Mvedsua,” “version consistency POPL 2008,” “Hayden Specifying and Verifying
2012,” each named kernel updater, “MultiK multiple kernel per application,”
“mechanized dynamic software updating Coq,” “Cordis spatiotemporal,” and
“2025 2026 agent driven operating system kernel evolution self modifying.”
Separate-name searches resolved Orthus and the two Rubah publications.

Round 2: citation following and proof-focused searches added 22 works, bringing
the catalog to 76. Leads included mechanized DSU, unloadable modules, stored
code, component recovery, concurrent refinement, object versions, specialization
and current tenant/tuning systems. The FM 2011 unloading paper was read in full;
the other additions have explicit partial-reading labels. This round changes
the novelty assessment and is not an empty round.

Round 3: adversarial searches for concurrent mechanized DSU, unchanged kernel
code, per-object/process versions and 2025–2026 evolution added five rows,
bringing the catalog to 81. Four strengthen comparisons (contextual-effect
mechanization, Retcon, shadow-driver updating and Essential Safety); the fifth
screens the 2026-10-24 AaOS preprint at abstract level. A ring-0 metaphor is not
evidence of host-kernel updating. This is another nonempty round. The
[query log](../evaluation/related-work/search-rounds-2026-10-28.csv) records representative early searches
and exact later queries; it is not a complete browser transcript.

Round 4: searches for the conjunctions of static admission, direct concurrent
memory, scoped versions and agent evolution added the FAST 2026 SYSSPEC paper
and its unresolved journal listing, for 83 rows. This round is not empty.
Other hits were known LUO/unloading work, secondary Cordis summaries, boot-menu
multiversion packages, GPU computational kernels, or unrelated uses of
“unloading.” Those do not add replacement mechanisms to this comparison.

Round 5: eight independent queries targeting link-time checking, static
shared-state DSU, per-object/cgroup consistency, code lifetime and agent-driven
evolution added KFuse and Legato, for 85 rows. This is not an empty round.
Other hits were existing PROTEOS/LUO work, reviews of DSU, basic BPF attachment
mechanisms, unrelated CORDIS projects and GPU code generation. Reviews and
secondary summaries were used as leads, not as evidence of a primary theorem.

Round 6: six conjunction searches added LUCI and request-correct concurrent
updating, for 87 rows. LUCI materially strengthens the closest-work comparison,
so this round is not empty. Other results were known Xkernel/POLUS/BCF work,
basic BPF attachment, eBPF implementation proofs rather than live-update proofs,
and unrelated object-storage or CORDIS uses. Their existence is not denied;
they add no closer live-replacement mechanism to the present comparison.

Round 7: eight searches tested the closest systems by name against the missing
proof/scope properties and tested the joint direct-memory/link-time claim.
No new comparator or material guarantee was added; 87 rows remain. Hits were
empty or unrelated Chromium LUCI, EU CORDIS, storage and textbook material, plus
agent authorization/runtime mediation leads that do not concern live OS-code
evolution. This is the first empty comparison round. Hard conjunction searches
have low recall; they supplement the earlier broad and citation rounds and
cannot prove absence of prior work.

Round 8: six independently phrased, less restrictive searches returned ten
additional comparators or primary proof leads, for 97 rows. The recent eBPF
translation, compilation and semantics results above materially narrow broad
novelty claims. Shadow Kernels, SHARD, algebraic DSU and distributed version
consistency also fill gaps. This is not empty and resets the stopping count.
The round illustrates why an empty exact-conjunction search is insufficient.

Round 9: eight follow-up queries tested the recent results against live switching,
scopes and the joint claim. A state-transfer lead added MCR's conference and
journal versions, for 99 rows. This round is not empty. Name collisions with
Kubernetes kOps, unrelated Heimdall projects and video “spatiotemporal
consistency” were excluded. The algebraic-DSU PDF was recovered; reading
coverage was updated without promoting a partial reading to a full one.

Round 10: six searches for source extraction, per-process/object static checking,
mechanized shared-memory replacement, and missing properties of Cordis/Heimdall
added no work or material guarantee; 99 rows remain. Relevant hits were known
MCR/LUO/Heimdall and Cordis summaries or alternate plugin implementations with
no additional static replacement theorem established. Other hits concerned
general monitoring, distributed replication, browsers and unrelated name
collisions. This is the first empty round after round 9.

Round 11: six alternative queries targeted per-cgroup equivalence, static-only
DSU, scoped multiversion proofs, link-time consistency, mechanized shared-memory
updating and agent-driven state transfer. They added no live-replacement
comparator or material guarantee; 99 rows remain. Known Xkernel, ordinary
kernel API/monitoring documentation, database multiversion proofs, offline
patch/backporting leads, general agent authorization and GPU kernel generation
did not add a closer replacement protocol. Those discovery hits were screened,
not read or cited as proof of an absent feature.

Rounds **10 and 11** satisfy the requested stopping rule within this search's
stated scope: two consecutive rounds added no relevant work or guarantee. This
is a stopping decision, not a proof of literature completeness. The broader
rounds and explicit reading gaps remain part of the result. Before a strong
priority claim in either paper, finish the closest full texts and audit the
specific proof artifacts on which that claim depends.
