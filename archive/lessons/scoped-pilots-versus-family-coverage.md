# Passing source pilots did not prove the whole idiom family

A successful read, predicate or field-write pilot covers its actual source body and entry contract. The same census label can describe other operations with different bounds, lifetime, synchronization and callees; treating that family as handled would remove obligations the experiment never tested.

## What happened

On 2026-10-06 at 22:53 UTC [eadfe23f](https://github.com/eunomia-bpf/ebpfos/commit/eadfe23ffbd388e80a3f2b974b899716625999b1) added function-scoped design coverage to the M2 reporter. Its retained host control gave `pilot` and `partly_proven` a list design, while `different_list` had the same list label but no tested design. Only `pilot` counted complete; `partly_proven` still needed its write obligation, and `different_list` remained uncovered. This is a reporting counterexample, not stock admission or a guest execution. [Actual correction and host control](https://github.com/eunomia-bpf/ebpfos/commit/eadfe23ffbd388e80a3f2b974b899716625999b1).

The whole report credited four current functions with complete observed candidate sets: named current-CPU readers `irq_fpu_usable` and `rcu_is_cpu_rrupt_from_idle`, and native-list singularity predicates `is_mergeable_anon_vma` and `reusable_anon_vma`. None was a recorded prior load rejection. The report explicitly withheld writable per-CPU access, arbitrary projection, traversal, container conversion and writable links. Raw scoped coverage: `results/m2-write-design-coverage-20261006.tar.gz`. [Whole census at eadfe23f](https://github.com/eunomia-bpf/ebpfos/blob/eadfe23ffbd388e80a3f2b974b899716625999b1/experiments/m2-busybox-set/IDIOMS.md).

At 23:14 UTC [5b940a3c](https://github.com/eunomia-bpf/ebpfos/commit/5b940a3c406b290dd2980e0cd98efd7c5fb609d4) added two borrowed-root scalar writers, `bprm_stack_limits` and `vm_stat_account`, raising scoped coverage to six current functions, including two prior load rejections. Their declarations covered exact 8-byte fields of those entry arguments, with no global, per-CPU, pointer or loaded-child write claim. The source-return container trial remained below the paired-pilot threshold: `pid_delete_dentry` ran, while `memfd_check_seals_mmap` still stopped at native `shmem_mapping`. Raw: `results/m2-write-design-final-20261006.tar.gz`, `results/m2-write-pilots-20261006.tar.gz`, `results/v-source-return-containers-2d3e88d-20261006.tar.gz`. The completed whole-cohort headline did not change. [Whole scoped census](https://github.com/eunomia-bpf/ebpfos/blob/5b940a3c406b290dd2980e0cd98efd7c5fb609d4/experiments/m2-busybox-set/IDIOMS.md), [whole writer report](https://github.com/eunomia-bpf/ebpfos/blob/5b940a3c406b290dd2980e0cd98efd7c5fb609d4/experiments/m2-busybox-set/WRITE-PILOTS.md).

## Root cause

The host counterexample separates a descriptive family name from the actual design's function and operation scope. Inference: subtracting a proven family's label globally would mistake shared vocabulary for shared proof obligations. Even a complete observed set remains limited by detector omissions and entry/callee contracts. The reports retained these limits rather than claiming that such an overcount had already been published. [Reporting control](https://github.com/eunomia-bpf/ebpfos/commit/eadfe23ffbd388e80a3f2b974b899716625999b1), [scoped results](https://github.com/eunomia-bpf/ebpfos/blob/5b940a3c406b290dd2980e0cd98efd7c5fb609d4/experiments/m2-busybox-set/IDIOMS.md).

## Options and trade-offs

Marking a whole family handled is cheap but grants untested operations apparent completion. Function-scoped reporting costs small bookkeeping effort and preserves what each Linux body actually exercised; it does not replace a generic compiler rule with a product whitelist. Generalizing the rule requires explicit producer, pointer, effect and callee contracts, more compiler work and representative controls. The stock verifier must still check each real execution form. The old native callers supplied lifetime and synchronization outside the compiled kernel, so their pilot success cannot establish today's compiled graph. These coverage counts measured no runtime speed or whole-image admission gain. [Actual coverage implementation](https://github.com/eunomia-bpf/ebpfos/commit/eadfe23ffbd388e80a3f2b974b899716625999b1), [writer limits](https://github.com/eunomia-bpf/ebpfos/blob/5b940a3c406b290dd2980e0cd98efd7c5fb609d4/experiments/m2-busybox-set/WRITE-PILOTS.md), [Design Compilation and Measurement](../../docs/design.md).

## Decision and rule location

The reporter subtracted coverage only for the named tested functions and their covered idioms. At 23:36 UTC ea693a21 replaced the native-route census headline with zero confirmed end-state closure admissions: none of these scoped pilots supplied a complete qualifying component graph. That means no established admission, not a measured rejection of every image function. [Whole final census](https://github.com/eunomia-bpf/ebpfos/blob/ea693a213fa0c19a4c1c7db1033622471f062ac4/experiments/m2-busybox-set/IDIOMS.md). [Design Compilation, Measurement and Progress](../../docs/design.md) owns generic source compilation and complete dependencies; [AGENTS.md Execution evidence](../../AGENTS.md) owns bounded guest claims. Complete compiled-kernel progress remains tracked in [implementation.md](../../docs/implementation.md).

## Notice it early

Include an untested function with the same family label and a tested function with an additional uncovered obligation. Keep both incomplete, as the retained reporting control does. Then state the actual pointer, fields, operation and callee limits beside pilot counts before assigning family-wide or complete-image credit. [Host control](https://github.com/eunomia-bpf/ebpfos/commit/eadfe23ffbd388e80a3f2b974b899716625999b1), [whole scoped census](https://github.com/eunomia-bpf/ebpfos/blob/5b940a3c406b290dd2980e0cd98efd7c5fb609d4/experiments/m2-busybox-set/IDIOMS.md).

## Related lessons

[Idiom census before patches](idiom-census-before-patches.md), [typed memory model](typed-memory-model.md), [per-function compilation](per-function-compilation.md).
