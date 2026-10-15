# Scheduler probe signatures — 2026-10-15

| Group / rule | Size | Advanced / admitted / lost | Differential test |
|---|---:|---|---|
| Recover erased probe signatures from typed tracepoint initializers | 43 calls in the complete 46-function remainder | 43 prototypes recovered; **41 functions advance**, admitted unmeasured, LLVM-validity losses **0** | 258 restored controls across every recovered site; native entry BTF and production import agree |
| Wider ABI / other source types | 6 calls | 2 retain the argument-register stop; 4 lack source prototypes | Empty registration rewrites zero sites |

The compiler follows `tracepoint.iterator`/`probestub`, proves the function and
data loads use one entry of that tracepoint's `funcs` array, and checks forwarded
arguments against both complete source prototypes. No function-name matching,
new target-set assumption, runtime mechanism or verifier change. The existing
checked dispatch performs the target check. The two wide calls are
`__traceiter_sched_compute_energy_tp` and `__traceiter_sched_switch`.

Combined with the [preceding fixed-input scope](SCHEDULER-DISPATCH-20261015.md),
**146/152 calls** rewrite across a union of **155 scheduler functions** when
including the preceding symbol references. This union is derived from the two
disjoint scoped checks, not another module/full-image run. KVM, running at real
entries, per-call cost and WK admission remain unmeasured; the completed BusyBox
headline stays **82/1,012 closure-complete**.

P's updated handoff: [57 dispatch + 32 reference requests](scheduler-probes-20261015.requests.json),
[declarations](scheduler-probes-20261015.def), **not registered**. The original-module
export command and matching-image import ordering are in the preceding report.
Global initializer references and published eBPF ABI lifetimes remain open.

[Counts](SCHEDULER-PROBES-20261015-counts.csv),
[every selected site](SCHEDULER-PROBES-20261015-sites.csv),
[new typed entries / stock-interface choices](SCHEDULER-PROBES-20261015-entries.csv).
Raw: `results/sc-scheduler-prototypes-20261015/evidence.tar.gz`, with frozen C++
sources, commands, mutations, generated IR/object/BTF and outputs. Canonical
inputs are borrowed unchanged (`d391012a6ba4` / `2148e80a7b61`); LLVM 18.1.3,
pahole 1.25. These are compiler checks, with no execution or admission credit.
