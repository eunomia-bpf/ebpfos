# New rules accumulated while old admissions regressed

A compiler that gains functions while losing previously admitted ones needs explicit regression ownership. Net improvement alone can hide a damaged common-kernel path.

## What happened

WK run `wk-20261009T121314Z` lost 18 formerly admitted bodies, recorded by [61fca246](https://github.com/eunomia-bpf/ebpfos/commit/61fca246) and the starting lessons. [U history](../history/2026-10-10-u-imports-rounds.md) identifies unconditional late LCSSA introducing pointer PHIs even when no loop was unrolled; `rcu_segcblist_advance` then failed its write proof. [3155a6aa](https://github.com/eunomia-bpf/ebpfos/commit/3155a6aa) confirms recovery of all fourteen U regression bodies in completed stock batches; [9fc9ee5b](https://github.com/eunomia-bpf/ebpfos/commit/9fc9ee5b) records V recovery. Attribution overlaps concurrent changes.

On 2026-10-10 [0da8e37c](https://github.com/eunomia-bpf/ebpfos/commit/0da8e37c) publishes the completed `wk-20261010T001808Z` batch: 13,851 compiled original bodies, 2,813 own-body admitted and 2,605 closure-complete, each out of 20,965. On the same IR/BTF/stock guest cohort, compilation changed by -42 (17 gained/59 lost), admission by -16 (37 gained/53 lost) and closure-complete by +3 (23 gained/20 lost). The closure increase does not erase the admission losses. No per-rule attribution is available. Raw named rows and summary remain under `results/wk-20261010T001808Z/`; [the committed status](https://github.com/eunomia-bpf/ebpfos/blob/0da8e37c/experiments/wk-whole-kernel/STATUS.md) keeps source execution and all-eBPF boot untested.

October 3 U records three unestablished regression causes. In 0163df21 the 993-root multiply run emitted 229→228 objects: `_raw_read_lock` failed code generation on `incl %gs:` despite having no `mull %edx` form. In 9904142a five path-related roots gained objects while `___task_rq_lock` and `get_fs_type` lost code generation on other forms, for a net 238→241; stock admissions stayed 61. In 4be10083 the 999-root nested-alternative run emitted 260→257 objects with admissions unchanged at 94. The three losses—`___task_rq_lock`, `down_read_trylock`, `_raw_read_lock`—had no nested alternatives, and supporting plugins were byte-identical. Raw: `results/u-busybox-mul32-20261003/full/`, `results/u-busybox-inc32-20261003/{baseline-full,candidate-full}/`, and `results/u-sections-20261003/canonical-nested/`. These reports retain losses without assigning them to the new form rule. [MUL32 whole report](https://github.com/eunomia-bpf/ebpfos/blob/0163df21/experiments/u-imports/BUSYBOX-MUL32.md), [INC32 whole report](https://github.com/eunomia-bpf/ebpfos/blob/9904142a/experiments/u-imports/BUSYBOX-PERCPU-INC32.md), [nested-alternatives whole report](https://github.com/eunomia-bpf/ebpfos/blob/4be10083/experiments/u-imports/SECTION-CONVENTIONS-NESTED-ALTERNATIVES.md).

## Root cause

The recorded loop defect came from cleanup applied beyond the transformation’s actual scope. Inference: pass-local success and net counts were insufficient to detect changed pointer facts across the pipeline.

The reports explicitly leave the compilation regression causes unresolved. Unchanged support plugins and absence of the new form narrow attribution; they do not prove that the broader pipeline or compilation environment was unchanged in every relevant respect. Inferring a particular optimizer, race or stale object would go beyond this evidence. [MUL32 whole report](https://github.com/eunomia-bpf/ebpfos/blob/0163df21/experiments/u-imports/BUSYBOX-MUL32.md), [INC32 whole report](https://github.com/eunomia-bpf/ebpfos/blob/9904142a/experiments/u-imports/BUSYBOX-PERCPU-INC32.md), [nested-alternatives whole report](https://github.com/eunomia-bpf/ebpfos/blob/4be10083/experiments/u-imports/SECTION-CONVENTIONS-NESTED-ALTERNATIVES.md).

## Options and trade-offs

Adding more rules may raise totals quickly but compounds uncertainty about losses. Restoring affected bodies first costs time up front and stabilizes the baseline. Restricting cleanup to actual transformed loops preserves original scalar facts; increasing verifier limits would hide the problem and is forbidden. Compare the same source and stock image, then test source behavior; no regression recovery alone is a performance claim.

Reporting per-function gains and losses exposes the regression even when the net count rises or stock admissions stay level. Replaying the named lost roots with frozen actual inputs costs focused compiler work and can locate the first divergence; net totals or first-form counts alone cannot. Disabling a whole new rule may recover a baseline but need not repair an unrelated failure. Source fidelity and stock verification still require the emitted body and complete closure; these synthetic loads measured no source execution or runtime speed. [MUL32 whole report](https://github.com/eunomia-bpf/ebpfos/blob/0163df21/experiments/u-imports/BUSYBOX-MUL32.md), [INC32 whole report](https://github.com/eunomia-bpf/ebpfos/blob/9904142a/experiments/u-imports/BUSYBOX-PERCPU-INC32.md), [nested-alternatives whole report](https://github.com/eunomia-bpf/ebpfos/blob/4be10083/experiments/u-imports/SECTION-CONVENTIONS-NESTED-ALTERNATIVES.md).

## Decision and rule location

[Implementation lane rules](../implementation.md) says owners fix regressions before new rules. [Design P4](../design.md) requires semantic fidelity; the [WK archive](../history/2026-10-10-wk-whole-kernel-rounds.md) records gained/lost functions.

The historical reports retained the raw losses and withheld causal attribution; those earlier diagnoses remain unestablished. [Implementation lane rules](../implementation.md) now requires fixing regressions before adding rules, while [AGENTS.md](../../AGENTS.md) owns honest failures and [Design P4/P9](../design.md) owns faithful whole-image compilation. [MUL32 whole report](https://github.com/eunomia-bpf/ebpfos/blob/0163df21/experiments/u-imports/BUSYBOX-MUL32.md), [INC32 whole report](https://github.com/eunomia-bpf/ebpfos/blob/9904142a/experiments/u-imports/BUSYBOX-PERCPU-INC32.md), [nested-alternatives whole report](https://github.com/eunomia-bpf/ebpfos/blob/4be10083/experiments/u-imports/SECTION-CONVENTIONS-NESTED-ALTERNATIVES.md).

## Notice it early

Inspect the lost-function set, not just the net total. Replay old and new passes on frozen input and find the first changed IR fact or verifier diagnostic.

Compare the named lost bodies and their actual form inventories, not just the rule’s target count. Preserve controls that emitted a body even if that body later rejected, and keep code-generation losses distinct from admission losses. [MUL32 whole report](https://github.com/eunomia-bpf/ebpfos/blob/0163df21/experiments/u-imports/BUSYBOX-MUL32.md), [INC32 whole report](https://github.com/eunomia-bpf/ebpfos/blob/9904142a/experiments/u-imports/BUSYBOX-PERCPU-INC32.md), [nested-alternatives whole report](https://github.com/eunomia-bpf/ebpfos/blob/4be10083/experiments/u-imports/SECTION-CONVENTIONS-NESTED-ALTERNATIVES.md).

## Related lessons

[loop scalar range](loop-scalar-range.md), [shared state extraction](shared-state-extraction.md), [duplicate image batches](duplicate-image-batches.md).
