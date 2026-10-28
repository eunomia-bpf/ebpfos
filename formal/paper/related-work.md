# Related-work section draft for FORMAL

Editorial status, 2026-10-28: proposed text, not publication-ready claims about
completed eBPFOS proofs. See the [positioning assessment](../../docs/related-work/positioning-2026-10-28.md)
and [reading-status CSV](../../docs/related-work/literature-2026-10-28.csv). Preserve
the reading qualifications when turning this into the paper's bibliography.
The paper should use “we study” until its exact soundness result is checked.

## Draft

Dynamic software updating has long separated safe execution from preservation
of intended behavior. Proteus formalizes representation-safe updates through
concrete-use restrictions; Ginseng implements compiler-assisted updating for C.
These establish substantial prior art for static updateability analysis and
generated update machinery. Our question concerns the conditions under which
different scopes may retain different component configurations while operations
interleave on shared memory. [Stoyle et al., *Mutatis Mutandis: Safe and
Predictable Dynamic Software Updating*, POPL 2005](https://www.cs.umd.edu/~mwh/papers/proteus-popl.pdf);
[Neamtiu et al., *Practical Dynamic Software Updating for C*, PLDI 2006](https://www.cs.umd.edu/~mwh/papers/ginseng.pdf).

The closest version-consistency precedent is transactional version consistency:
designated transactions appear to execute under a single program version.
Contextual effects constrain when an update is allowed. STUMP extends
effect-based update timing to multithreaded programs through induced update
points and relaxed synchronization. We therefore do not claim that consistency
of a logical operation, or concurrency in DSU, is new. The proposed distinction
is a joint account of persistent scope-specific configurations, object-bound
implementations, direct memory steps and retirement of code that may still be
referenced. [Neamtiu et al., *Contextual Effects for Version-Consistent Dynamic
Software Updating and Safe Concurrent Programming*, POPL 2008](https://www.cs.ucr.edu/~neamtiu/pubs/popl08neamtiu.pdf);
[Neamtiu and Hicks, *Safe and Timely Dynamic Updates for Multi-threaded
Programs*, PLDI 2009](https://www.cs.ucr.edu/~neamtiu/pubs/pldi09neamtiu.pdf).

The contextual-effect foundation also has a Coq soundness proof. This should
be credited without extending its scope to all subsequent DSU applications.
Asynchronous workflows have their own update-consistency models: Essential
Safety uses semantic-change classification to relax update timing, while
excluding active components. Thus neither mechanized effect reasoning nor
admitting updates because their behavior is preserved is new alone.
[Pratikakis et al., *Formalizing Soundness of Contextual Effects*, TPHOLs
2008](https://www.cs.ucr.edu/~neamtiu/pubs/tphols08pratikakis.pdf);
[Sokolowski, Weisenburger and Salvaneschi, *Change Is the Only Constant:
Dynamic Updates for Workflows*, ICSE 2022](https://programming-group.com/assets/pdf/papers/2022_Change-Is-the-Only-Constant-Dynamic-Updates-for-Workflows.pdf).

Correctness of the change itself is a separate obligation. Hayden et al.
combine old and new programs with a state transformer and client-oriented
specifications, proving a correspondence that allows ordinary verification
tools to analyze the update. Their formal development treats single-threaded
execution. Our intended compatibility conditions must handle shared-memory
interference and independent bindings; they must also state which relation to
the original implementation is preserved. Type compatibility or equal retained
fields alone cannot discharge that obligation. [Hayden et al., *Specifying and
Verifying the Correctness of Dynamic Software Updates*, VSTTE 2012](https://www.cs.umd.edu/~mwh/papers/hayden12dsucorrect.html).

LUCI offers a useful counterexample to equating structural compatibility with
semantic compatibility. It updates unmodified shared-library binaries using
existing indirection while threads can run old and new code on shared data.
Its discussion exhibits a lock-convention change that passes structural
checks, and escaped code pointers complicate retirement. Our static obligations
must address these semantic and lifetime cases explicitly. [Heinloth, Wägemann
and Schröder-Preikschat, *Luci: Loader-based Dynamic Software Updates for
Off-the-shelf Shared Objects*, USENIX ATC 2023](https://www.usenix.org/system/files/atc23-heinloth.pdf).

Mechanized update safety has substantial precedents. ReCaml proves type safety
for continuation-based reconfiguration in Coq. Certified Self-Modifying Code
provides a Coq foundation for reasoning about mutable code memory. These results
make a general claim of first mechanized dynamic updating untenable; our
comparison concerns the particular concurrent replacement property. [Buisson
and Dagnat, *ReCaml: Execution State as the Cornerstone of Reconfigurations*,
ICFP 2010](https://hal.science/hal-00797558/document); [Cai, Shao and Vaynberg,
*Certified Self-Modifying Code*, PLDI 2007](https://flint.cs.yale.edu/flint/publications/smc.pdf).

Code lifetime also has a direct formal predecessor. Verification of Unloadable
Modules uses separation permissions to protect code pointers and module
globals. Its Coq soundness result covers a sequential core; a separate VeriFast
example verifies a multithreaded server with module unloading. Our account must
connect code retention to scope-specific operation configurations and state
compatibility, rather than claim safe unloading itself. [Jacobs, Smans and
Piessens, *Verification of Unloadable Modules*, FM 2011](https://people.cs.kuleuven.be/~bart.jacobs/fm2011.pdf).

Behavioral and architectural update correctness also predate our model.
Crowfoot reasons about specifications of stored code using nested Hoare triples.
Robust Reconfigurations proves assembly consistency with recovery from failed
reconfiguration; Coqcots proves architecture-preserving scripts and extracts
them, while component implementations remain an external obligation. These
are different specification levels from a trace theorem for direct memory
steps, and are stronger precedents than type safety alone. [Charlton, Horsfall
and Reus, *Formal Reasoning about Runtime Code Update*, HotSWUp / ICDE Workshops
2011](https://users.sussex.ac.uk/~bernhard/PapersFolder/hotswup11.pdf);
[Boyer, Gruber and Pous, *Robust Reconfigurations of Component Assemblies*,
ICSE 2013](https://lig-membres.imag.fr/boyer/html/Documents/research/publications-web/13-ICSE-ROBUST-RECONF.pdf);
[Buisson et al., *Safe reconfiguration of Coqcots and Pycots components*,
JSS 122, 2016](https://hal.science/hal-01235602/document).

Cordis is the closest composition foundation. It coordinates dependencies and
revertible effects through a mediated context, with recovery, ordering and
resolution-coherence results. Its isolation realms already support different
bindings in different contexts, and its independence conditions include
operation outcomes. Our intended extension must justify removing context
mediation while exposing interleaved thread steps, operation boundaries and
code lifetime. It must retain the boundary between reversing link effects and
undoing externally observed work. [Shi, Zhang and Cui, *A Programming Paradigm
for Spatiotemporal Composability*, arXiv:2608.25512v1, 2026, §§3.4, 4.3–4.4,
6.1](https://arxiv.org/pdf/2608.25512v1).

Kernel systems supply close mechanisms. K42 combines object replacement,
quiescence and explicit state transfer. DynAMOS selects native function
editions by context; Linux livepatch temporarily runs old and new task states.
WfPatch goes further in userspace: thread-specific code generations share
writable memory and migrate independently at local quiescence. MultiK presents
different application-specific kernel text over shared kernel data. These
systems prevent us from attributing novelty to version coexistence or kernel
views alone. Their mechanisms do not, by themselves, establish the entire
static admission and scoped trace-consistency combination studied here.
[Baumann et al., *Providing Dynamic Update in an Operating System*, USENIX
ATC 2005](https://static.usenix.org/events/usenix05/tech/general/full_papers/baumann/baumann_html/index.html);
[Makris and Ryu, *Dynamic and Adaptive Updates of Non-Quiescent Subsystems in
Commodity Operating System Kernels*, EuroSys 2007](https://doi.org/10.1145/1272996.1273031);
[Linux contributors, *Livepatch*, documentation, accessed 2026](https://docs.kernel.org/livepatch/livepatch.html);
[Rommel et al., *From Global to Local Quiescence: Wait-Free Code Patching of
Multi-Threaded Processes*, OSDI 2020](https://www.usenix.org/system/files/osdi20-rommel.pdf);
[Kuo et al., *MultiK: A Framework for Orchestrating Multiple Specialized
Kernels*, arXiv preprint, 2019](https://arxiv.org/abs/1903.06889).

Static admission without runtime safety checks also predates this work through
proof-carrying code. Recent eBPF work improves extension verification through
certificate checking and analysis refinement, while KFlex uses runtime
enforcement for selected safety properties. These are complementary assurance
layers: admission of a replacement body is distinct from compatibility of its
state effects and from correctness of the replacement protocol. [Necula and
Lee, *Safe Kernel Extensions Without Run-Time Checking*, OSDI 1996](https://www.usenix.org/conference/osdi-96/safe-kernel-extensions-without-run-time-checking);
[Dwivedi et al., *Fast, Flexible, and Practical Kernel Extensions*, SOSP
2024](https://rs3lab.github.io/assets/papers/2024/dwivedi:kflex.pdf);
[Wu et al., *VEP: A Two-stage Verification Toolchain for Full eBPF
Programmability*, NSDI 2025](https://www.usenix.org/system/files/nsdi25-wu-xiwei.pdf);
[Sun and Su, *Prove It to the Kernel: Precise Extension Analysis via
Proof-Guided Abstraction Refinement*, SOSP 2025](https://haosun.info/assets/pdf/BCF.pdf).

Finally, configuration consistency should not be confused with atomicity of
ordinary operations. Linearizability compares concurrent histories with an
atomic object specification. Our intended reference retains ordinary memory
interleavings but fixes an operation's version configuration. Interference
conditions should be stated in the tradition of rely-guarantee reasoning,
with preservation of observations and invariants made explicit. [Herlihy and
Wing, *Linearizability: A Correctness Condition for Concurrent Objects*,
TOPLAS 1990](https://www.cs.cmu.edu/~wing/publications/HerlihyWing90.pdf);
[Jones, *Tentative Steps Toward a Development Method for Interfering Programs*,
TOPLAS 1983](https://ilyasergey.net/CS6213/_static/05-owicki/rg.pdf).

General concurrent refinement is already supported by mechanized logics such
as ReLoC. Our contribution must therefore be the specialized replacement model
and sufficient conditions, including what a linker can establish, rather than
concurrent refinement in isolation. [Frumin, Krebbers and Birkedal, *ReLoC:
A Mechanised Relational Logic for Fine-Grained Concurrency*, LICS
2018](https://iris-project.org/pdfs/2018-lics-reloc-final.pdf).

Recent verification work further separates program correctness from live
replacement. BeePL verifies extension typing and compilation; VeRefine infers
refinement certificates; the Linux eBPF Core ISA work mechanizes sequential
instruction semantics and bit-domain soundness. Those provide useful foundations
without proving the concurrent scoped replacement protocol. [Priya et al.,
*BeePL: Correct-by-compilation kernel extensions*, arXiv 2025](https://arxiv.org/html/2507.09883v1);
[Hamza et al., *A Flow-Sensitive Refinement Type System for Verifying eBPF
Programs*, OOPSLA 2025](https://jorgenavas.github.io/papers/types-ebpf-oopsla-2025.pdf);
[Yuan et al., *Formalizing the Linux eBPF Core ISA: A Mechanized Operational
Semantics and Its Real-World Applications*, OOPSLA 2026](https://2026.splashcon.org/details/oopsla-2026/75/Formalizing-the-Linux-eBPF-Core-ISA-A-Mechanized-Operational-Semantics-and-Its-Real-).

Heimdall directly checks agent-generated eBPF translations against their
original programs. Its modeled symbolic equivalence, including its exploration
and helper-model limits, must be distinguished from preserving histories while
multiple versions execute. MachCSL reports agent-assisted verification of a
concurrent OS at the machine level. Neither using agents nor verifying their
output against a reference is new alone. [Dasu et al., *Heimdall: Formally
Verified Automated Migration of Legacy eBPF Programs to Rust*, arXiv v2,
2026](https://arxiv.org/html/2605.25411v2); [Kaashoek and Zeldovich, *Extending
concurrent separation logic to the hardware level to verify the xv6 OS kernel
on RISC-V with AI agents*, arXiv v3, 2026](https://arxiv.org/abs/2609.04043).

Static checks for changing configurations have another close precedent in
Legato, which ensures that each computed value depends on at most one access
to each external resource. Its resource-wise, per-value property differs from
an operation's single joint component configuration, and it does not model
code retirement. [Toman and Grossman, *Legato: An At-Most-Once Analysis with
Applications to Dynamic Configuration Updates*, ECOOP 2018](https://drops.dagstuhl.de/storage/00lipics/lipics-vol109-ecoop2018/LIPIcs.ECOOP.2018.24/LIPIcs.ECOOP.2018.24.pdf).

## Before using this text

For the motivation about agents, specification-guided evolution of OS components
already has a concrete systems precedent in SYSSPEC. Its structured contracts
guide generation and regression testing; they are not a mechanized proof of
live replacement. An agent's role in producing a candidate should be independent
of the replacement theorem's assumptions. [Liu et al., *Sharpen the Spec, Cut
the Code: A Case for Generative File System with SYSSPEC*, FAST
2026](https://www.usenix.org/system/files/fast26-liu-qingyuan.pdf).

Reading qualifications are in the CSV. The unloading paper was read in full;
the other proof comparisons are partial readings or abstract/record screenings.
Two final search rounds added no new comparator; this does not close full-text
reading gaps. The current Lean README
reports core soundness, bijective layout transport and conditional recovery,
ordering and scoped coherence proofs. Align the final prose with the exact
theorems. A sequentially consistent calculus does not establish Linux weak
memory, implementation refinement, arbitrary layout migration or progress.
The checked extensions distinguish binding isolation from heap-observation
isolation, pairwise coexistence from local predecessor checks, atomic modeled
publication from implementation linearizability, and rollback exactness from
rollback availability. Keep those distinctions in the paper's claims.

## FORMAL integration

The LaTeX section now uses the eleven-round assessment, including the bigger
running-system contribution and its implementation boundary. F1 supplies
local own/peer invariants, incremental admission and joined staged composition;
F2 supplies retained return and mixed trust. The new eBPFOS scalar fragment
adds LLVM/ELF instruction/source certificates and a scoped-entry bridge,
checked before deployment and exercised in the kernel. The two native examples
do not supply C/compiler bridges; arbitrary kernel bodies and native platform
interfaces retain their stated obligations. These changes update the proof
status, not RELWORK's readings or its bounded search result.
