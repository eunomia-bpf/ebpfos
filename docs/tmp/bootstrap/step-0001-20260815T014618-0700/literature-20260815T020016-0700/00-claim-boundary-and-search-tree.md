# Claim Boundary And Search Tree

Run: orchestrated BOOTSTRAP literature grounding
Started: 2026-08-15T02:00:16-07:00
Repository: eBPFOS repository root
Canonical owner: `docs/background-related-work.md`

## Objective

Turn the requested large systems-and-theory thesis into name-free claims, declare a finite external-search boundary, and build a search tree that can expose same-claim overlap rather than merely collect papers. This node does not change the thesis, scope, contributions, terminology, or research questions.

## Instruction And Source Boundary

Read before searching:

- `docs/user-instruction.md`: the system must be real, tested in KVM, span the OS rather than one extension point, preserve the science-fiction-scale ambition, and aim for an OSDI best-paper/test-of-time contribution with both theory and systems breakthroughs.
- `docs/idea-story.md`: the current thesis is live replacement of Linux-owned objects behind an unchanged Linux UAPI, with object identity and abstract state surviving implementation death.
- `docs/paper/main.tex`: the current paper is a Day-1 scaffold and does not add evidence beyond the idea history.
- `docs/background-related-work.md`: the entry state was the required empty template.
- Repository and submodule state: the project is a custom Linux/KVM artifact; the kernel submodule was at `4e9093d9b718f527f34a7cb7c0dedf9a48f18169` with remote `https://github.com/eunomia-bpf/ebpfos-linux.git`.

Search-source rules applied:

- Novelty judgments use papers, official proceedings, official project documentation, official/author artifact repositories, benchmark owners, and standards repositories.
- Search-result summaries and secondary pages were used only to find primary sources.
- Current web search was required because Linux live-update support, eBPF mechanisms, standards, and the 2025–2026 publication landscape are changing.
- No raw PDF was downloaded because the delegated write boundary permits only the canonical Markdown file and detailed Markdown reports in this directory.

## Declared Coverage Boundary

The search stops only after each branch has enough primary evidence to decide same-claim risk and the next decisive experiment.

| Branch | Included threat classes | Completion criterion | Status |
|---|---|---|---|
| Problem | Dynamic OS evolution, live kernel update, stateful subsystem replacement, application continuity, whole-host replacement | At least one strongest prior work for object, component/service, subsystem, and whole-kernel granularity | Complete for bootstrap |
| Mechanism | Stable indirection, state transformation, quiescence/epochs, concurrent delta capture, dependency rewriting, atomic cutover, rollback, code isolation | Verify which mechanisms pre-exist and identify the conjunction or transformation class not shown | Complete for bootstrap |
| Theory | Dynamic-update correctness, trace/contextual refinement, linearizability, assume-guarantee composition, authority confinement/capability monotonicity | Verify that individual proof ingredients exist and state the remaining integrated theorem | Complete for bootstrap |
| Setting | Clean-slate OS, microkernel, Linux module/subsystem, running commodity Linux, unikernel, eBPF runtime | Find whether the exact running-Linux-to-new-runtime setting has been demonstrated | Complete with one residual uncertainty on unpublished/internal systems |
| Metric/property | Service continuity, identity preservation, state-layout change, exact-once behavior, rollback, zero invocation of old code/provider, performance/effort | Find prior measurements or explicitly mark the metric as absent | Complete for bootstrap |
| Interface/composition | Extensible kernels, library OSes, narrow binary boundaries, typed component/resource models, behavioral contracts | Separate interface prior art from live-update prior art | Complete for bootstrap |
| Evaluation/venue | OSDI/SOSP/EuroSys/FAST/ASPLOS/ATC/PLDI/formal-methods patterns and artifacts | Identify mandatory competing positions, accepted protocols, and official reusable assets for every RQ | Complete for handoff |
| Currency | Current upstream Linux and eBPF features; 2024–2026 papers | Search official current sources and retain recent contradictions | Complete through 2026-08-15 |

Explicit exclusions for this bootstrap pass:

- General-purpose application dynamic linking without state transformation.
- VM live migration unless it preserves or transfers relevant kernel/application state or supplies a direct competing continuity protocol.
- Vendor claims without a paper, official documentation, or inspectable artifact.
- Secondary surveys as novelty evidence.
- Pure eBPF observability papers that neither replace implementation logic nor handle state.

These exclusions may be reopened if the theory or artifact later relies on one of their mechanisms.

## Name-Free Candidate Claims

### Claim 1: compositional live replacement

A live OS object can retain stable identity, abstract state, and authority while its implementation and concrete representation are replaced. A per-call implementation boundary plus local refinement and explicit environmental assumptions is sufficient to preserve the observable trace of a whole application when replacements compose.

Threat questions:

- Did prior work already preserve resource-object identity through implementation and state-layout changes?
- Did it prove client-visible correctness, version consistency, or contextual trace refinement?
- Did it preserve authority or prove non-amplification?
- Did it compose local replacements, including concurrent and failing replacements?
- Did it allow one provider/object to split into or merge with multiple providers/objects?

### Claim 2: progressive migration out of a running Linux kernel

A commodity Linux workload can progressively transfer live objects across filesystem, network, memory, scheduling, syscall, security, storage, and driver paths into a single sandboxed or verified component runtime without modifying or restarting applications.

Threat questions:

- Did a prior dynamic OS already perform equivalent per-object replacement behind a Linux API/ABI?
- Did a Linux subsystem already replace active stateful implementations without application disruption?
- Do current livepatch, live-update orchestration, kexec handover, checkpoint/restore, or eBPF facilities already achieve the same outcome?
- Is the proposed cross-subsystem common runtime more than a uniform wrapper over specialized extension hooks?

### Claim 3: measurable retirement of the Linux implementation

After migration, covered operations execute with zero calls, state accesses, allocations, or authority use in retired Linux providers while correctness, authority, live identities, and continuity hold in KVM.

Threat questions:

- Has any prior system shown that old code is never invoked after per-object or lazy update?
- Has one started with a running commodity Linux kernel and progressively reached that property without application restart?
- What measurement demonstrates complete path retirement rather than missing instrumentation?
- What exact workload closure makes “zero” falsifiable?

## Search Tree

```text
Name-free claims
├── Same problem: live OS replacement
│   ├── Per-resource objects: K42
│   ├── Core components: Theseus
│   ├── OS services: PROTEOS / MINIX
│   ├── Linux subsystem: Bento
│   └── Whole kernel/application continuity: KUP, live-update orchestration, kexec handover
├── Same mechanism: stateful dynamic update
│   ├── State transformers and update safety
│   ├── Stable indirection and dependency rewriting
│   ├── Quiescence, epochs, and deferred reclamation
│   ├── Bulk copy, concurrent deltas, and attachment switching
│   └── Transactional failure and rollback
├── Same runtime/setting: eBPF and Linux
│   ├── Program/link replacement and pinned maps
│   ├── Layout-changing BPF map migration
│   ├── sched_ext, BPF LSM, and HID-BPF
│   ├── MorphOS, bpfCP, and vBPF
│   └── Verified eBPF code migration
├── Same end state/interface
│   ├── SPIN and VINO
│   ├── Exokernel
│   ├── Bascule
│   └── WebAssembly component model / Wasmtime
├── Same proof ingredients
│   ├── Dynamic-update correctness and version consistency
│   ├── Contextual trace refinement and assume-guarantee reasoning
│   ├── seL4 refinement and authority confinement
│   ├── CHERI capability monotonicity
│   └── Singularity behavioral contracts
└── Evaluation and artifacts
    ├── Official prior-system artifacts
    ├── Linux selftests and memory-model/RCU tests
    ├── Real filesystem/network/server/device workloads
    └── Baseline protocol and fairness decisions
```

## Exact Query Log

Queries were issued on 2026-08-15 between 02:00 and 02:08 America/Vancouver. Repeated queries are retained where they changed a branch or exposed a contradiction.

### Dynamic operating systems and live update

- `K42 operating system hot swapping object implementation paper official IBM K42 dynamic update`
- `Theseus OS state spill intralingual design paper official artifact`
- `Bento filesystem hot swap Rust Linux paper official artifact`
- `SPIN extensible operating system paper official proceedings artifact`
- `VINO extensible operating system official paper safe kernel extensions`
- `Exokernel operating system architecture application-level resource management official paper MIT`
- `Bascule operating system live update component paper`
- `Bascule eBPF operating system paper`
- `"Bascule" operating systems paper kernel`
- `"Bascule" "OSDI" operating system`
- `"Bascule" eBPF`
- `"Bascule" live update system software`
- `site:usenix.org operating system live update state transfer unmodified applications kernel objects paper`
- `site:dl.acm.org SOSP OSDI dynamic operating system live evolution component state migration`
- `operating system component hot swap live state migration K42 Theseus closest work`
- `live kernel update arbitrary state transformation Ginseng Ksplice Kitsune official artifact`
- `PROTEOS live update operating system state transfer paper MINIX official`
- `PROTEOS operating system live update safety critical paper artifact`
- `site:usenix.org PROTEOS live update MINIX`
- `site:vu.nl PROTEOS live update operating systems`

### Current Linux continuity mechanisms

- `site:docs.kernel.org livepatch consistency model shadow variables official Linux`
- `Linux LUO live update orchestrator paper kernel official`
- `Linux KHO kexec handover official documentation kernel`
- `Linux live update operating system LUO KHO research paper`
- `Linux KUP kernel update checkpoint restore application USENIX official`
- `CRIU kernel update preserve application state official repository`

### eBPF state, component, and recent-work branch

- `site:docs.ebpf.io libbpf map reuse pinned map migration program update state official`
- `Linux BPF_LINK_UPDATE official UAPI libbpf update program pinned map reuse`
- `BPF map migration state layout hot update program official paper`
- `"BPF Map Tracing" hot updates stateful programs`
- `2024 2025 operating system live component migration state transfer Linux eBPF paper`
- `site:usenix.org 2024 2025 live kernel update state migration operating system component`
- `site:dl.acm.org 2024 2025 operating system dynamic update state transfer component Linux`
- `eBPF operating system replace Linux subsystem live migration state paper`
- `MorphOS extensible networked operating system eBPF paper official PDF artifact`
- `"MorphOS" eBPF unikernel paper source code`
- `Heimdall formally verified migration legacy eBPF Rust official artifact 2026`
- `"Virtualizing eBPF with Late-Binding" OSDI 2026 paper`

### Typed components, capabilities, and behavioral correctness

- `WebAssembly component model official specification resource handles canonical ABI`
- `Wasmtime component model official documentation repository`
- `capability monotonicity formal model authority confinement operating system`
- `seL4 authority confinement formal verification official paper`
- `assume guarantee component refinement trace formal paper`
- `dynamic software update correctness state transformation client observable behavior`
- `transactional version consistency Proteus dynamic software update paper`
- `contextual trace refinement concurrent objects paper`
- `Singularity operating system behavioral contracts channels official paper`

### Specialized Linux controls and artifacts

- `site:docs.kernel.org sched_ext official documentation`
- `site:docs.kernel.org HID-BPF official documentation`
- `site:docs.kernel.org BPF LSM official documentation`
- Artifact lookups for Theseus `osdi20ae`, Bento, MINIX, K42, libbpf, Linux, scx, WebAssembly component-model, Wasmtime, seL4/l4v, xfstests, fio, Filebench, packetdrill, LTP, kvm-unit-tests, and CRIU.

## Primary Sources Admitted

| Source family | Primary verification | Decision supported |
|---|---|---|
| K42 | [IBM publication page](https://research.ibm.com/publications/enabling-autonomic-behavior-in-systems-software-with-hot-swapping), [USENIX 2003 full text](https://www.usenix.org/legacy/events/usenix2003/tech/full_papers/soules/soules_html/), [USENIX 2007 full text](https://www.usenix.org/legacy/event/usenix07/tech/full_papers/baumann/baumann_html/) | High overlap on resource objects, state transfer, interface adaptation, lazy conversion, and retirement. |
| Theseus | [OSDI 2020 page/PDF](https://www.usenix.org/conference/osdi20/presentation/boos), [official artifact](https://github.com/theseus-os/Theseus) | High overlap on live core-component evolution and dependency rewriting. |
| Bento | [FAST 2021 page](https://www.usenix.org/conference/fast21/presentation/miller), [official artifact](https://gitlab.cs.washington.edu/sm237/bento) | High overlap on live Linux subsystem state-layout change. |
| PROTEOS/MINIX | [ASPLOS paper hosted by MINIX](https://www.minix3.org/docs/conf/asplos-2013.pdf), [official live-update documentation](https://wiki.minix3.org/doku.php?id=developersguide%3Aliveupdate), [source](https://github.com/Stichting-MINIX-Research-Foundation/minix) | High overlap on transactional OS-service update, automatic transfer/checking, isolation, and rollback. |
| Current Linux | [livepatch consistency](https://docs.kernel.org/livepatch/livepatch.html), [shadow variables](https://docs.kernel.org/livepatch/shadow-vars.html), [system state](https://docs.kernel.org/livepatch/system-state.html), [live-update orchestration](https://www.kernel.org/doc/html/latest/core-api/liveupdate.html), [kexec handover](https://cdn.kernel.org/doc/html/latest/core-api/kho/index.html) | Current production/upstream boundary for function update and kernel/state handover. |
| eBPF update/state | [`BPF_LINK_UPDATE`](https://github.com/torvalds/linux/blob/master/include/uapi/linux/bpf.h), [libbpf](https://github.com/libbpf/libbpf), [BPF maps](https://www.kernel.org/doc/html/latest/bpf/maps.html), [BPF Map Tracing paper](https://lpc.events/event/11/contributions/942/attachments/814/1535/bpf_map_tracing_paper.pdf), [RFC](https://patchew.org/linux/20211102021432.2807760-1-jevburton.kernel%40gmail.com/20211102021432.2807760-2-jevburton.kernel%40gmail.com/) | Production same-layout update and close layout-changing state-migration protocol. |
| Interfaces/end state | [SPIN DOI](https://doi.org/10.1145/224056.224077), [VINO OSDI page](https://www.usenix.org/conference/osdi-96/dealing-disaster-surviving-misbehaved-kernel-extensions), [Exokernel archive/paper](https://pdos.csail.mit.edu/archive/exo/), [Bascule](https://www.microsoft.com/en-us/research/publication/composing-os-extensions-safely-and-efficiently-with-bascule/), [component-model spec](https://github.com/WebAssembly/component-model) | Extension safety, library-OS endpoint, narrow components, and typed-resource precedents are not new. |
| Theory | [seL4](https://sel4.org/Research/pdfs/comprehensive-formal-verification-os-microkernel.pdf), [l4v](https://github.com/seL4/l4v), [CHERI formal model](https://www.cl.cam.ac.uk/~pes20/cheri-formal.pdf), [dynamic-update correctness](https://mhicks.me/papers/hayden12dsucorrect.html), [Proteus](https://www.cs.ucr.edu/~neamtiu/pubs/popl08neamtiu.pdf), [contextual trace refinement](https://arxiv.org/abs/1603.01412), [Singularity](https://www.microsoft.com/en-us/research/project/singularity/) | Each proof ingredient and behavioral-contract idea has prior art; novelty must be in the integrated property and system correspondence. |
| Current nearby work | [MorphOS](https://peter-okelmann.de/publication/morphos/), [bpfCP](https://doi.org/10.1145/3748355), [vBPF](https://www.usenix.org/conference/osdi26/presentation/zhang-jing), [Heimdall](https://arxiv.org/abs/2605.25411) | Current contradiction sweep did not reveal the exact live Linux-provider retirement claim but raised state-preserving and verified eBPF comparisons. |

## Verification Evidence

Primary-source text was inspected for claims, not only titles or abstracts. Examples that changed the judgment:

- K42 explicitly uses a global translation table for object references, per-resource instances, state-transfer functions through a common representation, factories tracking live instances, interface adaptors, lazy object conversion, and old module reclamation. Its 2007 paper also states that interface changes splitting one object into multiple objects were not supported. This both raises same-claim risk and exposes a larger transformation axis.
- Theseus explicitly evolves an IPC subsystem with messages in flight, scheduler/runqueue state, and Ethernet/network components while applications continue. It is therefore not merely a module-loading precedent.
- PROTEOS evaluates 50 real updates, reports 265 lines of custom transfer code total, supports state checking and hot rollback, and updates all OS components in a fault-tolerant transaction. It eliminates any claim that transactional OS-component update or automatic transfer is new by itself.
- Bento replaces a live Linux filesystem implementation, including a concrete state-layout-changing provenance upgrade, while unmodified applications continue. It is the strongest Linux subsystem slice.
- BPF Map Tracing specifies bulk migration plus copy-on-write handling of concurrent updates and dependency-ordered attachment switching. Its own limitations leave lookup/local-storage writes, errors, and dependency cycles incomplete; those are legitimate experiment requirements, not a license to ignore the protocol.
- Linux live-update orchestration and kexec handover are current official mechanisms. They preserve selected resources/state across kexec rather than incrementally transferring arbitrary live-object ownership.
- MorphOS preserves map state across verified eBPF reconfiguration in a network-function unikernel. Heimdall proves per-program observable equivalence for C-to-Rust eBPF translations. These narrow the safe wording around “first verified eBPF replacement” but do not establish the full OS-state claim.

## Novelty, Baseline, And Experiment Impact

- Claim 1 is high risk. Stable identity, state transfer, version consistency, trace refinement, and authority confinement are established separately. A defensible theorem must cover their conjunction for concurrent, failure-atomic graph replacement and must include split/merge transformations or another material capability beyond K42’s per-object model.
- Claim 2 is high risk. K42 and Theseus make “an OS can replace objects/components live” non-novel; Bento makes “Linux can replace a stateful implementation live” non-novel. The setting and property must be running commodity Linux progressively relinquishing object ownership across coupled subsystems through one model.
- Claim 3 is medium risk and the strongest gap. K42 says old code is not invoked after lazy wrappers are installed, but the verified literature did not show a running Linux system progressively reaching complete provider retirement for an unchanged live application.
- The first experiment cannot be another stateless hook. It must change representation under concurrent mutation, retain stable application-visible identity and authority, fail and roll back, and produce complete retired-provider path evidence.
- Mandatory comparison positions were derived before choosing systems: permanent native host, reboot/kexec replacement, function patching, selected-resource kernel handover, restart-with-state, BPF-native update, specialized subsystem extension, and prior dynamic-OS protocol.

## Alternatives Not Adopted

These are literature-driven alternatives, not changes to the author’s thesis:

- Narrow the paper to a filesystem upgrade like Bento. Rejected as a canonical change because the user explicitly requires the whole-OS ambition. A filesystem object can be the first experiment only if its model and instrumentation generalize and the paper proceeds to cross-subsystem coupling.
- Claim novelty only from using eBPF. Rejected because BPF Map Tracing, MorphOS, bpfCP, vBPF, and extensive Linux mechanisms already cover state, update, extraction, isolation, or reconfiguration in eBPF settings.
- Present a clean-slate eBPF OS. Rejected because K42, Theseus, Exokernel, and PROTEOS occupy that conceptual space; the stronger requested claim begins with running Linux and makes it a bootstrap/rollback implementation.
- Use checkpoint/restore around a kernel switch. Retained only as a baseline because KUP already represents that competing position and it abandons continuous per-object implementation replacement.
- Avoid the K42 overlap by dropping object identity or lazy migration. Rejected. The larger response is topology-changing graph replacement, stronger proof, commodity-Linux start, complete retired-provider evidence, and real coupled workloads.

## Search-Tree Changes During The Node

1. K42 evidence changed the initial “dynamic extensions” branch into a direct same-claim threat branch and added interface-changing graph rewrites as an explicit expansion search.
2. PROTEOS changed rollback and automated transfer from possible novelty to absorbable prior mechanisms; the experiment tree gained state predicates, sandboxed transfer, and fault-at-every-stage requirements.
3. BPF Map Tracing changed map migration from a generic baseline into a close mechanism threat; concurrent lookup/local-storage writes, dependency cycles, and migration errors became required hostile cases.
4. Current Linux documentation changed live-update orchestration/kexec handover from an adjacent mechanism into a mandatory current baseline.
5. The 2025–2026 sweep added MorphOS, bpfCP, vBPF, and Heimdall, preventing broad “first eBPF state preservation/isolation/verified migration” claims.

## Canonical Updates

`docs/background-related-work.md` now contains:

- the three name-free claims and risk ratings;
- verified closest-work comparisons;
- mandatory main, slice, protocol, oracle, and ablation baselines;
- accepted-paper protocols and official external assets for every research question;
- larger differentiation rather than a narrowed thesis;
- an explicit handoff to experiment design.

## Remaining Uncertainty

- No official public source artifact was found for Bascule during the declared search; its paper is verified, so it remains citation-only. An undisclosed artifact would affect reproducibility, not the novelty conclusion.
- K42 has a reachable community mirror but depends on obsolete PowerPC infrastructure. Whether it can run under a historical emulator is an experiment-design preflight question, not a novelty blocker.
- BPF Map Tracing appears not to be upstream. A current patch descendant could exist under a different name; production `BPF_LINK_UPDATE` and map-reuse behavior still cover the main current control.
- Heimdall is a 2026 preprint and no official code repository was found in the declared query set. Its claim is treated as primary preprint evidence, not an accepted-paper baseline.
- No public paper can rule out unpublished industrial systems. The novelty statement is therefore bounded to verified public primary sources through 2026-08-15.

## Next Node

Read `01-dynamic-os-and-live-update-threats.md` for the detailed overlap and contradiction review, then `02-ebpf-components-contracts-and-assets.md` for current runtime/theory/assets, and finally `03-coverage-verdict-and-experiment-handoff.md` for the admission criteria handed to `research-experiment-design`.
