# A successful retry inherited the failed base verdict

A retry can compile and pass the stock verifier while a selector still excludes it because the original object failed. Copying old coverage beside a new object also makes the selected artifact and its reported outcome disagree.

## What happened

On October 4 U found that the wide-ABI selector copied base coverage and skipped roots whose base code generation had failed. Selection was changed to consider a matching-image admitted retry first, then write the chosen object binding and coverage together. Provider propagation moved the selected set from 867 compiled/173 admitted to 868/175 in nine completed KVM batches: `shmem_symlink` and `filename_symlinkat` gained admission, with no earlier admission lost. A later `__x64_sys_symlink` retry compiled but failed load, so its original object stayed selected. Raw: `results/u-provider-propagation-20261004/`. Composed execution was not rerun. [provider propagation](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/archive/experiments/u-imports/PROVIDER-PROPAGATION.md), [wide ABI retry](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/archive/experiments/u-imports/WIDE-ABI-RETRY.md), [a9d4fad2](https://github.com/eunomia-bpf/ebpfos/commit/a9d4fad2).

## Root cause

The base result was used as a prerequisite for inspecting a different candidate. Coverage was treated as a reusable property of a root name instead of the selected artifact on the matching image. [provider propagation](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/archive/experiments/u-imports/PROVIDER-PROPAGATION.md), [wide ABI retry](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/archive/experiments/u-imports/WIDE-ABI-RETRY.md), [a9d4fad2](https://github.com/eunomia-bpf/ebpfos/commit/a9d4fad2).

## Options and trade-offs

Selecting every retry risks regressions: the wide-ABI round lost compilation in five previously compiled roots. Requiring the candidate’s actual compile and stock-load result preserves observed gains with modest report logic and guest effort. Keeping the old candidate after rejection preserves its measured outcome. Provider copying can enlarge closures and change performance, but these loads measured neither workload speed nor independent component calls. Today’s design needs compiled closure and typed exports. [provider propagation](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/archive/experiments/u-imports/PROVIDER-PROPAGATION.md), [wide ABI retry](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/archive/experiments/u-imports/WIDE-ABI-RETRY.md), [a9d4fad2](https://github.com/eunomia-bpf/ebpfos/commit/a9d4fad2).

## Decision and rule location

The selector repair is fixed in the historical recipe. [Design measurement](../../docs/design.md) and [CONTRIBUTING.md](../../CONTRIBUTING.md) own truthful evidence; no new product admission policy follows from this report correction. [provider propagation](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/archive/experiments/u-imports/PROVIDER-PROPAGATION.md), [wide ABI retry](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/archive/experiments/u-imports/WIDE-ABI-RETRY.md), [a9d4fad2](https://github.com/eunomia-bpf/ebpfos/commit/a9d4fad2).

## Notice it early

Include a base-failed/retry-admitted case and a base-admitted/retry-rejected case. Inspect selected object paths and coverage together, then compare the full set for losses. [provider propagation](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/archive/experiments/u-imports/PROVIDER-PROPAGATION.md), [wide ABI retry](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/archive/experiments/u-imports/WIDE-ABI-RETRY.md), [a9d4fad2](https://github.com/eunomia-bpf/ebpfos/commit/a9d4fad2).
