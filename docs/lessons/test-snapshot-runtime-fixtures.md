# Test snapshots omitted fixtures opened at runtime

A diagnostic snapshot can contain every compile-time include and still fail before testing the compiler if its runner opens fixture files dynamically. Missing test inputs must be distinguished from a compiler or verifier rejection.

## What happened

On 2026-10-10 [c981adb4](https://github.com/eunomia-bpf/ebpfos/commit/c981adb4) retained an SC control that froze C++ include dependencies but omitted the LLVM-IR fixtures read by its Python runner. The suite stopped at missing `masked_store.ll`. A corrected snapshot included these fixtures and the runner’s other C++ controls. Both `indirect-controls-incomplete-inputs.log` and the completed `indirect-controls.log` are in `results/sc-indexed-code-erasure-20261010.tar.gz`. This lane did not repeat the host control; it gives no KVM or admission credit.

The different U invocation failure is recorded in
[a test runner missing its required input](test-runner-required-input.md).

On October 6 [e131bc8d](https://github.com/eunomia-bpf/ebpfos/commit/e131bc8d) repaired a separate missing runtime-input class: cold M2 snapshots had to retain C++ entry-role JSON reports for later composition. The [complete round](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/experiments/m2-busybox-set/REPIN.md) retains 790 reports beside the exact object archive, frozen compiler and cut tables; raw `results/m2-unified-6531-follow-20261006.tar.gz`. The helper previously retained object/build/stock tables without those reports; the commit adds their archive-directory copy. The report documents the required dependency and repair, without attributing an admission loss or claiming a failed composition count. Freezing only ELF bytes misses the consumer’s source-role inputs. Retaining these small generated reports costs much less disk than copying canonical IR/BTF/images and preserves actual entry selection; rebuilding them from a changing checkout mixes recipes. This is snapshot orchestration, with no source-semantic, stock-verifier or measured runtime change. Exercise the intended cold consumer against the frozen inputs before deleting disposable expanded outputs. [AGENTS.md](../../AGENTS.md) owns preservation of shared work; [design linking and measurement](../design.md) own actual compiled interfaces and honest scope.

## Root cause

The snapshot followed compile-time dependencies and missed runtime file reads performed by orchestration.

## Options and trade-offs

Running directly in a changing shared tree avoids snapshot work but mixes recipes. Copying only includes is small but incomplete. Freezing the small test fixtures and actual compiler inputs costs a little storage and explicit dependency work; canonical IR/BTF/images must still be used in place. This preserves the tested source and stock verifier identity rather than changing semantics to bypass a harness failure. Host replay completion measures diagnostic validity, not product performance.

## Decision and rule location

[AGENTS.md](../../AGENTS.md) owns honest raw failures and shared-disk discipline; the test runner owns its runtime fixture dependencies. [Design P2](../design.md) keeps Python on orchestration rather than the product path.

## Notice it early

Run the intended test entrypoint against the isolated small snapshot and inspect file-open failures before interpreting the result as compiler behavior.

## Related lessons

[measurement identity drift](measurement-identity-drift.md), [stale output files](stale-output-files.md), [archive relocation](archive-relocation.md).
