# A fixture helper collided with Linux's process-entry declaration

A private test helper used the existing x86 name `start_thread` with a different type, so the native module failed before any guest execution. The [failed-build record](../../experiments/proto/archive/runtime/notifier-sleeping-unregister/analysis.md) distinguishes this fixture error from notifier behavior.

## What happened

On 2026-10-10, [12cf8768](https://github.com/eunomia-bpf/ebpfos/commit/12cf87684d5d2260fa79a1370fa739d12607caa8) published all sleeping-notifier attempts. Run `results/px1-notifier-sleeping-unregister-20261010a/` retained the conflicting declaration against `arch/x86/include/asm/processor.h`; it never reached QEMU. Renaming the helper to `px1_start_kthread` allowed compilation. Later completion bugs and the final 32-case KVM matrix were separate attempts. [Analysis and 104-record CSV](../../experiments/proto/archive/runtime/notifier-sleeping-unregister/analysis.md).

## Root cause

The module includes Linux's architecture declarations. A locally defined helper with a familiar name still occupies that C identifier space; this declaration describes establishing a new process's register state. No notifier or stock-verifier failure is established by the build error. [Compiler diagnostic](../history/data/px1-notifier-sleeping-unregister-20261010a.md).

## Options and trade-offs

Changing or hiding the native declaration would alter the test's Linux build context and add unrelated effort. Renaming the private helper is a small fixture repair with no runtime behavior or verifier consequence. It preserves native Linux as the [design's differential oracle](../../docs/design.md). A naming convention helps avoid collisions but does not replace building against real headers; no product-wide namespace rule is added. [Repair](../../experiments/proto/archive/runtime/notifier-sleeping-unregister/analysis.md).

## Decision and rule location

The [native fixture](../../experiments/proto/archive/runtime/notifier-sleeping-unregister/probe.c) owns the private name. [CONTRIBUTING.md](../../CONTRIBUTING.md) owns reporting builds as diagnostics and real KVM results as execution evidence.

## Notice it early

Read the conflicting declaration and include path before treating a build exit as a workload result. Preserve the failed log and start the guest only after the real-header build succeeds. [Saved attempt](../history/data/px1-notifier-sleeping-unregister-20261010a.md).

## Related lessons

[Completion token consumption](px1-completion-token-second-wait.md), [sleeping notifier](px1-notifier-sleeping-unregister.md), [removed native initializer](removed-no-llseek-fixture.md).

The [type-9 RDMSR step/CSV](../../experiments/p-asm-files/rdmsr-unchecked-20261011.md)
repeats the private-name problem at link time: two built-in family oracles
both define `write_closure_driver` and `closure_answer`. The failed link is
retained in `results/p-rdmsr-unchecked-20261011/kernel-build.log`; native-only
symbol renaming fixes it without changing either tested source operation.
The [CRC call fixture/CSV](../experiments/eval/git-crc-calls-20261020/analysis.md)
repeats this with two native oracle versions defining `wk_crc_license`: attempt
`results/wk-git-crc-calls-20261020-01/` stops at host linking with zero KVM boots.
Native-only license-symbol names separate the two versions; tested CRC bodies
and the compiled component's license stay unchanged.
