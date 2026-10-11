# A stored callback value was checked as a sized memory argument

A function-pointer argument can be observed only by storing or comparing its bits. Exposing it as a reference in a global BPF prototype nevertheless asks the stock verifier for the size of a function prototype. Dropping the argument, as for an unused input, would change these source effects; treating its bits as data-pointer or invocation authority would invent a permission.

## What happened

On 2026-10-10 [6cc328d2](https://github.com/eunomia-bpf/ebpfos/commit/6cc328d2) extended the existing C++ scalar-tail ABI to proved code-value arguments. [Analysis and 45-row CSV](../../experiments/v-verifier/CODE-PROTOTYPES-20261010.md) retain baseline and candidate loads, host failures and identities in `results/v-code-prototype-20261010.tar.gz`. Canonical stock `2d3e88d9f` KVM independently admits `dl_server_init` and `tasklet_setup` with 15/21 processed instructions; their baselines fail `FUNC_PROTO` size. `open_softirq` reaches a separate unbounded-index rejection, processing 17 instructions. These Linux bodies were loaded, never executed. The 108 reference-size failures, including 16 function-prototype rows, are screening candidates, not gains.

The representative producer/store/equality control matches 4,096 separate native/eBPF KVM pairs across six words, with 2,355 distinct returns and three independently safe globals processing 59 instructions. LLVM is 18.1.3; native uses the canonical image and BPF execution uses existing stock test-run image #108 (`48cdc9785170`). An earlier word control admitted on canonical stock but test-run returned `-524`: zero executed BPF cases. It supplies no differential evidence. Six focused objects remain byte-identical after the final descriptor correction; no full-image batch or per-CPU candidate check was performed. These scopes and the failed host controls are explicit in the [analysis/CSV](../../experiments/v-verifier/CODE-PROTOTYPES-20261010.md).

Completed WK `073245` gains admission for eight former FUNC_PROTO cases
listed in the [relay analysis/CSV](../../experiments/v-verifier/CODE-FORWARDING-20261010.md).
This is the observed cohort delta among mixed compiler artifacts, not exclusive
per-rule attribution. Known code-only relays now use the same transport;
available reached bodies are rechecked and unsupported uses remain excluded.
The distinct [callee-rewrite ordering trap](callee-rewrite-invalidated-caller-use-analysis.md)
and [candidate-preparation comparison trap](candidate-preparation-changed-baseline.md)
have their own evidence and trade-offs. Their scoped Linux result is emission
only; separate representative KVM executions and pending WK credit retain
their own scope. No target identity, data-pointer provenance or write authority
was added.

## Root cause

The [2026-10-11 complete-field control/CSVs](../../experiments/v-verifier/RECORD-FIELD-BOUNDS-20261011.md)
repeats this failure when its first diagnostic recipe runs only the offset and
export passes. The callback parameter reaches BTF as `FUNC_PROTO`; the real
KVM verifier rejects before any eBPF case executes. The corrected recipe runs
the existing scalar argument pass, retaining logical source types and actual
code bits. Both attempts stay in `results/v-record-field-bounds-20261011.tar.gz`.
An export/linkage pass does not replace the physical argument lowering; check
the executed recipe before changing source prototypes or verifier rules.

The physical argument description conflated an observed code representation with sized readable storage. This is separate from an unobserved pointer: source stores and equality require the original value. The [implemented use analysis](https://github.com/eunomia-bpf/ebpfos/blob/6cc328d2/tools/componentizer/idioms/address_value_arguments.h) requires a 64-bit ordinary integral-address-space function-pointer source and a closed graph of supported stores/equality and value joins. A descriptor on an extracted declaration cannot authorize a later changed definition; the real source type and available body are rechecked. The retained stale-descriptor failures explain that guard, rather than a hypothetical provenance requirement.

## Options and trade-offs

Keeping the pointer prototype preserves its spelling and the observed stock rejection. Inlining avoids the global boundary at the cost of repeated code and caller proof work. Substituting zero would preserve neither stores nor equality. Carrying the exact bits in the existing caller-owned scalar tail preserves those operations and producer effects while retaining the logical function type for linking and target analysis. It adds compiler analysis and may change ABI/code costs, which this control does not time. No readable object, writable field or closed target set follows from the scalar word. Indirect invocation, arithmetic, atomic stores, unknown forwarding, observed annotations and special ABI promises stay outside the rule. These limits and extraction checks fit [Design P2–P4/P6](../design.md) with unchanged stock semantics and source Linux.

## Decision and rule location

The [function-pointer idiom](../idioms/function-pointer-calls.md) owns the argument and effect contract; [the C++ pass](../../tools/componentizer/idioms/address_value_arguments.h) owns physical transport and definition rechecking. Every eventual call and destination write still needs its existing proof. [Implementation](../implementation.md) assigns whole-image admission credit to WK; the focused admissions do not yet establish a WK delta.

## Notice it early

Read the actual failing global argument and source use graph before inferring a memory problem from `FUNC_PROTO`. Keep producer effects, equality and stores in the control. Pair extracted declarations with definitions that gain unsupported uses, and test non-code pointers carrying stale descriptors. Inspect actual LLVM annotations: ignored front-end attributes do not cover tagged exclusions. Preserve failed test-run and host diagnostics separately from real executed comparisons, as in the [retained control](../../experiments/v-verifier/CODE-PROTOTYPES-20261010.md).

## Related lessons

[Unused pointer prototypes](unused-pointer-prototype-checks.md), [logical versus physical results](physical-void-result-btf.md), [scalar packet lifetimes](scalar-argument-packet-lifetimes.md), [tag fixture placement](btf-type-tag-fixture-placement.md), [indirect calls](indirect-callx.md).
