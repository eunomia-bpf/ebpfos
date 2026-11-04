# Admitted objects were offered to a guest without composition devices

Stock program admission does not establish that a guest has the runtime devices and manifest needed to bind and invoke the objects. A composer setup failure supplies neither execution nor equality evidence.

## What happened

The 2026-10-05 BTF global-import experiment offered its 22 admitted current objects to the standard composer. Real KVM ended with composition devices/manifest: No such file or directory and COMPOSED_GUEST_EXIT 1, followed by missing load verdicts. The pinned image lacked the harness's composition prerequisites, so zero bindings and zero composed execution were measured. The authorized full load still remained 145 emitted/22 accepted; these are independent stages. Raw: results/v-btf-global-imports-20261005.tar.gz. [Whole global-import composition failure](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/v-verifier/BTF-GLOBAL-IMPORTS.md).

## Root cause

The complete report identifies unavailable devices/manifest in that image, rather than failed source execution. Inference: the admission image was assumed to contain the composition environment. [Whole global-import composition failure](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/v-verifier/BTF-GLOBAL-IMPORTS.md).

## Options and trade-offs

Building the actual required runtime image permits binding tests but establishes a separately labeled image experiment. Checking available devices and manifest catches setup failure cheaply. Calling native controls with zero bound programs cannot establish compiled equality. Today's runtime must itself be compiled; restoring the retired native composer would not advance that goal. These choices preserve stock semantics and report scope; no performance result followed. [Whole global-import composition failure](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/v-verifier/BTF-GLOBAL-IMPORTS.md).

## Decision and rule location

The failed composer was retained with zero bound/run counts. [Design compiled runtime and Measurement](../../docs/design.md), [test-run versus execution](test-run-not-execution.md) and [AGENTS.md Execution evidence](../../AGENTS.md) require actual compiled invocation. Full compiled composition remains **open**. [Whole global-import composition failure](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/v-verifier/BTF-GLOBAL-IMPORTS.md).

## Notice it early

Verify the guest's required runtime interfaces before offering a cohort. Require actual bind and invocation evidence separately from program FDs, workload success and native-only output. [Whole global-import composition failure](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/v-verifier/BTF-GLOBAL-IMPORTS.md).
