# Related-work section draft for FORMAL

Editorial status, 2026-10-28: proposed text, not publication-ready claims about
completed eBPFOS proofs. See the [positioning assessment](../../related-work/positioning-2026-10-28.md)
and [reading-status CSV](../../related-work/literature-2026-10-28.csv). Preserve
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

Correctness of the change itself is a separate obligation. Hayden et al.
combine old and new programs with a state transformer and client-oriented
specifications, proving a correspondence that allows ordinary verification
tools to analyze the update. Their formal development treats single-threaded
execution. Our intended compatibility conditions must handle shared-memory
interference and independent bindings; they must also state which relation to
the original implementation is preserved. Type compatibility or equal retained
fields alone cannot discharge that obligation. [Hayden et al., *Specifying and
Verifying the Correctness of Dynamic Software Updates*, VSTTE 2012](https://www.cs.umd.edu/~mwh/papers/hayden12dsucorrect.html).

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

## Before using this text

The next search round must add the mechanized DSU, unloading and stored-code
literature. Do not claim a first mechanized DSU proof on the basis of the
current draft. Scope precedence, observable traces, simulation for transfer,
rollback and progress assumptions need exact statements from the completed
formal development. No weak-memory or implementation-refinement result is
implied by a sequentially consistent calculus.
