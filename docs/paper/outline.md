# Human-author outline notes

- Working notes only; human-written submission text required; no abstract or manuscript paragraphs supplied.
- Authority: `../design.md`, `../paper-milestones.md`, `../measurement.md`, `../../formal/mapping.md`.

## First two pages: required content

- Significant problem: changing kernel implementation behavior while retaining live, shared kernel objects; executable legacy code and checked replacement rules as the research obstacle.
- Target scope: unchanged Linux C functions compiled to eBPF; ahead-of-time native image generation; assembly and compiler aliases outside the C-definition denominator.
- Mechanism insight: code versions bound by scope over common object identity; ordinary direct-call topology retained; publication/entry/exit work separated from ordinary calls.
- Strongest boot evidence: retained minimal and network AOT cohorts in `figures/rungs.csv`; matched boot observations; installed function bodies distinguished from dynamically exercised functions.
- Threat model: programming-bug detection within modeled contracts; no malicious-author protection; partial scope isolation and open correspondence visible up front.
- Explicit safety boundary: minimal verified versus trusted breakdown in `figures/tiers.csv`; proof only for verified tier; remaining original bodies trusted; no whole-kernel safety assertion.
- Runtime evidence boundary: dedicated partial-image object-sharing demonstration and separate view microbenchmarks; whole-image runtime replacement count still unknown.
- Core benefits to establish: UC1 scoped specialization; UC2 process-proposed kernel implementation change; mechanism/control outcomes recorded; verified UC1 admission and stable benefits not established.
- Novelty boundary: Synthesis/Synthetix/Morpheus specialization; MultiK/FACE-CHANGE/WfPatch code views; Ksplice/DynAMOS/K42/Plugsched updates; verified extension and DSU models.
- Research contribution candidate: breadth of unchanged source plus scoped code/object separation plus growing verified subset; each component's prior art and integration gaps explicit.
- Human decision: claim strength after remaining milestones; no slogan, universal speedup, ordinary-path zero-cost measurement, or completed UC claim without evidence.

## Section list

### Abstract — human author only

- Problem, mechanism, strongest frozen result, trust boundary, demonstrated benefit; actual evidence selected from `claims.csv`.
- Human abstract due by the milestone date in `../paper-milestones.md`; no placeholder registration.

### Introduction

- Lasting open problem and why conventional extension/update approaches leave it open.
- Concrete shared-object version-binding example from UC1/UC2; intended behavior distinguished from running evidence.
- Main insight, contribution boundaries, strongest measured result, limitations visible before page boundary.

### Background and requirements

- Linux C/assembly/ABI boundary; compiler, verifier, JIT decisions on all submitted functions.
- Verified, trusted and native tiers; distinct compile/install/boot/exercise/live-replacement measures.
- Design constraints: all instances at once; no inserted ordinary-call mechanism; one implementation per function.

### Ahead-of-time kernel image

- Existing compiler, verifier, JIT and linker path; relocation and native ABI/object continuity.
- Direct calls, indirect/native targets and assembly boundary; source modifications and clean-rebuild caveat.
- Real boot evidence and reproducibility records; no selected-function boot proxy.

### Scoped code versions over shared objects

- Scope binding, shared object identity, code view selection and version lifetime.
- Entry/exit, publication, in-flight execution and queued work obligations from the design.
- Ordinary-path structural argument; control-boundary costs and whole-image measurement gap.
- Compatibility interval, external effects, rollback/current-state semantics; partial scope isolation only under mapping premises; shared interactions remain.

### Safety and formal correspondence

- Exact conditional claims in `formal/mapping.md`; implementing code, tests and open gaps side by side.
- Local safety of verified tier; tested register/stack bug refusals separated from contract/import refusals and semantic mistakes that pass; no inferred safety for trusted/native code.
- Model properties versus native execution correspondence; R1–R8 obligations; limited certified instances.
- Allocation, root discovery, JIT/compiler, transfer, concurrency and external-effect assumptions.

### Implementation and agent use

- Existing modules and supported execution path; no new mechanism inferred from a paper diagram.
- Coding-agent roles and human decisions, from `agent-use.md`; unverified provenance marked unknown.
- Anonymous labels for public project/system and implementation artifacts chosen by human authors.

### Evaluation questions and corresponding result groups

- EQ-A / M1–M3: which complete configurations compile, install, boot and pass functional comparisons; source cleanliness and repeatability?
- EQ-B / M2: verified coverage on the same running-image denominator; trusted rejection classes and native exceptions?
- EQ-C / M4–M5: ordinary workloads and scoped publication/transition costs; matched controls, PCID state and composite-iteration definition?
- EQ-D / M7: which switching properties are proved, which implementing paths are tested, which correspondence obligations remain?
- EQ-E / M8: useful scoped specialization benefit with valid promises, preserved effects, unaffected peers and restore behavior?
- EQ-F / M9: process-proposed changes, acceptance/rejection behavior, benefit, modeled bug refusals and admitted semantic mistakes?

### Results

- Rung progression table and tier plot; missing rungs remain milestone TODOs.
- Original verifier rejection distribution; separate old cohort and focused remediation replays.
- Performance cohorts reported separately; initial slowdown and later non-reproduction both visible; no causal attribution from cross-run medians.
- View benchmarks: separate image, CPU/PCID mode, composite iterations, failed preflight; no isolated-switch estimate.
- Formal summary: property/theorem/code/test/gap, no whole-implementation proof label.
- Use-case table: trusted UC1 functional/retirement and completed stock/support comparisons; UC2 verified publication, admitted logic mistakes and separate real-fix replay; stable UC1/UC2 benefit still open.

### Limitations

- C-definition denominator, assembly/native support, unexercised installed bodies, retained shared-source builds.
- Verified subset only; verifier acceptance assumptions and native ABI contracts.
- Partial-image runtime demonstration versus complete AOT boot image; full-image publication not yet established.
- Compatible shared-state invariants and external-effect irreversibility; partial scope isolation per mapping; no malicious-author protection or blanket isolation theorem.
- Shared-host variance, short workload quantization, synthetic/loopback scope, missing PCID and production measurements.
- UC promises/invalidation and mutation discovery; no inferred general autonomous safe kernel rewriting.

### Related work

- Closest mechanisms and overlapping claims, from `related-work-facts.md`; unknowns retained until primary-paper access succeeds.
- Empirical comparisons/baselines still required by milestones; structural comparison alone insufficient.

### Conclusion — human author only

- Conclusions restricted to frozen evidence and explicit model assumptions; remaining open problem stated plainly.
