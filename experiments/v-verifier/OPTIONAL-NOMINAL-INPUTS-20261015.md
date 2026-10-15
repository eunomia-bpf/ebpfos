# Proof-first nominal input nullability

| Rule / WK class | Size | Advanced | Admitted | Lost | Differential |
|---|---:|---:|---:|---:|---|
| Unknown nominal-writer entry nullability / map-to-object | 32 | 8 | 0 | 0 | Deferred until admission |

[All functions](OPTIONAL-NOMINAL-INPUTS-20261015.csv):32 historical WK084851
class members +2 frontier controls,68 final paired KVM loads;3 admissions
retained. Entry stops30→22. Both V-owned admission regressions reach body
checks but remain rejected. Next: apply the same proof/optional-role handling
to forwarded native-object interfaces; exposed bounds/store/lifetime stops
still require their own proofs.

Mandatory dereferences demand memory but do not prove callers non-NULL.
Preserve checked source annotations and inferred/closed facts; otherwise use
the existing nullable contract and checked failure path. Type, field authority
and lifetime remain checked. A NULL diagnostic actual grants no allocation;
global bodies independently verify every matching nullable input. No selected eBPF body
executes and no differential runs while admissions remain0.

[Per-function costs](OPTIONAL-NOMINAL-INPUTS-20261015-costs.csv):15 extra root
checks /45 BPF slots (360B), across11 roots; at most3 extra checks per root.
Cycles unmeasured.40 object and76 forwarding host controls pass; proven/guarded
inputs add0 checks, unknown input adds1. Prototype PoC:16 KVM loads.
[Counts](OPTIONAL-NOMINAL-INPUTS-20261015-counts.csv).

15 native inputs exactly match WK084851;19 trace outputs come from WK093420's
prepared source, read in place. All8 advancements use exact WK084851 inputs.
Each pair shares source/authority/tools/image;34 pre-type source bodies match.
The frozen authority excludes U's later bitmap repair. Initial failed host
controls/build and a misconfigured historical comparison are retained without
pass credit.

Raw `results/v-optional-object-inputs-20261015/`: guests1/2, plans/verdicts,
per-object authority, checked archive with sources/tools/commands. ELF
c46e44a960b1, boot88c947901ce9; unchanged215e checker/budgets. No per-CPU,
kernel or KOperation change. WK acceptance and common in-place execution
remain pending.
