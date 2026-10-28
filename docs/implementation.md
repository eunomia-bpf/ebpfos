# Current implementation work

The [current design](design/README.md) owns decisions; [AGENTS.md](../AGENTS.md)
owns work rules. [WK STATUS](../experiments/wk-whole-kernel/STATUS.md) owns
whole-image counts and timings, and [acceptance-pocs.md](acceptance-pocs.md)
owns claim boundaries. The goal remains the BusyBox kernel running as verified
eBPF except KOperations, followed by larger configurations.

## Priority order

0. **Finish organization.** ORGA organizes current documents and leftovers.
   Keep one command per product; the compiler and evaluation command, guest
   package and shared test framework are completed work, linked below.
1. **Whole kernel in eBPF form now (ALLBPF).** Finish the trusted load path and
   live entry integration, run a workload against native Linux, and publish
   [separate program tiers](design/staged-plan.md#program-tiers).
2. **Formal work (FORMAL), in parallel.** Finish the running-system guarantees,
   local obligations, composition, rollback, mixed trust and automatic
   checkability in Lean and the paper. [Formal design](design/consistency.md).
3. **Unblock callers (P, CALLX, PCPU).** Complete the whole-native boundary and
   generic indirect-call/per-CPU class work in [compilation](design/compilation.md).
4. **Low-level dyn link (U).** The four-path native PoC is complete; retain its
   [evidence](../experiments/u-linking/low-level-20261027/analysis.md) and carry
   integration gaps into the common link interface rather than repeat it.
5. **Complete the link interface (V, RT).** Finish component discovery,
   entry coverage, shared-state/layout checks and composition through the
   interfaces in [linking](design/linking.md) and [components](design/components.md).
6. **LLVM and verifier (P, U).** Finish frames, native ABI, field-range proofs
   and hybrid owned access. Budget raises are implemented; their results and
   remaining work are in [verifier scope](design/verifier-scope.md).
7. **Census after each step (WK).** Report all tiers, body proofs, closures
   and entry bindings separately. Improve reuse, batching and guest throughput
   toward [the census targets](design/scale.md); use measured STATUS timings.
8. **Remaining integration and evaluation.** Finish A–F tiers, default E/F and
   differential integration, owned-type migration (V), final per-CPU class
   acceptance (PCPU), and component comparisons with livepatch and sched_ext
   (WK). Scoped fixtures do not close these whole-system tasks.

## Active lanes

| Lane | Current assignment and result owner |
|---|---|
| ORGA (temporary) | Consolidate current documentation and audit leftover files; stop after the final result. |
| ALLBPF (temporary) | Trusted load preparation and entry integration; [results](../experiments/allbpf-20261028/results.csv). Trusted export eligibility and the whole-image transaction need V integration. |
| FORMAL | Running-system semantics, Lean proofs and paper; [proof status](../formal/README.md), [design](design/consistency.md), [implementation obligations](../formal/Instances/EBPFOS/README.md). Expanded guarantees and implementation discharge remain open; checked models are not kernel execution evidence. |
| P | 1/4: [Native C record results and CSVs](../experiments/p-native-record-20261028/analysis.md) gain 35 compilations across the complete 6,829-name caller/frozen union (6,437 to 6,472), with zero additional frozen losses. All 6,437 retained instruction sections match; three ELF differences are checked BTF type-ID permutations. The native-only matcher restores six unintended broad-matcher changes. Final KVM passes ten expectations and 8,192 fixture comparisons; no Linux-source admission is claimed. [Whole-function native C entries](../experiments/p-native-whole-20261028/analysis.md) remain opt-in: fresh early-C preparation and caller admission are pending, and earlier closure preparation stopped at 1,300/3,587 without a verdict. [Field-typed callx](../experiments/p-callx-20261027/analysis.md) retains 1,782/2,205 compiler-class results and six fixture gains. Then 4: large frames, the remaining x86 calling convention and owned-type BTF tag; 114 backend source inputs are prepared. Then 6: A–D gain ordering and complete tiers. |
| CALLX (temporary) | Complete the current indirect-call class, Linux load preparation and frozen-list checks; [class results](../experiments/callx-20261028/analysis.md). |
| PCPU (temporary) | Finish acceptance of the typed per-CPU/context class using U's retained paired evidence; [U comparison](../experiments/u-verifier/percpu-20261028/analysis.md). No duplicate full run. |
| U | Field-range writer proofs, owned-scalar integration, default E/F integration, differential checks and final tiers; [budget results](../experiments/u-verifier/budgets-20261028/analysis.md), [protocol results](../experiments/u-verifier/protocol-rule-20261028/analysis.md), [differential results](../experiments/u-verifier/differential-20261028/analysis.md). Low-level linking and the per-CPU comparison are finished evidence. |
| RT | Source/shared-type and owned-layout checks, complete inline/entry coverage, nested table and protocol/scheduler bindings; [lane results](../experiments/rt-linking/results.csv). Callback selection and entry packaging are published; cross-program proof/JIT sharing remains open. |
| V | Trusted-tier and whole-image entry integration, shared-type/layout admission, general migration and coverage; [composition evidence](../experiments/v-linking/composition-20261028/analysis.md). Multiple links within one cgroup, pointer/dynamic populations and first-access migration remain open. |
| WK | One whole-image census, tier/closure/entry counts, incremental reuse and component comparisons; [STATUS](../experiments/wk-whole-kernel/STATUS.md). Published fixture timings are not matched Linux-component prices. |
| VUNIT (temporary) | Read-only measurement of proof units, global/static members, repeated proofs and verifier cost; `experiments/vunit-20261028/`. |

## Completed work and detailed handoffs

The [previous tracker](history/2026-10-28-implementation-before-current-index.md)
retains every lane's detailed evidence, counts, limitations and completed
items. Earlier phases are in the [October 25 tracker](history/2026-10-25-implementation-before-organization.md).

Completed temporary lanes: ORGC (compiler command), ORGE (evaluation command
and guest package), ORGT (test framework), ORGD (claim/lesson/experiment
records), ORGR (refusal cleanup) and RELWORK (literature search). Their reports
remain in the previous tracker and [history index](history/README.md).
Their completed deliverables are not another current priority list.
